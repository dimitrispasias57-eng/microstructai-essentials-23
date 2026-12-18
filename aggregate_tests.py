"""Software checks on synthetic inputs. These are not validation on blood samples."""
import studio as s, aggregate as ag, numpy as np
from pathlib import Path
import io,base64,zipfile,csv
from PIL import Image
root=Path('web/Samples')
def pack(m):return base64.b64encode(np.packbits(m).tobytes()).decode()
def workflow(files,opts,action=None):
    run=lambda v=None:s.run('movie',files,opts,v)
    p=run()
    if not p.get('editor'):return p
    v=dict(inspected=True,code='AI_TEST',count=len(p['frames']),token=p['token'],edits={},skip=[])
    if action:action(v,p)
    return run(v)
def invalid(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('Expected input rejection')
def test():
    files=[f.read_bytes() for f in sorted((root/'Groups').glob('*.png'))]
    video=[(root/'Groups.mp4').read_bytes()]
    c=dict(method='aggregate',resolved=True,diameter=28,polarity='dark',profile='raw',crop=100,input='images',fps=2)
    truth=list(csv.DictReader((root/'Groups/Expected.csv').open()))
    for source,kind in [(files,'images'),(video,'video')]:
        d=workflow(source,dict(c,input=kind,scale=.5))
        print(kind,[r['v'][:2]+[r['v'][4]] for r in d['rows']])
        assert len(d['rows'])==12 and len(d['matrix'])==8
        for r,t in zip(d['rows'],truth):
            assert r['v'][0]==int(t['groups']) and r['v'][4]==int(t['cells']) and r['t']==float(t['seconds'])
            assert r['v'][1]==(int(t['cells_per_group']) if t['cells_per_group'] else None)
            assert r['v'][2] is None or r['v'][-1]==.25*r['v'][2]
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(d['downloads']['zip']))) as z:
            assert len(z.namelist())==39 and z.testzip() is None
            im=np.asarray(Image.open(io.BytesIO(z.read('cells/005.png'))))
            assert len(np.unique(im[im>0]))==9
            assert np.asarray(Image.open(io.BytesIO(z.read('groups/005.png')))).max()==3
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(d['downloads']['xlsx']))) as z:
            assert b'Individual regions' in z.read('xl/workbook.xml')
    def edit(v,p):
        m=s.e.load(base64.b64decode(p['frames'][0]['mask'].split(',')[1]))>0
        m[:75]=False
        v['edits']['0']=pack(m)
        v['skip']=[1]
    d=workflow(files[4:7],c,edit)
    assert d['rows'][0]['v'][0]==2 and d['rows'][0]['v'][4]==6 and d['rows'][1]['status']=='Withheld'
    invalid(lambda:workflow(files,dict(c,resolved=False)))
    invalid(lambda:workflow(files,dict(c,diameter=0)))
    invalid(lambda:workflow(files,dict(c,fps='')))
    for profile in ['original','local']:
        d=workflow(files[:1],dict(c,profile=profile))
        print(profile,d['rows'][0]['v'])
    assert ag.split(np.ones((100,100),bool),28)[0][0] is None
    for prof in ('raw','original'):
        d=workflow([(root/'Gaps.png').read_bytes()],dict(input='images',method='gaps',profile=prof,crop=80))
        assert d['meta']['settings']['cropFrac']==.8
        print(d['meta']['settings']['rbcSegmentationInputSource'])
    d=workflow(video,dict(input='video',method='texture'))
    assert len(d['rows'])==12 and len(d['matrix'])==5
    assert ag.texture(np.zeros((96,96),np.uint8))[3] is None
    compact=s.run('movie',[bytes(448*336)]*119,dict(input='images',fps=1,compact=True,method='texture',crop=70))
    assert len(compact['rows'])==119 and compact['rows'][-1]['t']==118
    print('Aggregate and texture checks passed')
if __name__=='__main__':test()
