'use strict';
const $=s=>document.querySelector(s),root=$('#root'),esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const arrow='<span class="arrow" aria-hidden="true">→</span>';
const cellNames=['Cell-X100','Cell-X010','Cell-X133','Cell-X034','Cell-X005','Cell-X060','Cell-X113','Cell-X168'];
const names={'Cell-X100':'Round cell','Cell-X010':'Elongated cell','Cell-X133':'Curved cell','Cell-X034':'Crowded field','Cell-X005':'Tilted cell','Cell-X060':'Bent outline','Cell-X113':'Broad cell','Cell-X168':'Central disc',Clustering:'Discs coming together',Gaps:'Bright gaps over time',Masks:'Offset ovals',Particles:'Seven dark particles',Fibres:'Intersecting fibres',Track:'Stretch and release',Timing:'Known half-time',Scale:'Stage ruler',Camera:'Positive and control frames',Flat:'No contrast',Focus:'Textured field'};
const tasks={
 cell:['Single cell','RBC morphology','Measure size and shape from an outline you review.','DPC or regular image',cellNames,'Choose one centred red blood cell at the original scale. Use an 8-bit grayscale differential phase contrast (DPC) crop up to 1 MiB.'],
 movie:['RBC aggregation','RBCA · Aggregation','Separate touching cells, measure groups or follow gaps and texture.','Images or video',['Gaps','Clustering'],'Choose a constant-rate clip with bright gaps, 2–200 frames, up to 32 MiB and 16 million decoded channel pixels. The analysis uses the central 70% of each dimension.'],
 track:['Dynamic deformation','Same-cell tracking','Inspect one cell or follow its elongation over time.','Images, video or masks',['Track'],'Use reviewed binary masks of one cell sampled at a constant rate. Number filenames in time order. White marks the cell. No automated tracking is assumed. The limit is 6 million pixels in total.'],
 structure:['Image structure','Particles & fibres','Find connected regions and measure their coverage.','One image',['Particles','Fibres'],'Choose whether your target looks light or dark. Brightness thresholding removes regions below 40 pixels. Touching fibres may form one region.'],
 compare:['Compare masks','Outline agreement','See which pixels were missed or added.','Original or two masks',['Masks'],'Upload aligned masks on the same pixel grid. Use 0 and 1 or 0 and 255. White marks the target.'],
 time:['Response time','Kinetics','Measure when an index reaches 10%, 50% and 90% of its change.','Time series CSV',['Timing'],'Start at 0 seconds. Use 5–200 ordered rows with time_s, value and valid (1 or 0). A documented event, baseline and stable plateau are needed to report timing.'],
 qc:['Image quality','Quality control','Check exposure, contrast and fine detail before analysis.','One image',['Focus','Flat'],'Use a representative image or video still. Check the original for blur and artefacts as well as reading the quality flags.'],
 scale:['Camera scale','Calibration · Distance','Convert pixels to micrometres with a stage ruler.','Ruler readings CSV',['Scale'],'Use a stage micrometer on the actual setup. Enter axis, distance_um and pixels in the template. Include at least two measurements each for X and Y. Use one scale only if the axes agree.'],
 camera:['Camera settings','Calibration · Segmentation','Compare segmentation settings on matched controls.','Control images',['Camera'],'Supply a complete positive sequence and preferably independent negative controls at the same settings. Use numbered PNG frames. Up to 40 frames, 120 frame evaluations and 12 million channel pixels across all trials.']
};
const thumbs={Track:'Track/T07',Scale:'Grid',Camera:'Positive/P04',Flat:'Flat',Focus:'Fibres',Clustering:'Gaps',Masks:'Prediction',Timing:'Gaps'};
const img=k=>'Samples/'+(thumbs[k]||k)+'.png';
const credit='<p class="small">Cell crops at native scale from <a href="https://doi.org/10.20383/103.0916" target="_blank" rel="noopener">Shrestha et al., erythroSight (2024)</a> · <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>. Other examples are synthetic.</p>';
const zip='<a class="secondary" download="MicroStructAI-Essentials-23-Samples.zip" href="Samples.zip">Download all samples ↓</a>';
const back='<button class="back" data-nav="home">← All tools</button>';
let seq=0,st={},timer=null,advanced=false;
function stop(){clearInterval(timer);timer=null;if($('#play'))$('#play').textContent='Play frames'}
function reset(){stop();seq++;st={}}
function page(body,nav='home'){
 root.innerHTML=body;
 document.querySelectorAll('nav button').forEach(el=>{el.classList.toggle('current',el.dataset.nav===nav);if(el.dataset.nav===nav)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current')});
 $('#viewport').scrollTo(0,0)
}
$('#local').textContent='Research only';
const switches=()=>`<div class="switch noprint" aria-label="Detail level">${['Basic','Advanced'].map((l,i)=>`<button data-view="${i}" aria-pressed="${!!i===advanced}">${l}</button>`).join('')}</div>`;
const trace='<svg class="trace" viewBox="0 0 300 92" aria-hidden="true"><path stroke="#46746d" d="M0 22H300M0 46H300M0 70H300"/><path fill="none" stroke="#cef9b0" stroke-width="4" d="M0 78H46C95 78 110 17 194 17H300"/><path stroke="#9bd1c0" stroke-dasharray="4 4" d="M0 48H116V90"/><circle cx="116" cy="48" r="6" fill="#fff"/></svg>';
function home(){
 page(`<section class="hero"><div><div class="eyebrow">New in 2.3 · RBC aggregation</div><h1>See how cells group together</h1>
 <p>Separate touching cells and plot the number and size of contact groups over time.</p>
 <button class="light" data-task="movie">Explore aggregation ${arrow}</button></div>
 <div class="strip">${[0,2,5,8,11].map(i=>`<figure><img alt="" src="Samples/Groups/F${String(i).padStart(2,'0')}.png"><figcaption>${i/2} s</figcaption></figure>`).join('')}<small>Synthetic cells · 2 fps</small></div></section>
 <div class="between"><h2>What would you like to study?</h2>${switches()}</div><p>${advanced?'All measurements, distributions, quality details and correlations appear where applicable.':'Start with the main results. Switch to Advanced at any time for more detail.'}</p>
 <div class="grid">${Object.entries(tasks).map(([m,[title,tag,desc,input,ks]])=>`<button class="card" data-task="${m}">${m==='time'?'<span class="chartThumb">'+trace+'</span>':`<img class="thumb ${m}" alt="" src="${img(ks[0])}">`}<span class="content"><span class="tag">${tag}</span><h3>${title}</h3><p>${desc}</p><span class="small between">${input}${arrow}</span></span></button>`).join('')}</div>
 <div class="notice between">Use de-identified research files only. Uploads are processed on Streamlit.${zip}</div><div id="status" role="status"></div>`)
}
function exampleRow(k){return `<button class="sample" data-example="${k}"><img alt="" src="${img(k)}"><span>${names[k]}<span class="small">${k.startsWith('Cell-')?'Public DPC crop · '+k.slice(5):'Synthetic example'}</span></span>${arrow}</button>`}
function library(){page(`<div class="between"><h1>Sample library</h1>${zip}</div><p>Choose a worked example or download the files to run them yourself. Practice results are precomputed with the same engine.</p>
<div id="status" role="status"></div><div class="cards">${Object.entries(tasks).map(([m,t])=>`<section class="box"><h3>${t[0]}</h3>${t[4].map(exampleRow).join('')}${m==='movie'?'<video src="Samples/Clustering.mp4" controls playsinline preload="metadata"></video>':''}<button class="link" data-task="${m}">Use your own files →</button></section>`).join('')}</div>${credit}`,'library')}
function guide(){page(`<h1>Guide</h1><div class="cols"><div><div class="box"><h2>Read a result</h2>${[
['What is a mask?','The selected area is the mask. White is included and black is ignored. The orange line shows the edge on the original. In RBCA, white shows gaps or cell regions according to the method selected.'],
['How do I correct a mask?','Paint on the large image with the brush or eraser. Adjust outline sensitivity and press Apply to grow or shrink a boundary. Undo reverses one step. Reset returns to the automatic mask. Approve each frame and enter your initials.'],
['How does tracking work?','Begin with the target near the centre. Automatic tracking uses predicted position and area. Check every frame, especially when objects cross. Edits affect only that frame. Exclude an uncertain frame to leave a break in the curve. Native DPC works on centred crops.'],
['How are groups measured?','Enter a typical diameter in pixels for an isolated cell. We find centres inside connected regions and separate them using watershed. The original region defines a group of two or more candidates. Edge regions and poor splits are omitted. IDs reset each frame. These counts do not prove adhesion.'],
['What if I cannot see separate cells?','Use Field texture for dense EMBIO images. This follows changes in brightness patterns without assigning a number of cells. Choose the recorded frame rate for numbered images.'],
['Which RBCA method should I choose?','Use bright gaps for gap indices. Cell detection measures connected foreground regions. Touching cells may merge. Editing gaps recalculates geometry and withholds automatic scores for the sequence.'],
['What do the colours mean?','Green means the displayed checks passed. Amber means review. Red means a value was withheld or an input failed a check. A dash means unavailable, never zero. Check the notes for each frame.'],
['What is a correlation?','Spatial correlation length measures a distance within an image. The Pearson matrix describes how two measurements vary together across eligible frames. Shared formulas and time trends can inflate a correlation.'],
['Can I measure deformability?','The same-cell tool measures elongation over time. Mechanical interpretation requires a known load, reliable tracking and a suitable experiment. A single cell picture cannot establish stiffness.'],
['How do I use my camera?','Measure a stage micrometer for pixel size. Separately test the segmentation on positive and negative controls. Check the winning outlines before importing a settings file in RBC aggregation.'],
['What does a report contain?','The PDF summarizes measurements and curves. Excel includes all observations, quality flags and settings. CSV is a flat data table. Select Advanced to inspect the matrix and distributions.'],
['What happens to my files?','Uploads go to the server for this analysis. Use authorised, de-identified research files only. Save downloads before leaving. Start over clears the result on screen.']
].map(([q,a])=>`<details><summary>${q}</summary><p>${a}</p></details>`).join('')}${zip}</div>${credit}</div>
<div class="box"><h2>Choose a tool</h2>${Object.entries(tasks).map(([m,t])=>`<div class="info"><button data-task="${m}" class="link">${t[0]} →</button><p>${t[5]}</p></div>`).join('')}</div></div>`,'guide')}
function field(i,label,ext='.png,.jpg,.jpeg,.bmp,.tif,.tiff',multi=false,optional=false){return `<label class="drop">${label}<input type="file" id="f${i}" accept="${ext}" ${multi?'multiple':''} ${optional?'':'required'}></label>`}
function tick(id,label,req=true){return `<label class="tick"><input id="${id}" type="checkbox" ${req?'required':''}>${label}</label>`}
function num(id,label,min,max,val='',step='any',req=true){return `<label class="field">${label}<input type="number" id="${id}" min="${min}" max="${max}" step="${step}" value="${val}" ${req?'required':''}></label>`}
function choose(m,images=false){
 if(['track','cell','compare','movie','structure'].includes(m))return studioForm(m);
 const imageMode=['movie','track'].includes(m);
 const tips=m==='movie'?'Select one field for gap coverage, count and diameter. Select 2–200 numbered frames for a constant-rate recording. White marks gaps between cells in the centre crop. Stay within 16 million channel pixels. Camera presets apply to video only.':'Select one isolated cell or 3–40 numbered images of that same cell. Use a constant frame rate and identical scale. You will inspect each outline. Limit the series to 6 million pixels. A single image measures shape only.';
 const pick=imageMode?`<label class="field">Input type<select id="inputType"><option value="files">${m==='movie'?'Video clip':'Reviewed masks'}</option><option value="images" ${images?'selected':''}>Original image or sequence</option></select></label>`:'';

 const [title,tag,desc,input,ks,lead]=tasks[m],loss='.png,.bmp,.tif,.tiff',many=images||['track','camera'].includes(m);
 st={m};
 const fps=num('fps','Recorded frames per second',.01,1000);
 const formats={movie:field(0,'Video clip','.mp4,.mov,.avi'),compare:field(0,'Proposed mask',loss)+field(1,'Reference mask',loss),
 track:field(0,'Reviewed masks',loss,true)+fps,camera:field(0,'Positive sequence','.png',true)+field(1,'Negative control (optional)','.png',true,true)+fps+num('trials','Settings to compare',2,12,2,1),
 time:field(0,'Time series','.csv'),scale:field(0,'Ruler readings','.csv')};
 const event=tick('event','I can document the initial baseline and onset time.',m==='time')+num('onset','Event time in seconds from the first frame',0,1e6,'','any',m==='time');
 if(images)formats[m]=field(0,'Original images','.png,.jpg,.jpeg,.bmp,.tif,.tiff',true)+(m==='track'?'<label class="field">Cell appearance<select id="pol"><option value="bright">Light cell on dark</option><option value="dark">Dark cell on light</option><option value="native">Native DPC · 96 × 96 grayscale</option></select></label>':'')+'<div id="rate" hidden>'+fps+'</div>';
 const confirmation={cell:'This is an original-scale, centred DPC crop of one cell.',track:'I reviewed the masks and confirm the same cell, consistent scale, order and frame rate.',camera:'I checked the frame order, frame rate and matching acquisition settings.',compare:'Both masks are aligned and show the same target.',movie:'I checked the recording order and frame rate.',scale:'These readings are from the same setup and acquisition resolution.'};
 page(`${back}<div class="between"><h1>${title}</h1>${switches()}</div><div class="cols"><section class="box"><h2>Use your own files</h2>${pick}<p>${images?tips:lead}</p>
 <div class="hint">Files are processed on Streamlit. Exclude patient information.</div>
 <form id="form">${formats[m]||field(0,'Original image')}
 ${many?'<p class="small" id="order">Files are sorted by filename in numerical order. Use zero-padded frame numbers.</p>':''}
 ${images||['structure','qc','compare','camera','track'].includes(m)?'<p class="small">Single-plane 8-bit images up to 1 million pixels and 8 MiB each. Total up to 32 MiB.</p>':''}
 ${m==='structure'?'<label class="field">What stands out?<select id="pol"><option value="bright">Light shapes on dark</option><option value="dark">Dark shapes on light</option></select></label>':''}
 ${['track','movie','cell','structure'].includes(m)?`<details ${advanced?'open':''}><summary>Optional calibration${m==='movie'?' and timing':''}</summary>${num('scale','Verified isotropic scale (µm/px)',.000001,10000,'','any',false)}<p class="small">Leave blank for pixels.</p>${m==='movie'?(images?'<div id="onsetGroup" hidden>'+event+'</div>':event+field(1,'Essentials 2 preset (optional)','.json',false,true)+tick('presetOK','The preset matches this setup. I reviewed its warnings and outlines.',false)):''}</details>`:''}
 ${m==='time'?event:''}
 ${confirmation[m]?tick('confirm',images?(m==='movie'?'I checked the field and, for sequences, the order and rate.':'I checked the cell and, for sequences, confirm the same cell, scale, order and rate.'):confirmation[m]):''}
 <button id="submit" class="primary">Run analysis ${arrow}</button></form><div id="status" role="status"></div></section>
 <section class="box"><h2>Try a sample</h2><p>${desc}</p>${imageMode?`<p class="hint">Choose Original image or sequence. In the sample ZIP, open <b>${m==='movie'?'GapsFrames':'CellFrames'}</b>. Try one PNG, then all at 1 fps.${m==='track'?' Choose Light cell on dark.':''}</p>`:''}${ks.map(exampleRow).join('')}${['scale','time'].includes(m)?`<p><a download href="Samples/${m==='scale'?'Scale':'Timing'}.csv">Download CSV template ↓</a></p>`:''}
 ${m==='scale'?'<img class="gridImage" alt="Drawn stage ruler for the example" src="Samples/Grid.png">':''}${m==='movie'?'<video src="Samples/Gaps.mp4" controls playsinline preload="metadata"></video>':''}
 <div class="actions">${zip}</div></section></div>`)
 if(imageMode)$('#inputType').onchange=ev=>choose(m,ev.target.value==='images');
 if(images){
  const sync=()=>{const n=list(0).length;$('#rate').hidden=$('#fps').disabled=n<2;
   if(m==='movie'){$('#onsetGroup').hidden=n<5;if(n<5){$('#event').checked=false;$('#onset').value=''}}};
  $('#f0').onchange=sync;sync()
 }
 if(many)$('#form').onchange=()=>{$('#order').textContent=[...list(0),...list(1)].map(f=>f.name).join(' · ')||'Number the files in time order.'}
 $('#form').onsubmit=async ev=>{
 ev.preventDefault();const files=list(0).concat(list(1));
 if(files.some(f=>!f.size)||files.reduce((s,f)=>s+f.size,0)>33559432)return error('Choose nonempty files within the 32 MiB combined limit.');
 if(many&&[0,1].some(i=>new Set(list(i).map(f=>f.name.toLowerCase())).size!==list(i).length))return error('Use unique numbered filenames.');
 const cfg={input:images?'images':'files',fps:$('#fps')?.value,positive:list(0).length,trials:$('#trials')?.value,identity:$('#confirm')?.checked,scale:$('#scale')?.value,polarity:$('#pol')?.value,event:$('#event')?.checked,onset:$('#onset')?.value,presetOK:$('#presetOK')?.checked};
 if(cfg.event&&!cfg.onset)return error('Enter the documented event time in seconds.');
 if(!images&&m==='movie'&&files.length===2){
  if(files[1].size>5000||!cfg.presetOK)return error('Check the optional camera preset and confirm matching settings.');
  try{cfg.presetRate=JSON.parse(await files[1].text()).fps}catch{return error('Choose an Essentials 2 settings file.')}}
 st={m,files,cfg};await run()
 }
}
function list(i){return Array.from($('#f'+i)?.files||[]).sort((a,b)=>a.name.localeCompare(b.name,'en',{numeric:true}))}
function error(msg){if($('#status')){$('#status').innerHTML='<div class="error">'+esc(msg)+'</div>';$('#status').scrollIntoView({block:'center'})}}
function encode(f){return new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result.split(',')[1]);reader.onerror=()=>no(Error('Could not read the file.'));reader.readAsDataURL(f)})}
async function run(review){
 const token=review&&st.cfg.studio?seq:++seq,{m,files,cfg}=st,button=$('#submit');
 button.disabled=true;$('#status').innerHTML='<div class="hint">Processing on Streamlit… The first analysis and multi-frame runs can take a few minutes.</div>';
 try{
 const parts=await Promise.all(files.map(encode));if(token!==seq)return;
 const d=await analyzeOnline({mode:m,files:parts,config:cfg.studio?cfg:{...cfg,review},decision:cfg.studio?review:undefined});if(token!==seq)return;
 if(d.error)throw Error(d.error);if(d.editor)await editMasks(d);else show(d)
 }catch(e){if(token===seq){button.disabled=false;error(e.message)}}
}
async function example(key){
 const token=++seq;
 try{
 const resp=await fetch('examples/'+key+'.json');if(!resp.ok)throw Error();
 const d=await resp.json();if(token===seq){st={m:d.mode,key};show(d)}
 }catch{if(token===seq)error('The example could not load. Reload the page or use the sample ZIP.')}
}
const fmt=v=>v==null?'—':Number(v.toPrecision(5)).toLocaleString('en-US',{maximumFractionDigits:6});
const unit=c=>c[0]+(c[1]?' ('+c[1]+')':'');
function show(d){
 st.d=d;st.i=0;st.j=0;st.q=0;
 if(d.mode==='movie'&&!d.meta.view&&d.rows.length>1&&d.summary[2][0])st.j=2;
 result()
}
function badge(r){return `<span class="flag ${r.status}">${r.status}</span>`}
function panes(i=st.i){
 const {d,q}=st, r=d.controls?d.controls[q]:d.rows[i];
 if(!r.pics.length)return '';
 const labels=d.meta.view==='texture'?['Camera crop']:d.meta.view==='aggregate'?['Original','Foreground mask','Cell splits']:d.mode==='compare'?['Proposed mask','Reference mask','Overlap map']:d.mode==='track'&&r.pics.length===1?[r.status==='Withheld'?'Excluded frame':'Supplied mask']:d.mode==='qc'?['Original']:['Original','Selected area (Mask)','Outline'];
 return `<div class="panes ${r.pics.length===1?'solo':''} ${['cell','track'].includes(d.mode)?'cell':''}">${r.pics.map((src,j)=>`<div class="pane"><strong>${labels[j]}</strong><button class="zoom" data-zoom="${j}" aria-label="Enlarge ${labels[j]}"><img src="${src}" alt="${labels[j]}"></button></div>`).join('')}</div>
 <div class="between small noprint">Select an image to enlarge it. ${r.pics.length===3?`<a download="${d.mode}-${d.controls?q+1:i+1}.png" href="${r.pics[d.mode==='compare'?2:1]}">Save ${d.mode==='compare'?'overlap map':'mask'} ↓</a>`:''}</div>`
}
function metrics(){
 const {d,i}=st,r=d.rows[i];
 return `<div class="between"><h2>${d.rows.length>1?r.label||'Frame '+(i+1):'Measurements'}</h2>${badge(r)}</div>
 <p>${esc(r.note)}</p><div class="metrics">${d.cols.slice(0,advanced?undefined:3).map(([name,u,h],j)=>`<div class="box"><strong>${name}</strong><div class="big">${fmt(r.v[j])} <small>${r.v[j]==null?'':u}</small></div><p>${h}</p></div>`).join('')}</div>`
}
function curve(){
 const {d,j,i}=st,arr=d.rows, stats=d.summary[j];
 if(!stats[0])return '<p class="warning">No eligible values for this metric. Review the quality flags or select another measurement.</p>';
 const [n,lo,,hi]=stats, last=arr.at(-1).t,x=t=>65+663*t/last,y=v=>hi===lo?85:148-128*(v-lo)/(hi-lo);
 let prev=null,marks='';
 arr.forEach((r,k)=>{
  const v=r.v[j],h=x(r.t);
  if(v==null){prev=null;marks+=`<path d="M${h} 151v6" stroke="#bc5244" stroke-width="3"/>`;return}
  const a=y(v);
  if(prev)marks+=`<path d="M${prev} L${h} ${a}" fill="none" stroke="#177f73" stroke-width="2.6"/>`;
  marks+=`<circle cx="${h}" cy="${a}" r="${i===k?5:3}" fill="${k===i?'#dd752a':'#137268'}"><title>${fmt(r.t)} s · ${fmt(v)}</title></circle>`;prev=h+' '+a
 });
 return `<div class="chartBox"><svg viewBox="0 0 760 186" role="img" aria-label="${unit(d.cols[j])} over time"><path d="M65 20H728M65 84H728M65 148H728" stroke="#d4e4dd"/><g fill="#4a6665" font-size="12"><text x="0" y="24">${fmt(hi)}</text><text x="0" y="149">${fmt(lo)}</text><text x="60" y="175">0 s</text><text x="730" text-anchor="end" y="175">${fmt(last)} s</text></g><path d="M${x(arr[i].t)} 10V154" stroke="#df9d58" stroke-dasharray="4 4"/>${marks}</svg></div>
 <div class="small">${n} of ${arr.length} values · Median ${fmt(stats[2])} ${d.cols[j][1]}. Breaks mark missing data.</div>`
}
function distribution(){
 const {d,j}=st,values=d.rows.map(r=>r.v[j]).filter(v=>v!=null);
 if(!values.length)return '';
 const lo=Math.min(...values),hi=Math.max(...values),count=lo===hi?1:Math.min(12,Math.ceil(Math.sqrt(values.length))),width=(hi-lo)/count||1,hist=Array(count).fill(0);
 values.forEach(v=>hist[Math.min(count-1,Math.floor((v-lo)/width))]++);
 return `<div class="box block"><h3>Distribution · ${unit(d.cols[j])}</h3><p>Number of observations in each interval</p><div class="hist">${hist.map((n,k)=>`<div title="${fmt(lo+k*width)} – ${fmt(Math.min(hi,lo+(k+1)*width))}"><small>${n}</small><div style="height:${n*88/Math.max(...hist)}px"></div><small>${fmt(lo+k*width)}</small></div>`).join('')}</div><div class="small">Lower edges shown · Last bin includes ${fmt(hi)}</div></div>`
}
function matrix(){
 const {matrix:mat,cols}=st.d;
 if(!mat)return '';
 return `<section class="box block"><h2>Correlation matrix</h2><p>Pearson r · Teal shows positive relationships and orange shows negative ones. Each pair needs at least three eligible observations and variation in both measurements.</p>
 <div class="scroll"><table><thead><tr><th>Measurement</th>${mat.map((_,j)=>`<th title="${unit(cols[j])}">${j+1}</th>`).join('')}</tr></thead><tbody>${mat.map((line,i)=>`<tr><th>${i+1} · ${cols[i][0]}</th>${line.map(([r,n],j)=>`<td title="${cols[i][0]} × ${cols[j][0]}" style="background:${r==null?'#f1f3f2':'rgba('+(r<0?'248,160,79':'65,190,154')+','+Math.abs(r)*.55+')'}">${r==null?'—':r.toFixed(2)}<small>n=${n}</small></td>`).join('')}</tr>`).join('')}</tbody></table></div><p class="small">Shared formulas and time trends can inflate correlations. The matrix omits withheld frames. A sequence of frames is not a set of independent subjects.</p></section>`
}
function downloads(d){
 const pre=(d.demo?'Practice-':'')+d.mode;
 return `<div class="actions">${Object.entries({pdf:['PDF report','application/pdf'],xlsx:['Excel workbook','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'],csv:['CSV','text/csv']}).map(([k,[label,mime]])=>`<a download="${pre}.${k}" href="data:${mime};base64,${d.downloads[k]}" class="${k==='pdf'?'primary':'secondary'}">${label} ↓</a>`).join('')}
 ${d.downloads.zip?`<a class="secondary" download="Reviewed-masks.zip" href="data:application/zip;base64,${d.downloads.zip}">Masks ZIP ↓</a>`:''}
 ${d.preset?`<a class="secondary" download="Research-settings.json" href="data:application/json;charset=utf-8,${encodeURIComponent(JSON.stringify(d.preset))}">${d.preset?.synthetic?"Practice":"Research"} preset ↓</a>`:''}
 <button class="link" data-nav="home">Start over</button></div>`
}
function result(){
 stop();const {d,m,i,j,q}=st,len=d.rows.length,temporal=d.rows[0].t!=null;
 page(`<button class="back noprint" data-task="${m}">← Change input</button>
 <div class="between"><h1>${d.demo&&st.key?names[st.key]:d.title}</h1>${switches()}</div><div class="row lead"><span class="pill">${d.demo?'Practice · '+d.title:'Cloud analysis · Research only'}</span>${d.meta.fps?fmt(d.meta.fps)+' fps':''}${d.meta.width?d.meta.width+' × '+d.meta.height+' px':''}${d.meta.review?'Reviewed by '+esc(d.meta.review.code):''}</div>
 ${d.pending?'<div class="box"><h2>Check the outline</h2><p>White is the selected area (mask). Check that the orange outline follows the target and excludes unwanted background.</p>':''}
 ${d.controls?`<label class="field">Winning overlays <select id="panel">${d.controls.map((r,k)=>`<option value="${k}" ${k===q?'selected':''}>${r.label}</option>`).join('')}</select></label>`:''}
 <div id="pictures">${d.pending&&len>1?d.rows.map((r,k)=>`<h3>Frame ${k+1} of ${len}</h3>${panes(k)}<label class="tick"><input type="checkbox" required form="approve">I checked this cell and outline in frame ${k+1}.</label>`).join(''):panes()}</div>
 ${d.pending?`<form id="approve">${tick('ok',len>1?'All frames show the same cell with accurate outlines.':'I inspected all three panels and the outline fits the intended target.')}<div class="row"><input type="text" aria-label="Reviewer initials" id="review" placeholder="Your initials" required pattern="[A-Za-z0-9_]{1,16}" maxlength="16"><button id="submit" class="primary">Accept and measure</button><button type="button" class="secondary" id="reject">Reject outline</button></div></form><div id="status" role="status"></div></div>`:''}
 ${temporal?`<div class="box block"><div class="between"><label>Curve <select id="measure">${d.cols.map((c,k)=>`<option value="${k}" ${j===k?'selected':''}>${unit(c)}</option>`).join('')}</select></label><strong id="position"></strong></div><div id="curve">${curve()}</div><div class="row lead"><button id="play" class="secondary">Play frames</button><input id="slider" type="range" min="0" max="${len-1}" value="${i}" aria-label="Frame"></div></div>`:''}
 ${m==='camera'?`<label class="field">Inspect settings <select id="candidate">${d.rows.map((r,k)=>`<option value="${k}" ${k===i?'selected':''}>${r.label}</option>`).join('')}</select></label>`:''}
 ${d.pending?'':`<section id="metrics" class="block">${metrics()}</section>${!advanced&&(d.cols.length>3||temporal)?'<button class="link more" data-view="1">Show advanced results →</button>':''}`}
 ${d.timing?`<div class="metrics">${['t10','t50','t90'].map((k,h)=>`<div class="box"><strong>${['10% response','Half-time','90% response'][h]}</strong><div class="big">${fmt(d.timing[k].event_relative_s)} s</div></div>`).join('')}</div>`:''}
 <div class="box block"><h3>How to read this result</h3>${d.notes.map(t=>`<p>${esc(t)}</p>`).join('')}${d.pending?'<p>Measurements are held until you review this mask.</p>':downloads(d)}</div>
 ${advanced&&temporal?`<div id="dist">${distribution()}</div>${matrix()}`:''}
 ${advanced&&!d.pending?`<details><summary>All measurements & quality flags</summary><div class="scroll"><table><tr><th>Observation</th><th>Quality</th>${d.cols.map(c=>'<th>'+unit(c)+'</th>').join('')}<th>Details</th></tr>${d.rows.map((r,k)=>`<tr><td>${r.label||k+1}</td><td>${badge(r)}</td>${r.v.map(v=>'<td>'+fmt(v)+'</td>').join('')}<td>${esc(r.note)}</td></tr>`).join('')}</table></div></details><details><summary>Method and input fingerprints</summary><pre>${esc(JSON.stringify(d.meta,null,2))}</pre></details>`:''}
 ${d.demo?credit:''}
 <dialog><div class="between"><strong id="zoomlabel"></strong><button id="close" class="secondary">Close ×</button></div><img id="large" alt="Enlarged inspection view"></dialog>`);
 if(d.pending){
 $('#approve').onsubmit=ev=>{ev.preventDefault();run({code:$('#review').value,inspected:$('#ok').checked,grade:'GOOD',source:d.meta.source_digest||d.meta.sha256[0],mask:d.meta.mask_sha256})};
 $('#reject').onclick=()=>{$('#approve').remove();$('#status').innerHTML='<div class="warning">Outline rejected. Measurements are withheld.</div>'}
 }
 if(temporal){
 $('#position').textContent=position();
 $('#slider').oninput=ev=>{stop();move(+ev.target.value)};
 $('#measure').onchange=ev=>{st.j=+ev.target.value;$('#curve').innerHTML=curve();if($('#dist'))$('#dist').innerHTML=distribution()};
 $('#play').onclick=()=>{if(timer){stop();return}if(st.i===len-1)move(0);$('#play').textContent='Pause';timer=setInterval(()=>{if(st.i<len-1)move(st.i+1);if(st.i===len-1)stop()},Math.max(100,Math.min(1200,1000/(d.meta.fps||5))))}
 }
 if(d.controls)$('#panel').onchange=ev=>{st.q=+ev.target.value;$('#pictures').innerHTML=panes()};
 if($('#candidate'))$('#candidate').onchange=ev=>{st.i=+ev.target.value;$('#metrics').innerHTML=metrics()};
}
function position(){return 'Frame '+(st.i+1)+' of '+st.d.rows.length+' · '+fmt(st.d.rows[st.i].t)+' s'}
function move(i){
 st.i=i;$('#position').textContent=position();$('#curve').innerHTML=curve();$('#slider').value=i;$('#pictures').innerHTML=panes();$('#metrics').innerHTML=metrics()
}
document.addEventListener('click',ev=>{
 const el=ev.target.closest('button');if(!el)return;
 const {nav,task,example:k,zoom,view}=el.dataset;
 if(nav||task||k){
 if(k){stop();example(k);return}reset();if(nav)({home,library,guide})[nav]();else if(task)choose(task);else example(k);return
 }
 if(view!==undefined){
 advanced=view==='1';
 if(st.d){const more=el.classList.contains('more');result();if(more)$('#metrics').scrollIntoView({block:'start'})}
 else if(st.m){document.querySelectorAll('[data-view]').forEach(x=>x.setAttribute('aria-pressed',x.dataset.view===view));if($('form details'))$('form details').open=advanced}
 else home();return
 }
 if(zoom!==undefined){
 stop();$('#zoomlabel').textContent=el.querySelector('img').alt;$('#large').src=el.querySelector('img').src;$('dialog').showModal()
 }
 if(el.id==='close')$('dialog').close()
});
home();
