"""Essentials 2.3. All state belongs to this request. Demo mode is offline only."""
import engine as e
import camera, io, json, math, base64, re
import numpy as np
import pandas as pd
from scipy.ndimage import laplace
from modules import qc_plotting, calibration
from legacy.accepted_beta6.research.product import rbc_temporal as temporal
b=e.b

titles=dict(cell='Single cell',movie='RBC aggregation',track='Dynamic deformation',structure='Image structure',
            compare='Compare masks',qc='Image quality',scale='Camera scale',camera='Camera settings',time='Response time')
area=('Area','px²','Number of pixels in the cell mask.')
circ=('Circularity','','A round outline approaches 1. Pixel edges can affect the estimate.')
ratio=('Aspect ratio','','Length of the major axis divided by the minor axis.')
solid=('Solidity','','Area divided by convex hull area. Indentations lower this value.')
elong=('Elongation index','','Long minus short axis, divided by their sum. Zero indicates equal axes.')
axes=[('Major axis','px','Long axis of the equivalent ellipse.'),('Minor axis','px','Short axis of the equivalent ellipse.')]
cols={
'cell':[area,('Equivalent diameter','px','Diameter of a circle with this area.'),circ,ratio,solid,elong,('Perimeter','px','Estimated length of the boundary.'),*axes],
'structure':[('Coverage','%','Share of the image covered by the mask.'),('Separate regions','','Each connected patch counts once. Touching shapes can merge.'),('Mean area','px²','Average pixel area per connected patch.')],
'compare':[('Dice overlap','%','Twice the overlap divided by the sum of both mask areas.'),('Precision','%','Share of the proposed mask inside the reference.'),('Recall','%','Share of the reference found in the proposal.')],
'movie':[('Gap coverage','%','White area in the centre crop. Descriptive even on excluded frames.'),('Gap count','','Number of separate white gaps. Check the overlay before interpreting.'),('AggIndex','/100','Combines SASI and GapScore. Relative to this sequence only.'),
('SASI','/100','Combines spatial correlation length, mean diameter and gap count.'),('Correlation length ξ','px','Horizontal distance over which the gap pattern stays similar.'),
('Mean gap diameter','px','Average equal-area circle diameter of the accepted gaps.'),('GapScore','/100','Combines diameter, gap area fraction, correlation length and gap count.'),
('PTI','/100','Combines the slope of the gap size distribution, correlation length and gap coverage.')],
'track':[elong,ratio,area,circ,solid,*axes],
'qc':[('Contrast range','/255','Difference between the 99th and 1st percentile of luminance.'),('Clipped pixels','%','Fraction at black or white. Check exposure and the background.'),('Edge variance','','Variance after a Laplacian filter. Compare only under matched settings. Noise also increases this value.'),('Mean intensity','/255','Average grayscale brightness.')],
'scale':[('Horizontal scale','µm/px','Mean of horizontal ruler readings.'),('Vertical scale','µm/px','Mean of vertical ruler readings.'),('Axis difference','%','Absolute difference divided by the mean of both axes.'),('Horizontal SD','µm/px','Scatter of repeated horizontal readings.'),('Vertical SD','µm/px','Scatter of repeated vertical readings.')],
'camera':[('Candidate','','Identifier in the settings search.'),('Search score','','Higher ranks better on these controls. This is not an accuracy percentage.'),('Minimum area','px²','Smallest retained region.'),('High threshold','','Threshold for strong gap pixels.'),('Low threshold','','Threshold for connected weaker pixels.')],
'time':[('Index','a.u.','Supplied structural signal. Frames marked invalid stay blank.')]
}
def number(value,lo=0,hi=1e6):
    v=float(value)
    if not math.isfinite(v) or not lo<=v<=hi:raise ValueError('Check number ranges and units.')
    return v

def row(v,pics=None,status='Pass',note='',t=None,label=''):
    return dict(v=v,pics=pics or [],status=status,note=note,t=t,label=label)

