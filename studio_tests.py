"""No study inputs. All reviewer actions below are simulated for testing."""
from pathlib import Path
import studio as s,base64,io,zipfile,numpy as np
root=Path('web/Samples')
def pack(m):return base64.b64encode(np.packbits(m).tobytes()).decode()
def read(u):return s.e.load(base64.b64decode(u.split(',')[1]))>0
def rejects(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('Expected rejection')
def test(mode,f,method,modify=False,skip=None,**kwargs):
    files=[(root/k).read_bytes() for k in ([f] if type(f)==str else f)]
    c=dict(input='video' if type(f)==str and f.endswith('mp4') else 'images',method=method,**kwargs)
    run=lambda v=None:s.run(mode,files,c,v)
    p=run();frames=p['frames']
    assert 'downloads' not in p and 'rows' not in p
    v=dict(inspected=True,code='AI_TEST',count=len(frames),token=p['token'],edits={},skip=skip or [])
    m=read(frames[0]['mask'])
    if modify:
        if mode=='compare':v['edits']['1']=pack(m)
        else:v['edits']['0']=pack(s.nd.binary_erosion(m))
    if mode=='cell':
        rejects(lambda:run(dict(v,token='invalid')))
        rejects(lambda:run(dict(v,edits={'0':pack(np.zeros_like(m))})))
        rejects(lambda:run(dict(v,edits={'0':'AA=='})))
    d=run(v)
    print(mode,f,method,d['rows'][0]['v'][:3],len(d['rows']),d['meta']['review']['corrected'])
    assert d['meta']['review']['corrected']==int(modify)
    assert base64.b64decode(d['downloads']['pdf']).startswith(b'%PDF')
    for k in ('zip','xlsx'):
        z=zipfile.ZipFile(io.BytesIO(base64.b64decode(d['downloads'][k])))
        assert z.testzip() is None
        if k=='zip':assert len(z.namelist())==1+len(frames)-len(v['skip'])
        else:assert b'Mask review' in z.read('xl/workbook.xml')
    return d
if __name__=='__main__':
    d=test('movie','CellField.png','dark',scale=.5)
    assert d['rows'][0]['v'][1]==8
    test('movie','CellField.mp4','dark',True)
    d=test('track','MovingCell.mp4','light',True,[5],scale=.5)
    assert d['rows'][5]['v'][0] is None and d['rows'][-1]['t']==5.5
    assert max(abs(r['v'][7]-106-4*i) for i,r in enumerate(d['rows']) if i!=5)<1
    test('cell','Cell-X100.png','native',True)
    test('structure','Particles.png','dark',True)
    assert test('compare','CellField.png','dark',True)['rows'][0]['v'][0]==100
    test('compare',['Prediction.png','Reference.png'],'masks')
    test('track',['CellFrames/C00%d.png'%i for i in range(3)],'light',fps=1)
    test('track',['Track/T0%d.png'%i for i in range(3)],'masks',fps=1)
    test('movie','Gaps.png','gaps',True)
    g=test('movie','Gaps.mp4','gaps')
    assert sum(r['v'][2] is not None for r in g['rows'])==6
    g=test('movie','Gaps.mp4','gaps',True)
    assert len(g['cols'])==4 and 'timing' not in g
    x=np.zeros((100,100),bool);x[40:56,40:56]=True
    _,state,_=s.follow(x,None)
    assert 'lost' in s.follow(x&False,state)[2]
    two=x.copy();two[40:56,45:51]=False
    assert s.follow(two,None)[2]
    print('Studio PASS')
