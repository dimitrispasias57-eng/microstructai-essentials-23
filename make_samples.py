"""Build the bundled mathematical fixtures. Run from the repository root."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import av,zipfile
S=Path('web/Samples')
def png(name,arr):
    dest=S/name
    dest.parent.mkdir(exist_ok=True)
    Image.fromarray(arr.astype('uint8')).save(dest)
y,x=np.mgrid[:192,:240]
with av.open(str(S/'Gaps.mp4'),'w') as stream:
    track=stream.add_stream('libx264',rate=1)
    track.width=240
    track.height=192
    track.pix_fmt='yuv420p'
    track.options={'crf':'10'}
    for i in range(12):
        rng=np.random.default_rng(i)
        a=38+rng.normal(0,6,x.shape)
        for j in range(20+i*3):
            cx,cy=rng.integers(30,210),rng.integers(25,160)
            a[((x-cx)**2+(y-cy)**2)<(5+rng.uniform(-2,1))**2]+=125
        a=np.clip(a,0,255).astype('uint8')
        for packet in track.encode(av.VideoFrame.from_ndarray(a,format='gray')):
            stream.mux(packet)
        if i<5:
            png(f'Positive/P{i:02}.png',a)
            png(f'Control/N{i:02}.png',np.full_like(a,42+i))
        if not i:png('Gaps.png',a)
    for packet in track.encode():stream.mux(packet)
y,x=np.mgrid[-48:48,-48:48]
for i,r in enumerate([20,20,20,21,24,27,30,32,32,32,30,26,23,21,20,20]):
    png(f'Track/T{i:02}.png',255*((x/r)**2+(y/(360/r))**2<=1))
png('Flat.png',np.full((112,160),128))
im=Image.new('L',(400,260),245)
d=ImageDraw.Draw(im)
for i in range(31):
    l=30 if i%5==0 else 13
    d.line((50+10*i,60,50+10*i,60+l),25,2)
for i in range(16):
    l=30 if i%5==0 else 13
    d.line((50,60+10*i,50+l,60+10*i),25,2)
d.text((105,137),'10 divisions = 50 um',fill=30,font_size=19)
im.save(S/'Grid.png')
(S/'Timing.csv').write_text('time_s,value,valid\n'+''.join(f'{i},{0.1+0.4*max(0,min((i-5)/25,1)):.4f},1\n' for i in range(61)))
(S/'Scale.csv').write_text('axis,distance_um,pixels\nX,50,100\nX,100,200\nY,50,100\nY,75,150\n')
doc=S/'Read me.txt'
doc.write_text(doc.read_text(encoding='utf-8').split('5   ESSENTIALS')[0].rstrip()+'''

5   ESSENTIALS 2.0
Gaps.mp4 is a second synthetic recording (12 frames at 1 fps). Bright patches are generated patterns for testing the aggregation indices. Gaps.png is a still.
Track contains 16 simulated masks of one ellipse at 1 fps. Select all T00 through T15 for dynamic shape. These images carry no known force or stiffness.
Positive and Control are two simulated calibration sequences at 1 fps. Use 2 candidates to reproduce the demonstration. Never apply demonstration settings to a real camera.
Grid.png is a drawn ruler. Scale.csv shows four ruler measurements at 0.5 micrometres per pixel. Real scale requires measurements of a stage micrometer on the actual setup.
Flat.png is a uniform image that should fail the contrast check. Try Fibres.png as a comparison.
Timing.csv is a constructed index with a documented initial baseline and onset at 5 seconds. Valid is 1 for included observations and 0 for rejected observations.
All files added for 2.0 are synthetic. They are for teaching and software testing only.
''',encoding='utf-8')
with zipfile.ZipFile('web/Samples.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(S.rglob('*')):
        if p.is_file():z.write(p,p.relative_to(S))
