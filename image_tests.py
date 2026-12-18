"""Exercise image workflows with bundled examples only."""
from pathlib import Path
import analysis as a, base64, io, zipfile
from PIL import Image,ImageOps
root=Path(__file__).parent/'web/Samples'
def seq(folder):return [f.read_bytes() for f in sorted((root/folder).glob('*.png'))]
g=seq('GapsFrames');cell=seq('CellFrames')
cfg=dict(input='images',fps=1,identity=True)
def test(m,files,**kw):
    d=a.compute(m,files,{**cfg,**kw})
    if not d.get('pending'):
        assert len(d['rows'])==len(files)
        assert base64.b64decode(d['downloads']['pdf']).startswith(b'%PDF')
        assert zipfile.is_zipfile(io.BytesIO(base64.b64decode(d['downloads']['xlsx'])))
        assert len(base64.b64decode(d['downloads']['csv']))>50
    return d
def reject(*args,**kwargs):
    try:test(*args,**kwargs)
    except ValueError:return
    raise AssertionError('Expected rejection')
def review(files,**kw):
    d=test('track',files,**kw)
    assert d['pending'] and 'downloads' not in d and all(not r['v'] for r in d['rows'])
    decision=dict(grade='GOOD',utc='synthetic test',code='TEST',inspected=True,source=d['meta']['source_digest'],mask=d['meta']['mask_sha256'])
    reject('track',files,review={**decision,'source':'invalid'},**kw)
    return test('track',files,review=decision,**kw)
if __name__=='__main__':
    s=test('movie',g[:1],fps=None,scale=2)
    assert len(s['cols'])==4 and s['rows'][0]['t'] is None and s['rows'][0]['v'][3]==2*s['rows'][0]['v'][2] and 'matrix' not in s
    print('Still gaps',s['rows'][0]['v'])
    r=test('movie',g)
    assert 'matrix' in r and r['rows'][-1]['t']==11
    v=a.compute('movie',[(root/'Gaps.mp4').read_bytes()],{})
    assert [i['v'] for i in v['rows']]==[i['v'] for i in r['rows']]
    print('Video parity',len(g))
    s=review(cell[:1],fps=None)
    assert s['rows'][0]['t'] is None and 'matrix' not in s
    series=review(cell,scale=2)
    assert 'matrix' in series and series['rows'][-1]['t']==15
    ref=a.compute('track',seq('Track'),dict(fps=1,identity=True))
    delta=max(abs(i['v'][0]-j['v'][0]) for i,j in zip(series['rows'],ref['rows']))
    print('Maximum synthetic elongation difference',delta)
    assert delta<0.03
    z=io.BytesIO()
    ImageOps.invert(Image.open(io.BytesIO(cell[0]))).save(z,'JPEG')
    review([z.getvalue()],polarity='dark')
    review([(root/'Cell-X100.png').read_bytes()],polarity='native')
    reject('track',cell[:2])
    reject('track',cell[:3],fps=None)
    reject('track',cell[:3],identity=False)
    reject('track',[(root/'Flat.png').read_bytes()])
    reject('movie',g,fps=None)
    reject('movie',[g[0],cell[1]])
    print('All image workflow tests passed')
