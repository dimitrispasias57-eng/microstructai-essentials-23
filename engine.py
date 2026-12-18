"""Small adapters for the v5.2 research engine. No changes to its models or formulas."""
import backend as b
from functools import lru_cache
import base64, io, json, zipfile, re
from fractions import Fraction
from threading import Lock
analysis_lock=Lock()
import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion
import recording_video

b.verify_vendors()
model=lru_cache(maxsize=1)(b.native.load_model)

def uri(img):
    return 'data:image/png;base64,'+base64.b64encode(b.native.png_bytes(img)).decode()

def view(a,mask):
    src=b.display_u8(a) if a.dtype!=np.uint8 else a.copy()
    if src.ndim==2:src=np.repeat(src[...,None],3,2)
    if src.shape[:2]!=mask.shape:raise ValueError('The preview and mask use different grids. No overlay has been created.')
    rgb=src.copy()
    rgb[mask&~binary_erosion(mask)]=[255,164,50]
    return [uri(src),uri(mask.astype('uint8')*255),uri(rgb)]

def load(raw):
    with Image.open(io.BytesIO(raw)) as im:
        if im.format not in ('JPEG','PNG','TIFF','BMP') or im.width*im.height>1000000 or min(im.size)<8 or getattr(im,'n_frames',1)!=1:
            raise ValueError('Choose a single image of up to one million pixels. Image stacks need the advanced app.')
        if im.mode not in ('L','RGB','1'):raise ValueError('Use an 8-bit grayscale or RGB image without transparency.')
        if im.mode=='1':return np.array(im.convert('L'))
        return np.array(im)

def analyse(mode,files,config,*,demo=False):
    stills=mode=='movie' and config.get('input')=='images'
    if mode not in ('cell','structure','compare','movie') or not files or not stills and len(files)!=(2 if mode=='compare' else 1):
        raise ValueError('Check the number of input files.')
    raw=files[0]
    meta={'engine':'MicroStructAI 5.2 · research only','sha256':[b.native.sha_bytes(f) for f in files]}
    ans={'meta':meta,'warnings':[]}
    if mode!='movie' and max(map(len,files))>8*1024**2:raise ValueError('Use an image below 8 MiB.')
    if mode=='compare':
        pred,ref=[b.binary(load(f)) for f in files]
        if not pred.any():raise ValueError('The proposed mask is empty. White pixels should show the object.')
        out=b.compare_masks(pred,ref)
        overlay=np.full((*pred.shape,3),[19,33,41],np.uint8)
        overlay[pred&ref]=[65,208,174]
        overlay[pred&~ref]=[251,156,62]
        overlay[ref&~pred]=[179,148,253]
        ans.update(pics=[uri(m.astype('uint8')*255) for m in [pred,ref]]+[uri(overlay)],
                   values=[out[k]*100 for k in ['dice','precision','recall']])
        if out.get('multiple_raw_components'):ans['warnings'].append('Several separate regions are present. Overlap describes a whole mask, not individual cell matches.')
        a=pred
    elif mode=='movie':
        single=stills and len(files)==1
        if stills:
            from image_inputs import gap_frames
            frames=gap_frames(files)
            fps=config['fps'] if not single else 1
            info={'frames':[{'video_time_s':None if single else i/fps} for i in range(len(files))]}
        else:
            info,dat=recording_video.decode(raw)
            if not info['fps_exact']:raise ValueError('This clip has uneven timing. Use the advanced app to inspect timestamps.')
            fps=float(Fraction(info['fps_exact']))
            if not .01<=fps<=1000:raise ValueError('Check the recorded frame rate.')
            with zipfile.ZipFile(io.BytesIO(dat)) as z:
                frames=b.decode_batch([(n,z.read(n)) for n in z.namelist()])
        params=b.rbc_defaults()
        params['matlab_fps']=fps
        if config.get('settings'):params.update(config['settings'])
        result=b.analyze_rbc(frames,params)
        table=result['metrics']
        items=[]
        for i,p in enumerate(result['previews']):
            r=table.iloc[i]
            im=p.get('camera_crop_gray',p['image'])
            m=np.asarray(p['mask'],bool)
            score=r.get('AggIndex_QC') if r.get('trustedForScore')==True else None
            items.append(dict(t=info['frames'][i]['video_time_s'],pics=view(im,m),
                         values=[float(r['areaFrac'])*100,int(r['nObjects']),score]))
        if len(items)!=len(frames):raise ValueError('Incomplete recording. No summary generated.')
        from analysis import movie_metrics
        if single:
            ans.update(frames=items,fps=None,extra=[([r.get('mask_gapMeanDiam_px')],'Review','Check that white regions are gaps in the centre crop.')])
        else:ans.update(frames=items,fps=fps,extra=movie_metrics(table))
        meta.update(settings=params,timing='Container presentation timestamps, seconds from first frame')
        if stills:meta.update(timing='Single image, no timebase' if single else 'Ordered images at supplied constant fps')
        if single:meta['settings'].pop('matlab_fps',None)
        ans['warnings']=[] if single else [str(s) for s in result.get('warnings',[])[:6]]
        a=frames[0]['image']
    else:
        if mode=='cell':
            a=b.native.decode_image(raw)
            result=b.native.infer(a,model())
            mask=result['mask']
            d=result['details']
            if not d['mask_available'] or not mask.any():raise ValueError('No central outline was found. Check focus, cell position and the original pixel size.')
            meta['model']=b.native.verify_science()['name']
            ans['warnings']=[str(x) for x in d['qc_flags']]
            v=d['morphology']
            numbers=[v['area_px2'],v['equivalent_diameter_px'],v['circularity'],v['aspect_ratio'],v['solidity'],(v['major_axis_px']-v['minor_axis_px'])/(v['major_axis_px']+v['minor_axis_px']),v['perimeter_px'],v['major_axis_px'],v['minor_axis_px']]
        else:
            a=load(raw)
            if np.ptp(a)==0:raise ValueError('This image has no contrast. Choose a different field.')
            polarity=config.get('polarity','bright')
            if polarity not in ('bright','dark'):raise ValueError('Choose light or dark structures.')
            meta['settings']=dict(polarity=polarity,threshold='otsu',channel='Grayscale / luminance',min_area=40)
            rec=b.propose_general([{'image':a}],meta['settings'])[0]
            mask=rec['mask'].astype(bool)
            if not mask.any() or mask.all():raise ValueError('No usable separation. Switch light and dark or try an image with more contrast.')
            v,_=b.structural_core.measure_mask(mask)
            numbers=[v['areaFrac']*100,v['nObjects'],v['meanArea']]
        ans.update(pics=view(a,mask))
        meta['mask_sha256']=b.native.sha_bytes(b.native.png_bytes(mask.astype('uint8')*255))
        decision=config.get('review')
        if demo:ans.update(values=numbers)
        elif decision:
            if not (re.fullmatch(r'[A-Za-z0-9_-]{1,16}',decision.get('code','')) and decision.get('inspected') is True
                    and decision.get('mask')==meta['mask_sha256'] and decision.get('source')==meta['sha256'][0] and decision.get('grade')=='GOOD'):
                raise ValueError('Review the current outline and enter your initials.')
            ans.update(values=numbers)
            meta['review']=decision
    ans.update(width=a.shape[1],height=a.shape[0])
    return b.json_safe(ans)