def movie_metrics(df):
    views=[qc_plotting.metric_view(df,key) for key in ['AggIndex','SASI','Xi','diameter','GapScore','PTI']]
    out=[]
    for i in range(len(df)):
        x=[v.iloc[i] for v in views]
        values=[a.value if a.status.startswith(('Accepted','Warning')) else None for a in x]
        status='Withheld' if values[0] is None else 'Review' if any(a.status!='Accepted' for a in x) else 'Pass'
        note=' '.join(dict.fromkeys(str(a.reason) for a in x if a.status!='Accepted'))
        out.append([values,status,note[:500]])
    return out

def timing(d,c,index):
    rows=d['rows']
    if not c.get('event'):
        d['notes'].append('Half-time withheld. Provide documented onset and baseline for timing.')
        return
    offset=number(c['onset'],0,rows[-1]['t'])
    if len(rows)<5:raise ValueError('Timing needs at least five observations.')
    f=pd.DataFrame([dict(time=r['t'],value=r['v'][index],valid=int(r['v'][index] is not None)) for r in rows])
    ctx=temporal.TimingContext(time_documented=True,event_known=True,event_offset_s=offset,
        initial_state_appropriate=True,evidence='Documented baseline and onset confirmed at input')
    d['meta']['onset_s']=offset
    d['notes'].append('Timing uses '+d['cols'][index][0]+'. Response relative to the documented event, not a validated biological half-time.')
    if not f.valid.any():
        d['notes'].append('No valid signal for timing.')
        return
    result=temporal.analyze_curve(f,'value',time_column='time',qc_column='valid',context=ctx)
    d['timing']=result['qualified_timing']
    for k,item in d['timing'].items():
        val=item['event_relative_s']
        d['notes'].append(k+' = '+(f'{val:.3g} s' if val is not None else 'withheld. '+', '.join(item['reason_codes'][:3])))

def scale_or_time(d,raw,c):
    if len(raw)>100000:raise ValueError('Use the small sample CSV format.')
    f=pd.read_csv(io.BytesIO(raw),dtype=str,keep_default_na=False)
    if d['mode']=='scale':
        if set(f.columns)!={'axis','distance_um','pixels'} or not 4<=len(f)<=100 or not f.axis.isin(['X','Y']).all():
            raise ValueError('Use the scale template and 2 or more measurements on each axis.')
        a=[]
        for axis in ['X','Y']:
            z=[number(r.distance_um,1e-6)/number(r.pixels,1) for r in f.itertuples() if r.axis==axis]
            if len(z)<2:raise ValueError('Provide at least two readings per axis.')
            a.append([np.mean(z),np.std(z,ddof=1)])
        (x,sx),(y,sy)=a
        diff=200*abs(x-y)/(x+y)
        d['rows']=[row([x,y,diff,sx,sy],status='Review' if diff>2 or sx/x>.02 or sy/y>.02 else 'Pass',note='Check repeatability and alignment. The 2% alert is a screening rule.')]
        d['meta']['readings']=f[['axis','distance_um','pixels']].astype({'distance_um':float,'pixels':float}).to_dict('records')
        d['notes']=['Scale applies only to the same objective, sensor settings and resolution. A drawn grid cannot calibrate a real instrument.']
    else:
        if list(f.columns)!=['time_s','value','valid'] or not 5<=len(f)<=200 or not f.valid.isin(['0','1']).all():
            raise ValueError('Use 5–200 rows with time_s,value,valid and 0 or 1 for valid.')
        for r in f.itertuples():
            valid=r.valid=='1'
            t=number(r.time_s)
            if (not d['rows'] and t!=0) or (d['rows'] and d['rows'][-1]['t']>=t):
                raise ValueError('Start at zero and use increasing elapsed seconds.')
            d['rows'].append(row([number(r.value,-1e9,1e9) if valid else None],t=t,status='Pass' if valid else 'Withheld',note='Validity supplied in CSV.'))
        timing(d,c,0)

