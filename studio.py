"""Essentials 2.3. Stateless review of reproducible proposals and bounded bit-packed edits."""
import analysis as a
import base64, io, json, zipfile, re
from fractions import Fraction
from datetime import datetime, timezone
import numpy as np
from scipy import ndimage as nd
from skimage.filters import threshold_otsu
import engine as e
import reports,recording_video,rbca23
from image_inputs import single_cell
b=e.b
hash_bytes=b.native.sha_bytes
conn=np.ones((3,3),bool)

def png(m):
    return b.native.png_bytes(m.astype('uint8')*255)

def digest(m):
    return hash_bytes(np.packbits(m).tobytes())

def detect(img,dark,minimum,fill):
    g=img.astype(float)
    if g.ndim==3:g=g@np.array([.2126,.7152,.0722])
    if np.ptp(g)<2:return np.zeros(g.shape,bool)
    f=nd.gaussian_filter(g,1.)
    t=threshold_otsu(f)
    mask=f<=t if dark else f>t
    if fill:mask=nd.binary_fill_holes(mask)
    labels,n=nd.label(mask,conn)
    good=np.bincount(labels.ravel())>=minimum
    good[0]=False
    return good[labels]

def border(m):
    return m[[0,-1]].any() or m[:,[0,-1]].any()

def follow(m,state):
    """Match connected components by predicted motion and log area ratio."""
    lab,n=nd.label(m,conn)
    area=np.bincount(lab.ravel())
    ids=np.flatnonzero((area>=16)&(area<m.size*.65))
    ids=ids[ids>0]
    c=np.array(m.shape)/2
    if len(ids)>2000:raise ValueError('Too many candidates. Crop the field around one cell.')
    if len(ids):
        centers=np.array(nd.center_of_mass(m,lab,ids))
        if state is None:
            costs=np.linalg.norm(centers-c,axis=1)
            ok=np.ones(len(ids),bool)
            margin=5.
        else:
            prev,velocity,size,lost=state
            scale=max(6.,np.sqrt(size/np.pi))
            dist=np.linalg.norm(centers-(prev+velocity*(lost+1)),axis=1)/scale
            ratio=area[ids]/size
            costs=dist+1.5*np.abs(np.log(ratio))
            ok=(dist<=min(3.,1.7+.4*lost))&(ratio>.55)&(ratio<1.8)
            margin=.38
        valid=np.flatnonzero(ok)
        if len(valid):
            order=valid[np.argsort(costs[valid])]
            j=order[0]
            target=lab==ids[j]
            ambiguous=len(order)>1 and costs[order[1]]-costs[j]<margin
            note='Multiple close candidates. Verify identity.' if ambiguous else ''
            if state is not None and lost:note='Reacquired after a gap. Verify identity.'
            if border(target):note='Touches an edge. Exclude an incomplete cell.'
            v=(centers[j]-prev)/(lost+1) if state is not None else np.zeros(2)
            nxt=(centers[j],v,area[ids[j]],0)
            if note and state is not None and (ambiguous or border(target)):nxt=(prev,velocity,size,lost+1)
            return target,nxt,note
    if state is not None:state=(*state[:3],state[3]+1)
    return np.zeros_like(m),state,'Target lost. Draw the cell or exclude this frame.'

def inputs(files,c):
    if c['input']=='video':
        if len(files)!=1:raise ValueError('Choose one clip.')
        info,z=recording_video.decode(files[0])
        if not info['fps_exact']:raise ValueError('Use a constant-rate clip.')
        fps=a.number(float(Fraction(info['fps_exact'])),.01,1000)
        with zipfile.ZipFile(io.BytesIO(z)) as arc:
            return [arc.read(q['filename']) for q in info['frames']],fps
    return files,a.number(c.get('fps') or 0,.01,1000) if len(files)>1 else None

