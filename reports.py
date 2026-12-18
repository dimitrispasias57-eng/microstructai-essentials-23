"""In-memory summaries. Preserve missing data and do not connect excluded frames."""
import base64,io,csv,json,textwrap
import numpy as np
import xlsxwriter
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor

def fmt(x):
    return '—' if x is None else f'{x:.5g}'
def text(x):
    return str(x).replace('ξ','xi').replace('²','²').encode('cp1252','replace').decode('cp1252')
def b64(data):return base64.b64encode(data).decode('ascii')

def summarize(d):
    rows=d['rows']
    ar=np.array([r['v'] for r in rows],dtype=float)
    d['summary']=[]
    for col in ar.T:
        a=col[np.isfinite(col)]
        d['summary'].append([len(a),float(a.min()),float(np.median(a)),float(a.max())] if len(a) else [0,None,None,None])
    if len(rows)<3 or d['mode'] not in ('track','movie'):return
    # Compare original units only. Exclude ineligible frames for all matrix entries.
    count=d['meta'].get('metric_count',4 if d['meta'].get('view') else 8 if d['mode']=='movie' else 7)
    x=ar[:,:count].copy()
    for i,r in enumerate(rows):
        if r['status']=='Withheld':x[i,:]=np.nan
    mat=[]
    for a in x.T:
        line=[]
        for b in x.T:
            keep=np.isfinite(a)&np.isfinite(b)
            n=int(keep.sum())
            ok=n>=3 and np.ptp(a[keep])>0 and np.ptp(b[keep])>0
            line.append([float(np.corrcoef(a[keep],b[keep])[0,1]) if ok else None,n])
        mat.append(line)
    d['matrix']=mat

def workbook(d,table,labels):
    out=io.BytesIO()
    w=xlsxwriter.Workbook(out,{'in_memory':True,'strings_to_formulas':False,'strings_to_urls':False})
    header=w.add_format(dict(bold=True,bg_color='#114B48',font_color='white'))
    def sheet(title,rows):
        sh=w.add_worksheet(title)
        sh.freeze_panes(1,1)
        sh.set_column(0,len(rows[0])-1,23)
        sh.set_row(0,25)
        for i,r in enumerate(rows):sh.write_row(i,0,r,None if i else header)
        return sh
    sh=sheet('Results',table)
    sh.autofilter(0,0,len(table)-1,len(table[0])-1)
    sh.set_column(len(table[0])-1,len(table[0])-1,74)
    sm=sheet('Summary',[['Metric','Count','Minimum','Median','Maximum','Meaning']]+[[label,*stats,c[2]] for label,stats,c in zip(labels,d['summary'],d['cols'])])
    sm.set_column(5,5,85)
    if d['rows'][0]['t'] is not None:
        chart=w.add_chart({'type':'scatter','subtype':'straight_with_markers'})
        j=2 if d['mode']=='movie' and not d['meta'].get('view') and d['summary'][2][0] else 0
        chart.add_series({'name':labels[j],'categories':['Results',1,2,len(table)-1,2],'values':['Results',1,4+j,len(table)-1,4+j],'line':{'color':'#147169'}})
        chart.set_x_axis({'name':'Time (s)'})
        sm.insert_chart('A14',chart)
    if 'matrix' in d:
        n=len(d['matrix'])
        for idx,name in enumerate(['Pearson r','Pair counts']):
            s=sheet(name,[['Metric']+labels[:n]]+[[labels[i]]+[v[idx] for v in row] for i,row in enumerate(d['matrix'])])
            if not idx:s.conditional_format(1,1,n,n,dict(type='3_color_scale',min_type='num',min_value=-1,min_color='#F5B272',mid_type='num',mid_value=0,mid_color='#FFFFFF',max_type='num',max_value=1,max_color='#77D3BD'))
    s=sheet('Method',[['Field','Details'],['Tool',d['title']],['Use','Practice only' if d['demo'] else 'Research only']]+[['Note',x] for x in d['notes']]+[[k,json.dumps(v,ensure_ascii=False)] for k,v in d['meta'].items()])
    s.set_column(1,1,115)
    if d.get('objects'):sheet('Individual regions',d['objects'])
    if d.get('history'):
        keys=list(d['history'][0])
        history=sheet('Mask review',[keys]+[[h[k] for k in keys] for h in d['history']])
        history.set_column(3,5,72)
    w.close()
    return out.getvalue()

