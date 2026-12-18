"""Synthetic fixtures with prescribed group membership. No study inputs."""
from pathlib import Path
import numpy as np,av,zipfile,csv
from PIL import Image,ImageFilter
S=Path(__file__).parent/'web/Samples'
def demos():
    rng=np.random.default_rng(974)
    y,x=np.indices((222,196))
    (S/'Groups').mkdir(exist_ok=True)
    truth=[]
    with av.open(str(S/'Groups.mp4'),'w') as stream:
        track=stream.add_stream('libx264',rate=2)
        track.width=196;track.height=222;track.pix_fmt='yuv420p';track.options={'crf':'10'}
        for i in range(12):
            t=min(i,11-i)
            field=np.full(x.shape,206.)
            left=[40,34,25,24,24,24][t];right=[50,46,40,34,25,24][t]
            for row in [46,111,176]:
                for col in (98-left,98,98+right):
                    r=(x-col)**2+(y-row)**2
                    field[r<=14**2]=56
                    field[r<=7**2]=108
            img=np.array(Image.fromarray(field.astype('uint8')).filter(ImageFilter.GaussianBlur(.9))).astype(float)
            img=np.uint8(np.clip(img+rng.normal(0,2,img.shape),0,255))
            Image.fromarray(img).save(S/'Groups'/f'F{i:02}.png')
            truth.append([i+1,i/2,9,0 if t<2 else 3,'' if t<2 else 2 if t<4 else 3])
            for packet in track.encode(av.VideoFrame.from_ndarray(img,format='gray')):stream.mux(packet)
        for packet in track.encode():stream.mux(packet)
    with (S/'Groups/Expected.csv').open('w',newline='') as f:
        csv.writer(f).writerows([['frame','seconds','cells','groups','cells_per_group'],*truth])
    doc=S/'Read me.txt'
    if 'TOUCHING CELLS' not in doc.read_text(encoding='utf8'):
        with doc.open('a',encoding='utf8') as f:
            f.write("""
TOUCHING CELLS
Under RBC aggregation, select Aggregates. Try Groups.mp4 or the 12 numbered PNGs from Groups at 2 fps. Use dark cells, raw grayscale, 100% field, diameter 28 px. Nine synthetic discs form pairs, then triplets, then separate. Expected.csv contains the designed counts. Cell contact in an image cannot establish biological adhesion.
Choose Field texture to inspect unresolved recordings without assigning cell identities. For example, try Gaps.mp4. For the gap and aggregate tools the Image processing menu explains the input choices.
""")
    with zipfile.ZipFile(S.parent/'Samples.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(S.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(S))
if __name__=='__main__':demos()