def propose(mode,files,c):
    if mode not in ('cell','structure','compare','movie','track'):raise ValueError('Unsupported tool.')
    method=c.get('method')
    gaps=mode=='movie' and method=='gaps'
    meta=dict(version='Essentials 2.3',sha256=[hash_bytes(f) for f in files],method=method)
    d=dict(mode=mode,title=a.titles[mode],cols=list(a.cols[mode]),rows=[],notes=[],demo=False,meta=meta)
    frames=[]
    if gaps:
        d=a.compute('movie',files,c)
        d['meta'].update(meta)
        for r in d['rows']:
            img,mask=[e.load(base64.b64decode(v.split(',')[1])) for v in r['pics'][:2]]
            frames.append((img,b.binary(mask),r['note'] if r['status']!='Pass' else ''))
        return d,frames
    if mode=='movie' and method=='aggregate':
        payloads,fps=inputs(files,c)
        meta.update(fps=fps)
        return rbca23.propose(d,payloads,c)
    if method not in ('light','dark','native','masks'):raise ValueError('Select a detection method.')
    if mode=='compare':
        payloads=files;fps=None
        if len(files)!=(2 if method=='masks' else 1):raise ValueError('Choose one source or two masks.')
    else:payloads,fps=inputs(files,c)
    if mode in ('structure','cell') and len(payloads)!=1:raise ValueError('Choose one image.')
    if mode=='track' and (len(payloads)==2 or len(payloads)>100):
        raise ValueError('Use one still or 3–100 frames for tracking.')
    if len(payloads)>200:raise ValueError('Use at most 200 frames.')
    meta.update(fps=fps,timing='Container fps' if c['input']=='video' else 'Supplied fps' if fps else 'Still')
    pixels=0;state=None
    for i,raw in enumerate(payloads):
        img=e.load(raw)
        pixels+=img.size
        if pixels>16000000:raise ValueError('Limit input to 16 million channel pixels.')
        if i and img.shape[:2]!=frames[0][0].shape[:2]:raise ValueError('Use matching image dimensions.')
        warning=''
        if method=='masks':
            mask=b.binary(img)
        elif method=='native':
            if mode not in ('cell','track'):raise ValueError('Choose light or dark.')
            x=b.native.decode_image(raw)
            pred=b.native.infer(x,e.model())
            mask=np.asarray(pred['mask'],bool)
            warning=' '.join(map(str,pred['details']['qc_flags']))[:240]
            meta['model']=b.native.verify_science()['name']
        else:
            mask=detect(img,method=='dark',40 if mode=='structure' else 16,mode in ('movie','track','cell'))
            if mode in ('track','cell'):
                mask,state,warning=follow(mask,state)
        if not mask.any():warning='No target found. Draw a mask or change the detection method.'
        if mode=='movie' and mask.mean()>.60:warning='Dense foreground. Check polarity and merged regions.'
        frames.append((img,mask,warning))
    if mode=='compare' and method!='masks':
        frames.append((img,np.zeros_like(mask),'Draw a separate reference outline using the brush. Fill its interior.'))
    meta.update(width=img.shape[1],height=img.shape[0])
    return d,frames

def run(mode,files,c,review=None):
    if mode=='movie' and c.get('method')=='texture':return rbca23.texture(files,c)
    agg=mode=='movie' and c.get('method')=='aggregate'
    d,frames=propose(mode,files,c)
    meta=d['meta'];n=len(frames)
    initial=[digest(m) for _,m,_ in frames]
    token=hash_bytes(json.dumps([mode,c,meta['sha256'],initial],sort_keys=True).encode())
    if review is None:
        return dict(editor=True,token=token,fps=meta.get('fps'),frames=[
            dict(src=e.uri(img),mask=e.uri(m.astype('uint8')*255),**(rbca23.preview(img,m,c) if agg else dict(warning=warn)))
            for img,m,warn in frames])
    if (not re.fullmatch('[A-Za-z0-9_]{1,16}',review.get('code','')) or review.get('token')!=token
        or review.get('inspected') is not True or review.get('count')!=n):
        raise ValueError('Inspect and approve the current frames first.')
    skip=review.get('skip',[])
    if not isinstance(skip,list) or any(type(i)!=int or not 0<=i<n for i in skip) or (skip and ((mode!='track' and not agg) or n==1)):
        raise ValueError('Invalid exclusion.')
    edits=review.get('edits',{})
    if not isinstance(edits,dict) or not set(edits)<=set(map(str,range(n))):raise ValueError('Unknown frame.')
    masks=[];history=[];changed=0
    for i,(img,m,warn) in enumerate(frames):
        if str(i) in edits:
            bits=base64.b64decode(edits[str(i)],validate=True)
            if len(bits)!=(m.size+7)//8:raise ValueError('Edited mask has the wrong dimensions.')
            m=np.unpackbits(np.frombuffer(bits,np.uint8),count=m.size).reshape(m.shape).astype(bool)
        delta=int(np.count_nonzero(m!=frames[i][1]))
        changed+=bool(delta)
        if i not in skip:
            if mode in ('cell','track') and (m.sum()<8 or m.sum()>200000 or border(m) or nd.label(m,conn)[1]!=1 or single_cell(m)['minor_axis_px']<=0):
                raise ValueError(f'Frame {i+1} needs one complete interior cell. Correct it or exclude it.')
            if mode in ('compare','structure') and not m.any():raise ValueError(f'Select an area in panel {i+1}.')
            if m.all() and not agg:raise ValueError(f'Frame {i+1} selects the entire field. Check polarity.')
        masks.append(m)
        history.append(dict(frame=i+1,action='Excluded' if i in skip else 'Edited' if delta else 'Accepted',
            changed_pixels=delta,proposal_sha256=initial[i],final_sha256=digest(m),warning=warn))
    if len(set(skip))==n:raise ValueError('No usable frames remain.')
    meta['review']=dict(code=review['code'],utc=datetime.now(timezone.utc).isoformat(),frames=n,corrected=changed,excluded=len(set(skip)))
    d['history']=history
    if c.get('practice'):
        d['demo']=True;meta['demo']=True
    gaps=mode=='movie' and c['method']=='gaps'
    if agg:
        labels=rbca23.groups(d,frames,masks,c,skip)
    elif gaps and not changed:
        for i,r in enumerate(d['rows']):r['note']='Accepted mask. '+r['note']
        d['notes']=[x for x in d['notes'] if not x.startswith('Correlations describe')]
    else:
        measure(d,frames,masks,c,skip,gaps)
    if gaps:
        d['notes'].append('Segmentation input · '+meta['settings']['rbcSegmentationInputSource']+' · centre '+str(round(100*meta['settings']['cropFrac']))+'%.')
    d['notes'].insert(0,f'{n} mask{"s" if n!=1 else ""} reviewed. {changed} corrected and {len(set(skip))} excluded. See the workbook for the review history.')
    if c.get('practice'):d['notes'].insert(0,'Practice example only. Review actions are for interface testing.')
    d=reports.finish(b.json_safe(d))
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for i,m in enumerate(masks):
            if i not in skip:z.writestr(f'mask_{i+1:03}.png',png(m))
        if agg:rbca23.archive(z,d,labels)
        z.writestr('review.json',json.dumps(dict(history=history,review=meta['review'],sources=meta['sha256'],method=meta['method'],fps=meta.get('fps')),indent=2))
    d['downloads']['zip']=reports.b64(buf.getvalue())
    return d


