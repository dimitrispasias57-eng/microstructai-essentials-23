"""Offline release checks. No external files or human reviews."""
import analysis as a,logging,base64,json,io,zipfile,csv
from pathlib import Path
from streamlit.testing.v1 import AppTest
logging.disable(logging.WARNING)
s=Path('web/Samples')
def raw(k):return (s/k).read_bytes()
def seq(k):return [f.read_bytes() for f in sorted((s/k).glob('*.png'))]
def rejects(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('Expected rejection')
def run():
    assert not AppTest.from_file('app.py',default_timeout=45).run().exception
    assert a.b.verify_vendors()==69
    with zipfile.ZipFile('web/Samples.zip') as archive:
        assert all(raw(k)==archive.read(k) for k in archive.namelist())
    for m,f,pol in [('cell','Cell-X100.png','bright'),('structure','Particles.png','dark')]:
        files=[raw(f)]
        c=dict(polarity=pol,scale=.5)
        res=a.compute(m,files,c)
        assert res['pending'] and not res['rows'][0]['v'] and 'downloads' not in res
        meta=res['meta']
        c['review']=dict(code='TEST',grade='GOOD',mask='wrong',source=meta['sha256'][0],inspected=True,utc='automated fixture')
        rejects(lambda:a.compute(m,files,c))
        c['review']['mask']=meta['mask_sha256']
        d=a.compute(m,files,c)
        assert d['rows'][0]['v'][9 if m=='cell' else 1]==(569*.25 if m=='cell' else 7)
        print(m,'gated review, mismatch rejection, measurements OK',flush=True)
    rejects(lambda:a.compute('compare',[raw('Cell-X100.png'),raw('Prediction.png')],{}))
    rejects(lambda:a.compute('cell',[raw('Fibres.png')],{}))
    rejects(lambda:a.compute('track',seq('Track'),dict(fps=1,identity=False)))
    rejects(lambda:a.compute('time',[b'time_s,value,valid\n0,1,1\n1,2,1\n1,3,1\n3,4,1\n4,5,1'],dict(event=True,onset=1)))
    rejects(lambda:a.compute('scale',[b'axis,distance_um,pixels\nX,5,10\nY,5,10'],{}))
    rejects(lambda:a.compute('movie',[b'bad video'],{}))
    rejects(lambda:a.compute('camera',seq('Positive')*2,dict(positive=5,fps=1,trials=2)))
    print('negative cases OK',flush=True)
    r=a.compute('camera',seq('Positive')+seq('Control'),dict(positive=5,fps=1,trials=2))
    preset=json.dumps(r['preset']).encode()
    rejects(lambda:a.read_preset(preset,2))
    assert a.read_preset(preset,1)
    print('calibration generated, rate mismatch rejected',flush=True)
    r=a.compute('movie',[raw('Gaps.mp4'),preset],dict(presetOK=True,presetRate=1,event=True,onset=1))
    assert len(r['rows'])==12 and 'matrix' in r
    print('preset applied, timing, matrix OK',flush=True)
    for f in Path('web/examples').glob('*.json'):
        d=json.loads(f.read_text())
        for row in d['rows']:
            assert len(row['v'])==len(d['cols'])
            if d['mode']=='movie' and row['status']=='Withheld':assert row['v'][2] is None
        assert d['demo'] and len(d['downloads'])==3
    print('PASS')
if __name__=='__main__':run()
