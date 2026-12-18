"""Exploratory connected groups, distance watershed and field texture. Pixel units."""
import numpy as np
from scipy import ndimage as nd
from skimage.filters import threshold_otsu
from skimage.segmentation import watershed,find_boundaries
from PIL import Image
import io

conn=np.ones((3,3),bool)
group_cols=[
 ('Aggregate count','','Complete connected groups with at least two accepted cell candidates.'),
 ('Mean group size','cells','Mean number of candidates in a group of two or more.'),
 ('Mean group area','px²','Mean projected area of multi-cell groups. Overlapping cells share pixels.'),
 ('Largest group','cells','Most cell candidates in a multi-cell group.'),
 ('Cell candidates','','Includes single cells. Edge groups and unresolved groups are omitted.'),
 ('Grouped cells','%','Fraction of accepted cell candidates in groups of two or more.'),
 ('Single cells','','Complete regions with one accepted cell candidate.'),
 ('Excluded regions','','Edge or unresolved components omitted from counts.')]
texture_cols=[
 ('Texture contrast','gray levels','Standard deviation after fine smoothing and local illumination removal.'),
 ('Bright area','%','Pixels more than 6 gray levels above the local background.'),
 ('Dark area','%','Pixels more than 6 gray levels below the local background.'),
 ('Half-correlation length','px','First half-height crossing of the mean horizontal and vertical spatial autocorrelation, within 32 pixels.'),
 ('Mean brightness','gray levels','Average grayscale intensity of the camera crop.')]
def gray(img):
    if img.ndim==2:return img
    return np.asarray(Image.fromarray(img).convert('L'))

def crop(img,percent):
    h,w=img.shape[:2]
    y,x=round(h*(100-percent)/200),round(w*(100-percent)/200)
    return img[y:h-y,x:w-x]

def residual(g):
    v=nd.gaussian_filter(g.astype('float32'),1.0,mode='reflect')
    return v-nd.uniform_filter(v,25,mode='reflect')

def texture(g):
    x=residual(g);x-=x.mean()
    sd=float(x.std());width=None
    if sd>=2:
        x/=sd
        before=1.
        for lag in range(1,min(33,min(g.shape)//3)):
            corr=(float(np.mean(x[:,lag:]*x[:,:-lag]))+float(np.mean(x[lag:]*x[:-lag])))/2
            if corr<=.5:
                width=lag-1+(before-.5)/(before-corr)
                break
            before=corr
    return [sd,float(100*np.mean(x*sd>6) if sd>=2 else 100*np.mean(x>6)),
            float(100*np.mean(x*sd< -6) if sd>=2 else 100*np.mean(x< -6)),width,float(g.mean())]

def processed(img,profile):
    g=gray(img)
    if profile=='raw':return g
    if profile=='original':
        from modules.segmentation import compute_rbc_iraw01_matlab_like
        result=compute_rbc_iraw01_matlab_like(img,dict(cropFrac=1.,useMedian=True,medianK=3,ximg_bgSigma=40))
        return np.uint8(np.clip(result['analysis_gray']*255,0,255))
    if profile!='local':raise ValueError('Unknown image processing setting.')
    return np.uint8(np.clip(128+4*residual(g),0,255))

def foreground(g,diameter,dark=True):
    x=nd.gaussian_filter(g.astype('float32'),.85)
    if np.ptp(x)<2:return np.zeros(g.shape,bool)
    th=threshold_otsu(x)
    mask=x<=th if dark else x>th
    mask=nd.binary_fill_holes(mask)
    lab,_=nd.label(mask,conn)
    good=np.bincount(lab.ravel())>=.15*np.pi*(diameter/2)**2
    good[0]=False
    return good[lab]

def split(mask,diameter):
    """Preserve pre-split component membership. Omit incomplete groups."""
    if not 8<=diameter<=200:raise ValueError('Use a visible cell diameter of 8–200 pixels.')
    groups,n=nd.label(mask,conn);expected=np.pi*(diameter/2)**2
    blank=np.zeros_like(groups)
    def withheld(reason):
        return [None]*len(group_cols),[],blank,blank,reason
    if not n:return withheld('No complete cell detected.')
    if mask.mean()>.62 or n>3000:return withheld('Dense or noisy field. Check polarity or use field texture.')
    sizes=np.bincount(groups.ravel())
    edge=np.unique(np.r_[groups[0],groups[-1],groups[:,0],groups[:,-1]])
    dist=nd.distance_transform_edt(mask).astype('float32')
    smooth=nd.gaussian_filter(dist,max(.65,min(3.,diameter*.05)))
    peaks=(smooth==nd.maximum_filter(smooth,2*int(.51*diameter)+1))&(dist>=diameter*.24)
    markers,k=nd.label(peaks,conn)
    if k==0 or k>5000:return withheld('No reliable separation. Check cell diameter and focus.')
    cells=watershed(-smooth,markers,mask=mask,connectivity=conn)
    # Each seed belongs to exactly one connected group.
    ids=nd.maximum(groups,markers,np.arange(1,k+1)).astype(int)
    counts=np.bincount(ids,minlength=n+1)
    areas=np.bincount(cells.ravel(),minlength=k+1)[1:]
    bad=(areas<expected*.30)|(areas>expected*1.80)
    valid=counts>0;valid[ids[bad]]=False;valid[edge]=False;valid[0]=False
    good=np.flatnonzero(valid)
    lost=n-len(good)
    if not len(good) or sizes[good].sum()<.72*mask.sum():
        return withheld('More than 28% of the mask is unresolved or touches the edge. Check diameter or use field texture.')
    accepted=valid[groups]
    groups[~accepted]=0;cells[~accepted]=0
    clusters=good[counts[good]>=2]
    num=len(clusters);total=int(counts[good].sum());grouped=int(counts[clusters].sum())
    values=[num,grouped/num if num else None,float(sizes[clusters].mean()) if num else None,
            int(counts[clusters].max()) if num else None,total,100*grouped/total,len(good)-num,lost]
    records=[(int(i),int(counts[i]),int(sizes[i])) for i in good]
    return values,records,cells,groups,''

def overlay(img,mask,cells):
    rgb=np.repeat(img[...,None],3,axis=2) if img.ndim==2 else img.copy()
    rgb[find_boundaries(cells,mode='inner')]=[44,225,249]
    rgb[mask&~nd.binary_erosion(mask)]=[255,164,50]
    return rgb

def label_png(x):
    buf=io.BytesIO()
    Image.fromarray(x.astype('uint16')).save(buf,format='PNG')
    return buf.getvalue()