def configure(d,files,c,demo):
    n=int(c['positive'])
    if not 2<=n<=len(files):raise ValueError('Choose the complete positive sequence.')
    fps=number(c['fps'],.01,1000)
    config=dict(base='USB camera RBC default',fps=fps,trials=int(c['trials']),start=None,name='Essentials 2 research',
        mode=camera.CONTROL if n<len(files) else camera.POSITIVE,control='Other matched control' if n<len(files) else 'not provided',synthetic=demo)
    groups=camera.prepare([(f'p{i:03}.png',f) for i,f in enumerate(files[:n])],[(f'n{i:03}.png',f) for i,f in enumerate(files[n:])],config)
    res,df,winner=camera.run(groups,config)
    flag=bool(res['negativeFalsePositiveDetected'])
    confidence=str(res['calibrationConfidence'])
    settings=res['recommendedSettings']
    d['meta'].update(configuration=config,winner=winner,confidence=confidence,settings=settings,false_positive=flag)
    d['notes']=[f'Candidate {winner} ranked first. Confidence is {confidence}. The preview shows its masks for each control.',
                'Inspect the overlays and test on independent recordings before use. Settings are never applied automatically.']
    if n==len(files):d['notes'].append('No negative control. False positives remain untested.')
    if not settings.get('enableMaxGapAreaFilter',True):d['notes'].append('Maximum gap filtering is off.')
    d['controls']=[]
    for key,source in zip(('positive','negative'),groups):
        if not source:continue
        z=res[key+'Analysis']
        if [p['filename'] for p in z['previews']]!=[a['name'] for a in source] or z['params']['matlab_fps']!=fps:
            raise ValueError('Could not verify the control sequence.')
        for i,p in enumerate(z['previews']):
            d['controls'].append(dict(label=key.title()+' '+str(i+1),pics=e.view(p.get('camera_crop_gray',p['image']),np.asarray(p['mask'],bool))))
    for r in df.sort_values('calibrationScore',ascending=False).itertuples():
        d['rows'].append(row([int(r.candidateID),r.calibrationScore,r.minAreaPx,r.kHi,r.kLo],status='Withheld' if flag else 'Review',label='Candidate '+str(r.candidateID),note='Ranking on supplied control data.'))
    if flag:d['notes'].append('Negative control triggered a false positive. Preset withheld.')
    elif not demo:
        from pathlib import Path
        sample_dir=Path(__file__).parent/'web'/'Samples'
        fixtures={b.native.sha_bytes(p.read_bytes()) for group in ('Control','Positive') for p in (sample_dir/group).glob('*.png')}
        sample=bool(fixtures.intersection(d['meta']['sha256']))
        if sample:d['notes'].append('Bundled synthetic controls detected. This preset is for testing only.')
        d['preset']=dict(version='Essentials 2',synthetic=sample,fps=fps,confidence=confidence,settings={k:settings[k] for k in calibration.TUNABLE_PARAMETER_KEYS})

def read_preset(raw,fps):
    if len(raw)>5000:raise ValueError('Use an Essentials 2 settings file.')
    p=json.loads(raw)
    if p.get('version')!='Essentials 2' or p.get('fps')!=fps:raise ValueError('Use an Essentials 2 preset with matching frame rate.')
    grid={**calibration.SEGMENTATION_GRID,**calibration.AUTO_START_GRID,**calibration.SAFETY_GRID}
    settings=p['settings']
    if set(grid)!=set(settings) or any(type(settings[k]) is bool or settings[k] not in grid[k] for k in grid):
        raise ValueError('Unknown settings. Use a preset from the camera tool.')
    return calibration._apply_max_gap_filter_option(settings)

