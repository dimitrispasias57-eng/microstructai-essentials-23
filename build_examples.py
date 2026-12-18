from pathlib import Path
import json,io,base64,csv,zipfile,logging
import analysis
logging.disable(logging.WARNING)
s=Path('web/Samples')
out=Path('web/examples')
out.mkdir(exist_ok=True)
def paths(name):return sorted((s/name).glob('*.png'))
def build(key,m,files,**c):
    d=analysis.compute(m,[p.read_bytes() for p in files],c,demo=True)
    data={k:base64.b64decode(v) for k,v in d['downloads'].items()}
    assert data['pdf'].startswith(b'%PDF-') and data['pdf'].rstrip().endswith(b'%%EOF')
    assert zipfile.ZipFile(io.BytesIO(data['xlsx'])).testzip() is None
    assert len(list(csv.reader(io.StringIO(data['csv'].decode('utf-8-sig')))))==1+len(d['rows'])
    assert 'preset' not in d and not d.get('pending')
    if m=='time':assert abs(d['timing']['t50']['event_relative_s']-12.5)<1e-8
    if m=='scale':assert d['rows'][0]['v'][:2]==[.5,.5]
    if m=='compare':assert round(d['rows'][0]['v'][0],2)==87.04
    if key=='Gaps':assert 0<d['summary'][2][0]<12 and d['matrix'][2][2][0]>.999
    if key=='Clustering':assert d['summary'][2][0]==0
    if key=='Flat':assert d['rows'][0]['status']=='Withheld'
    if key=='Particles':assert d['rows'][0]['v'][1]==7
    if key=='Cell-X100':assert d['rows'][0]['v'][0]==569
    if m=='track':assert len(d['rows'])==16
    if m=='camera':assert len(d['controls'])==10
    (out/(key+'.json')).write_text(json.dumps(d,allow_nan=False,separators=(',',':')),encoding='utf-8')
    print(key,len(d['rows']),[a[0] for a in d['summary']],flush=True)
if __name__=='__main__':
    build('Timing','time',[s/'Timing.csv'],onset=5,event=True)
    build('Scale','scale',[s/'Scale.csv'])
    build('Track','track',paths('Track'),fps=1,identity=True)
    build('Flat','qc',[s/'Flat.png'])
    build('Focus','qc',[s/'Fibres.png'])
    build('Masks','compare',[s/'Prediction.png',s/'Reference.png'])
    for k in ['Particles','Fibres']:build(k,'structure',[s/(k+'.png')],polarity='dark' if k=='Particles' else 'bright')
    for p in s.glob('Cell-*.png'):build(p.stem,'cell',[p])
    for key in ['Gaps','Clustering']:build(key,'movie',[s/(key+'.mp4')])
    build('Camera','camera',paths('Positive')+paths('Control'),positive=5,fps=1,trials=2)