def pdf(d,labels):
    out=io.BytesIO()
    p=Canvas(out,pagesize=(595,842),pageCompression=1)
    p.setTitle('MicroStructAI Essentials 2.3 | '+d['title'])
    teal='#105E58';ink='#173D40'
    def txt(x,y,s,size=10,b=False,color=ink):
        p.setFillColor(HexColor(color));p.setFont('Helvetica-Bold' if b else 'Helvetica',size);p.drawString(x,y,text(s))
    def page(name):
        p.setFillColor(HexColor('#103E3E'));p.rect(0,756,595,86,fill=1,stroke=0)
        txt(38,812,'MICROSTRUCTAI    /    ESSENTIALS 2.3',10,True,'#D6EDAC')
        txt(38,778,name,21,True,'#FFFFFF')
        txt(38,25,('PRACTICE ONLY' if d['demo'] else 'RESEARCH ONLY')+'     /     Exploratory image analysis     /     No diagnostic interpretation',9)
        txt(531,25,str(p.getPageNumber()),9)
    page(d['title'])
    rows=d['rows']
    txt(38,728,f"{len(rows)} observations     /     "+'     '.join(f"{sum(r['status']==s for r in rows)} {s.lower()}" for s in ('Pass','Review','Withheld')),11,True)
    y=697
    for i,h in enumerate(['Metric','Available','Min','Median','Max']):txt([38,247,316,392,478][i],y,h,10,True,teal)
    for i,(l,stats) in enumerate(zip(labels,d['summary'])):
        y-=20
        if not i%2:p.setFillColor(HexColor('#EDF5F0'));p.rect(33,y-5,528,19,fill=1,stroke=0)
        for x,v in zip([38,247,316,392,478],[l,str(stats[0]),*map(fmt,stats[1:])]):txt(x,y,v)
    y-=32
    pics=(d.get('controls') or rows)[0]['pics']
    if pics:
        for i,img in enumerate(pics[:3]):
            p.drawImage(ImageReader(io.BytesIO(base64.b64decode(img.split(',')[1]))),38+i*176,y-104,164,103,preserveAspectRatio=True)
        y-=120
        txt(38,y,'First observation   /   '+('Proposal, reference, overlap' if d['mode']=='compare' else 'Input, selected mask, cyan cell splits' if d['meta'].get('view')=='aggregate' else 'Input, white mask, orange outline' if len(pics)==3 else 'Input preview'),9)
        y-=20
    lines=[rows[0]['note'],*d['notes']]
    if d['meta'].get('review'):lines.insert(0,'Reviewed by '+d['meta']['review']['code']+' at '+d['meta']['review']['utc'])
    for line in lines:
        for s in textwrap.wrap(str(line),97):
            if y<65:p.showPage();page('Interpretation');y=715
            txt(38,y,s,10);y-=14
        y-=6
    if rows[0]['t'] is not None:
        for j,l in enumerate(labels):
            if j%4==0:p.showPage();page('Time curves');y=713
            txt(38,y,l,11,True,teal)
            lo,hi=d['summary'][j][1::2]
            if lo is None:txt(38,y-52,'No eligible values.');y-=164;continue
            tmax=rows[-1]['t'] or 1
            prev=None;p.setStrokeColor(HexColor(teal))
            txt(38,y-23,fmt(hi),8);txt(38,y-117,fmt(lo),8)
            txt(94,y-133,'0 s',8);txt(503,y-133,fmt(tmax)+' s',8)
            p.setFillColor(HexColor('#EDF5F0'));p.rect(94,y-115,448,92,fill=1,stroke=0)
            for r in rows:
                v=r['v'][j]
                if v is None:prev=None;continue
                xy=(94+448*r['t']/tmax,y-115+92*((v-lo)/(hi-lo) if hi!=lo else .5))
                if prev:p.line(*prev,*xy)
                p.circle(*xy,1.3,fill=1)
                prev=xy
            y-=164
    if 'matrix' in d:
        p.showPage();page('Correlation matrix')
        for i,line in enumerate(d['matrix']):
            y=677-35*i;txt(38,y,f'{i+1}   {labels[i]}',9)
            for j,(r,n) in enumerate(line):
                x=205+44*j
                if i==0:txt(x+10,712,str(j+1),9,True)
                p.setFillColor(HexColor('#EEF2F1' if r is None or abs(r)<.15 else '#B6E9DA' if r>0 else '#FFD9B2'));p.rect(x-4,y-15,42,33,fill=1,stroke=0)
                txt(x,y+3,'—' if r is None else f'{r:.2f}',9);txt(x,y-9,f'n={n}',7)
        txt(38,367,'Pearson correlation uses paired available values on eligible frames. Minimum 3 variable observations.',9)
        txt(38,349,'Time dependence and shared formulas can inflate associations. Treat these as descriptive only.',9)
    p.showPage();page('Reading the results');y=719
    for label,c in zip(labels,d['cols']):
        txt(38,y,label,10,True,teal);y-=15
        for line in textwrap.wrap(c[2],98):txt(38,y,line,9);y-=12
        y-=11
    txt(38,116,'First input SHA-256',9,True);txt(38,99,d['meta']['sha256'][0],9)
    txt(38,74,'See the Excel workbook for input details, all observations and quality flags.',9)
    if d['demo'] and d['mode']=='cell':txt(38,52,'Crop from Shrestha et al., erythroSight (2024). DOI 10.20383/103.0916. CC BY 4.0.',9)
    p.save()
    return out.getvalue()

def finish(d):
    summarize(d)
    if 'matrix' in d:d['notes'].append('Correlations describe paired values across eligible frames. Shared formulas and time trends can inflate associations.')
    labels=[l+(' ('+u+')' if u else '') for l,u,_ in d['cols']]
    table=[['Use','Observation','Seconds','QC',*labels,'First input SHA256','Reviewer','Notes']]
    for i,r in enumerate(d['rows']):
        table.append(['Practice' if d['demo'] else 'Research',r['label'] or i+1,r['t'],r['status'],*r['v'],d['meta']['sha256'][0],d['meta'].get('review',{}).get('code',''),r['note']])
    buf=io.StringIO()
    csv.writer(buf).writerows([[("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for v in line] for line in table])
    d['downloads']=dict(csv=b64(buf.getvalue().encode('utf-8-sig')),xlsx=b64(workbook(d,table,labels)),pdf=b64(pdf(d,labels)))
    return d