def compute(mode,files,c,demo=False):
    d=dict(mode=mode,title=titles[mode],cols=list(cols[mode]),rows=[],notes=[],demo=demo,
           meta=dict(version='Essentials 2.3',sha256=[b.native.sha_bytes(f) for f in files],demo=demo))
    rows=d['rows']
    if mode in ('scale','time'):scale_or_time(d,files[0],c)
    elif mode=='camera':configure(d,files,c,demo)
    elif mode=='qc':
        a=e.load(files[0])
        x=a.astype(float)
        if x.ndim==3:x=x@np.array([.2126,.7152,.0722])
        low,high=np.percentile(x,[1,99])
        clip=100*np.mean((x<.5)|(x>254.5))
        v=[high-low,clip,np.var(laplace(x)),np.mean(x)]
        status,note=('Withheld','No usable contrast. Check focus, illumination and file selection.') if v[0]<2 else ('Review','Check clipping or low contrast before analysis.') if v[0]<25 or clip>5 else ('Pass','No exposure flag. Inspect focus visually.')
        rows.append(row(v,[e.uri(a)],status,note))
        d['notes']=['Screening rules for 8-bit images. Contrast below 2 stops interpretation. Below 25 or over 5% clipped calls for review. These thresholds do not certify focus.']
    elif mode=='track':
        if c.get('identity') is not True:raise ValueError('Confirm one reviewed cell throughout.')
        from image_inputs import originals,single_cell
        original=c.get('input')=='images'
        single=original and len(files)==1
        fps=None if single else number(c.get('fps') or 0,.01,1000)
        if original:
            masks,previews=originals(d,files,c,row)
            if masks is None:return b.json_safe(d)
        else:
            masks=[]; pixels=0
            for f in files:
                a=b.binary(e.load(f))
                pixels+=a.size
                if pixels>6000000:raise ValueError('Limit the series to six million pixels total.')
                masks.append(a)
            previews=[[e.uri(m.astype('uint8')*255)] for m in masks]
        if single:
            times=[None]
            data=[single_cell(masks[0])]
        else:
            times=[i/fps for i in range(len(files))]
            cfg=b.dynamics.Config(track_id='Cell-1',identity_confirmed=True,baseline_window=(0,2/fps))
            data=b.dynamics.masks_to_rows(times,masks,cfg)
            if isinstance(data,tuple):data=data[-1]
        for t,pics,r in zip(times,previews,data):
            keys=['image_derived_DI','aspect_ratio','area_px2','circularity','solidity','major_axis_px','minor_axis_px']
            rows.append(row([r.get(k) if r['eligible'] else None for k in keys],pics,
                'Withheld' if not r['eligible'] else 'Review' if r['qc'] else 'Pass',', '.join(r['qc']) or 'Reviewed mask is a single interior component.',t))
        d['meta'].update(fps=fps,identity_confirmed=True)
        if single:
            d['title']='Cell elongation · Single image'
            d['notes'].insert(0,'This is a shape measurement from one outline. Changes over time and mechanical deformability cannot be inferred.')
        else:d['notes']+=['Shape changes in one supplied track. The elongation index describes geometry. A mechanical deformability or stiffness measurement would require documented loading and an appropriate experiment.']
    else:
        cfg=dict(polarity=c.get('polarity','bright'),review=c.get('review'))
        images=mode=='movie' and c.get('input')=='images'
        if images:
            cfg.update(input='images',fps=number(c.get('fps') or 0,.01,1000) if len(files)>1 else None)
        elif mode=='movie' and len(files)==2:
            if c.get('presetOK') is not True:raise ValueError('Confirm your camera setup before using a preset.')
            if len(files[1])>5000:raise ValueError("Choose a small settings file.")
            if json.loads(files[1]).get('synthetic'):
                from pathlib import Path
                if files[0] not in [(Path(__file__).parent/'web'/'Samples'/name).read_bytes() for name in ('Clustering.mp4','Gaps.mp4')]:
                    raise ValueError('Practice presets only work with the bundled videos.')
                d['meta']['practice_preset']=True
            cfg['settings']=read_preset(files[1],number(c.get('presetRate'),.01,1000))
        if mode=='movie' and c.get('profile'):
            if c['profile'] not in ('original','raw'):raise ValueError('Select processed or raw grayscale for gap analysis.')
            size=number(c.get('crop',70),40,100)/100
            if cfg.get('settings') and (size!=.70 or c['profile']!='original'):
                raise ValueError('Camera presets require the original processed input and a 70% crop.')
            cfg.setdefault('settings',{}).update(cropFrac=size,rbcSegmentationInputSource='Raw grayscale crop (legacy app)' if c['profile']=='raw' else 'MATLAB Iraw01 processed grayscale')
        res=e.analyse(mode,files if images else files[:2] if mode=='compare' else files[:1],cfg,demo=demo)
        d['meta'].update({k:v for k,v in res['meta'].items() if k!='sha256'},width=res['width'],height=res['height'])
        if mode=='movie':
            if c.get('presetOK') and c.get('presetRate') and abs(res['fps']-float(c['presetRate']))>1e-6:raise ValueError('Preset and video frame rates differ.')
            d['meta']['fps']=res['fps']
            for f,(vals,status,note) in zip(res['frames'],res['extra']):
                rows.append(row(f['values'][:2]+vals,f['pics'],status,note or 'Frame accepted by the gap quality checks.',f['t']))
            if images and len(files)==1:
                d['title']='RBC gaps · Single image'
                d['cols']=d['cols'][:2]+[cols['movie'][5]]
                d['notes']=['The white mask shows gaps between cells in the centre crop. A still image cannot establish aggregation over time. Relative indices and half-time require a sequence.']
            else:
                n=sum(r['v'][2] is not None for r in rows)
                d['notes']=[f'{n} of {len(rows)} frames have a usable AggIndex. The white mask shows gaps between cells. Gap coverage and count describe the mask even where scores are withheld.',
                    'Scores are exploratory and normalized within this recording. Compare trends within the run. The default analysis uses the central 70% of each dimension.']
                if c.get('event') and len(rows)>=5:timing(d,c,2)
                else:d['notes'].append('Half-time requires a documented event, an initial baseline and enough accepted frames.')
        else:
            if 'values' not in res:
                d['pending']=True
                rows.append(row([],res['pics'],'Review','Inspect the original, white mask and orange boundary.'))
                d['notes']=res['warnings']
                return b.json_safe(d)
            rows.append(row(res['values'],res['pics'],'Review' if res['warnings'] else 'Pass','Practice example.' if demo else 'Mask reviewed.' if mode!='compare' else 'Aligned masks supplied.'))
            d['notes']=[{'compare':'Teal marks shared pixels. Orange shows extra pixels and purple shows missing ones. Agreement depends on reference quality.',
                       'structure':'A connected network may count as one region. The brightness threshold removes regions smaller than 40 pixels.',
                       'cell':'The model proposes a boundary for one centred, original-scale DPC crop. Shape alone cannot determine mechanical response.'}[mode]]
        d['notes']+=res['warnings'][:4]
    if c.get('scale') and mode in ('track','cell','structure','movie'):
        factor=number(c['scale'],1e-6,1e4)
        d['meta']['user_um_per_pixel']=factor
        for i,(name,unit,helptext) in enumerate(list(d["cols"])):
            if unit not in ['px','px²']:continue
            d['cols'].append((name,unit.replace('px','µm'),'Converted using the supplied isotropic scale.'))
            for r in rows:r['v'].append(None if r['v'][i] is None else r['v'][i]*factor**(2 if unit=='px²' else 1))
    if mode=='track' and len(files)>1:
        d['notes'].append('Chronological order follows the numbered filenames. Each step is one frame interval.')
    if demo:d['notes'].insert(0,'Practice data only. No human grade or instrument calibration is recorded.')
    d=b.json_safe(d)
    from reports import finish
    return finish(d)
