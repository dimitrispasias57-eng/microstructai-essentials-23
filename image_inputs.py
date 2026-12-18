"""Still images and ordered sequences for Essentials 2.1."""
import base64, io, re
from PIL import Image
import numpy as np
from scipy.ndimage import label
import engine as e
b=e.b

def gap_frames(files):
    inputs=[]
    for i,f in enumerate(files):
        if len(f)>8388608:raise ValueError('Each image must be under 8 MiB.')
        e.load(f)
        with Image.open(io.BytesIO(f)) as im:
            ext={'JPEG':'jpg','PNG':'png','TIFF':'tif','BMP':'bmp'}[im.format]
        inputs.append((f'frame_{i:03}.{ext}',f))
    return b.decode_batch(inputs)

def originals(d,files,c,row):
    if not 1<=len(files)<=40 or len(files)==2:
        raise ValueError('Choose a single cell image or 3–40 frames in order.')
    pol=c.get('polarity','bright')
    if pol not in ('bright','dark','native'):raise ValueError('Choose a segmentation method.')
    masks=[]; previews=[]; hashes=[]; pixels=0
    for i,f in enumerate(files,1):
        a=e.load(f)
        pixels+=a.shape[0]*a.shape[1]
        if pixels>6000000:raise ValueError('Limit the series to six million pixels total.')
        if i==1:
            shape=a.shape
            d['meta'].update(height=shape[0],width=shape[1],method=pol)
        if a.shape!=shape:raise ValueError('Use the same acquisition dimensions and channels throughout.')
        result=e.analyse('cell' if pol=='native' else 'structure',[f],dict(polarity=pol))
        pics=result['pics']
        mask=b.binary(e.load(base64.b64decode(pics[1].split(',')[1])))
        if (mask.shape!=shape[:2] or label(mask,np.ones((3,3)))[1]!=1 or
            mask[[0,-1]].any() or mask[:,[0,-1]].any() or b.dynamics.measure(mask)['minor_axis_px']<=0):
            raise ValueError(f'Frame {i} needs one complete, isolated cell. Check light/dark selection, crop or supply reviewed masks.')
        masks.append(mask); previews.append(pics);hashes.append(result['meta']['mask_sha256'])
        for warning in result['warnings'][:3]:d['notes'].append(f'Frame {i} · {warning}')
    meta=d['meta']
    digest=lambda parts:b.native.sha_bytes('|'.join(parts).encode())
    meta.update(source_digest=digest(meta['sha256']),mask_sha256=digest([pol]+hashes),masks=hashes)
    review=c.get('review')
    if not review:
        d['pending']=True
        d['rows'].extend(row([],p,'Review','Inspect this outline.') for p in previews)
        return None,None
    if not (review.get('inspected') is True and review.get('grade')=='GOOD' and
            re.fullmatch('[A-Za-z0-9_]{1,16}',review.get('code','')) and
            review.get('source')==meta['source_digest'] and review.get('mask')==meta['mask_sha256']):
        raise ValueError('Review the current images and outlines in order.')
    meta['review']=dict(review,frames=len(files))
    return masks,previews

def single_cell(mask):
    m=b.dynamics.measure(mask)
    a,z=m['major_axis_px'],m['minor_axis_px']
    return dict(m,eligible=True,qc=[],image_derived_DI=(a-z)/(a+z))