def measure(d,frames,masks,c,skip,gaps):
    mode=d['mode'];meta=d['meta'];fps=meta.get('fps')
    rows=d['rows']=[]
    d.pop('timing',None);d.pop('matrix',None)
    if mode=='compare':
        r=e.analyse('compare',[png(m) for m in masks],{})
        rows.append(a.row(r['values'],r['pics'],'Review','Review agreement on the aligned grid.'))
        d['notes']=['Teal indicates shared area. Orange is extra and purple is missing. A reference drawn here is a visual comparison, not independent validation.']
        return
    if mode=='movie':
        d['title']='RBC gaps · Reviewed geometry' if gaps else 'RBC aggregation · Cell detection'
        d['cols']=[('Gap coverage' if gaps else 'Cell coverage','%','White pixels as a percentage of the analysed field.'),
            ('Gap count' if gaps else 'Detected regions','','Separate connected white regions. Merged cells can count as one.'),
            ('Mean diameter','px','Mean diameter of circles with the same areas as the selected regions.'),
            ('Mean area','px²','Mean area per connected region, including edge regions.')]
        d['notes']=(['Edited gap masks use the centre crop. All geometry is recalculated. Normalized scores and half-time are withheld because their quality checks apply to automatic segmentation.'] if gaps else
            ['Cell detection covers the full field. Connected regions are candidates. Touching cells may merge, and edge fragments may inflate counts. Count and coverage do not measure aggregation kinetics.'])
        meta['view']='geometry'
    if mode in ('track','cell'):
        d['notes']=['Elongation describes shape. A still cannot show change over time. Mechanical interpretation requires independent loading information.']
        if mode=='track':
            d['title']='Cell elongation' if len(frames)==1 else 'Dynamic deformation'
            d['cols']=list(a.cols['track'])+[('Centre X','px','Horizontal mask centroid from the left.'),('Centre Y','px','Vertical mask centroid from the top.')]
            if len(frames)>1:
                d['notes'].append('Check identity at crossings and after missing frames. Exclusions leave breaks in the curves.')
                if c['method'] in ('light','dark'):d['notes'].append('Tracking starts nearest the centre, then uses predicted motion and size. Manual changes apply to the current frame only.')
    if mode=='structure':d['notes']=['Each connected white patch counts as one region. Automatic thresholding removes small specks before review.']
    for i,((img,_,warn),m) in enumerate(zip(frames,masks)):
        t=i/fps if fps else None
        h=d['history'][i]
        note=h['action']+'. '+(warn if warn else '')
        if i in skip:
            rows.append(a.row([None]*len(d['cols']),[e.uri(img)],'Withheld',note,t))
            continue
        if mode in ('cell','track'):
            r=single_cell(m)
            if mode=='track':
                y,x=nd.center_of_mass(m)
                v=[r[k] for k in ('image_derived_DI','aspect_ratio','area_px2','circularity','solidity','major_axis_px','minor_axis_px')]+[x,y]
            else:
                v=[r[k] for k in ('area_px2','equivalent_diameter_px','circularity','aspect_ratio','solidity','image_derived_DI','perimeter_px','major_axis_px','minor_axis_px')]
        else:
            lab,n=nd.label(m,conn);areas=np.bincount(lab.ravel())[1:]
            v=[100*m.mean(),n]
            if mode=='movie':v.append(2*np.mean(np.sqrt(areas/np.pi)) if n else None)
            v.append(areas.mean() if n else None)
            if border(m):note+=' Edge regions included.'
            if not n:note+=' No regions detected.'
        rows.append(a.row(v,e.view(img,m),'Review' if warn or border(m) or not m.any() else 'Pass',note,t))
    if c.get('scale'):
        factor=a.number(c['scale'],1e-6,1e4)
        meta['user_um_per_pixel']=factor
        for i,(name,unit,_) in enumerate(list(d['cols'])):
            if unit not in ('px','px²'):continue
            d['cols'].append((name,unit.replace('px','µm'),'Converted with the supplied isotropic scale.'))
            for r in rows:r['v'].append(None if r['v'][i] is None else r['v'][i]*factor**(2 if unit=='px²' else 1))
