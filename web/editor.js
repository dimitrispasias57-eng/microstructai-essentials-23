'use strict';
function studioForm(m){
 const movie=m==='movie',track=m==='track',compare=m==='compare',cell=m==='cell',moving=movie||track;
 const choices=movie?['Bright gaps','Dark cells','Light cells','Aggregates','Field texture']:track?['Light cells','Dark cells','Native DPC','Supplied masks']:cell?['Native DPC','Light cells','Dark cells']:compare?['Light shapes','Dark shapes','Supplied masks']:['Light shapes','Dark shapes'];
 const keys={'Aggregates':'aggregate','Field texture':'texture','Bright gaps':'gaps','Dark cells':'dark','Light cells':'light','Dark shapes':'dark','Light shapes':'light','Native DPC':'native','Supplied masks':'masks'};
 const demos={track:[['MovingCell.mp4','Track a moving cell','light']],movie:[['Groups.mp4','Separate pairs and triplets','aggregate'],['Gaps.mp4','Explore field texture','texture'],['CellField.png','Detect eight cells','dark'],['CellField.mp4','Detect cells in a video','dark'],['Gaps.mp4','Review bright gaps','gaps']],cell:[['Cell-X100.png','Outline a DPC cell','native']],structure:[['Particles.png','Separate particles','dark']],compare:[['CellField.png','Draw a reference','dark']]}[m];
 const intro={track:'Start with the target near the centre. We follow its position and size through the clip. Verify the same cell in each frame or leave a gap if you lose it.',movie:'Choose a method for your image. Use Aggregates for visible cells or Field texture for dense EMBIO recordings.',cell:'Choose native DPC for a centred 96 × 96 grayscale crop. For other images, use an isolated light or dark cell.',structure:'Choose the brightness of your target. You can refine the selection before measuring.',compare:'Generate a proposal and paint your own reference from the original, or compare two aligned masks.'}[m];
 st={m};
 page(`${back}<div class="between"><h1>${tasks[m][0]}</h1>${switches()}</div><div class="cols"><section class="box">
 <span class="tag">1 · Choose input</span><h2>Create a mask</h2><p>${intro}</p>
 <form id="form">
 ${movie?'<div class="methodTabs"><button type="button" id="gapsTab" aria-pressed="true">Gap analysis</button><button type="button" id="cellsTab" aria-pressed="false">Cell detection</button><button type="button" id="aggTab">Aggregates</button><button type="button" id="texTab">Field texture</button></div>':''}
 <label class="field" id="methodLabel">${movie?'Find':'Detection'} <select id="method">${choices.map(v=>`<option value="${keys[v]}">${v}</option>`).join('')}</select></label>
 <div id="methodTip" class="small"></div>
 ${movie?`<section class="prep">
 <div id="groupOpts" hidden>
 <label class="field">Appearance <select id="contrast"><option value="dark">Dark cells</option><option value="light">Light cells</option></select></label>
 ${num('diameter','Typical cell diameter (px)',8,200,'','any',false)}
 <p class="small">Estimate the width of one isolated cell at the original resolution. The Groups sample uses 28 px.</p>
 ${tick('resolved','I can distinguish individual cells in this field.',false)}</div>
 <label class="field" id="profileLabel">Image processing <select id="profile"><option value="original">Original app · processed grayscale</option><option value="raw">Raw grayscale crop</option><option value="local">Local illumination correction</option></select></label>
 <div id="cropBox">${num('crop','Centre crop (% of width and height)',40,100,70,1,false)}</div>
 <p class="small" id="prepNote"></p>
 <div id="compactBox" hidden>${tick('compact','Prepare a 70% centre crop of my 640 × 480 EMBIO PNGs in this browser.',false)}<p class="small">Only grayscale crops are uploaded. Use numbered PNGs at the recorded rate. Up to 200 frames per run.</p></div>
 </section>`:''}
 <div id="inputs"></div><p id="order" class="small"></p>
 <div id="rate" hidden>${num('fps','Recorded frames per second',.01,1000,'','any',false)}</div>
 <p class="small">PNG, JPEG, BMP or single-plane TIFF. Up to 1 MP per image, 8 MiB each. ${moving?'MP4, MOV or AVI at constant rate. Up to 16 million decoded channel pixels. ':''}32 MiB total.</p>
 ${compare?'':`<details ${advanced?'open':''}><summary>Optional calibration${movie?' and timing':''}</summary>${num('scale','Verified isotropic scale (µm/px)',.000001,10000,'','any',false)}<p class="small">Leave blank for pixels.</p>
 ${movie?`<div id="eventGroup" hidden>${tick('event','I can document the baseline and onset.',false)}${num('onset','Event time in seconds',0,1e6,'','any',false)}</div><div id="presetGroup" hidden>${field(1,'Optional camera preset','.json',false,true)}${tick('presetOK','I checked the camera settings and matching setup.',false)}</div>`:''}</details>`}
 <div class="hint">Only use de-identified files. Streamlit processes uploads for this analysis.</div>
 <button class="primary" id="submit">Create masks ${arrow}</button></form>
 <div id="status" role="status"></div></section>
 <section class="box"><span class="tag">Try it first</span><h2>Practice in the editor</h2><p>Open a sample to try the brush, eraser and outline adjustment.</p>
 ${demos.map(([file,label],i)=>`<button class="sample" data-try="${i}"><img class="thumb" alt="" src="Samples/${file.endsWith('.png')?file:file==='Groups.mp4'?'Groups/F05.png':file==='MovingCell.mp4'?'CellFrames/C007.png':file==='CellField.mp4'?'CellField.png':'Gaps.png'}"><span>${label}<span class="small">${file}</span></span>${arrow}</button>`).join('')}
 <h3 class="block">Worked examples</h3>${tasks[m][4].map(exampleRow).join('')}<div class="actions">${zip}</div>${cell?credit:''}</section></div>`);
 const method=()=>$('#method').value;
 const isVideo=()=>moving&&method()!=='masks'&&/\.(mp4|mov|avi)$/i.test(list(0)[0]?.name||'');
 function sync(){
   const f=list(0),time=moving&&f.length>1,video=isVideo();
   $('#rate').hidden=!time;$('#fps').required=time;$('#fps').disabled=!time;
   $('#order').textContent=f.map(x=>x.name).join(' · ');
   if(movie){
    const gap=method()==='gaps';
    $('#eventGroup').hidden=!(gap&&(video||f.length>=5));
    $('#presetGroup').hidden=!(gap&&video);
    if($('#presetGroup').hidden)$('#f1').value='';
    const agg=method()==='aggregate',tex=method()==='texture';
    for(const [id,pressed] of [['aggTab',agg],['texTab',tex],['cellsTab',!gap&&!agg&&!tex],['gapsTab',gap]])$('#'+id).setAttribute('aria-pressed',pressed);
    $('#methodLabel').hidden=agg||tex||gap;
    $('#groupOpts').hidden=!agg;$('#diameter').disabled=$('#resolved').disabled=!agg;
    $('#diameter').required=$('#resolved').required=agg;
    $('.prep').hidden=!(agg||tex||gap);$('#profileLabel').hidden=tex;
    $('#profile').querySelector('[value=local]').disabled=gap;
    $('#compactBox').hidden=!tex||video;
    if(!tex||video)$('#compact').checked=false;
    if($('#compact').checked)$('#crop').value=70;
    $('#crop').disabled=$('#compact').checked||!(agg||tex||gap);
    $('#scale').closest('details').hidden=tex;$('#scale').disabled=tex;
    $('#submit').innerHTML=(tex?'Measure texture ':'Create masks ')+arrow;
    $('#prepNote').textContent=tex?'Local background is removed over 25 px. Results describe texture only.':$('#profile').value==='raw'?'Use the grayscale crop before segmentation. Best for a uniform background.':$('#profile').value==='local'?'Remove slow brightness changes with a 25 px window. Check for artificial edges.':'The original Iraw01 method corrects background, normalizes contrast and removes column offsets.';
    if(agg||tex)$('#methodTip').textContent=agg?'Connected cells form a group. Cyan boundaries separate likely cells. Review each frame.':'No cell boundaries required. See contrast, bright and dark area and spatial correlation over time.';
   }
 }
 function update(){
   if(movie){
     $('#crop').value=['aggregate','dark','light'].includes(method())?100:70;
     $('#profile').value=method()==='aggregate'?'raw':'original';
   }
   const masks=method()==='masks',native=method()==='native';
   $('#methodTip').textContent=masks?'Use aligned lossless binary masks. White marks the target.':native?'Centred grayscale DPC crops only. This model does not track motion.':movie?(method()==='gaps'?'The central 70% of each dimension is analysed. Editing gaps switches the run to geometry only.':'Full field. Touching cells may count as one region. No gap indices are generated.'):'Automatic brightness threshold. Review before measuring.';
   const label=compare&&masks?'Proposed mask':masks?'Numbered masks':moving&&!native?'Image, numbered frames or video':track?'Numbered DPC crops':'Original image';
   const accept=masks?'.png,.bmp,.tif,.tiff':'.png,.jpg,.jpeg,.bmp,.tif,.tiff'+(moving&&!native?',.mp4,.mov,.avi':'');
   const group=masks?'mask':native?'native':'auto';
   if($('#inputs').dataset.group!==group){
    $('#inputs').dataset.group=group;
    $('#inputs').innerHTML=field(0,label,accept,moving)+(compare&&masks?field(1,'Reference mask',accept):'')+(moving?`<p class="small">${track?'One image or 3–100 frames.':'One image or 2–200 frames.'} Number filenames in time order.</p>`:'');
    $('#f0').onchange=sync
   }
   sync()
 }
 $('#method').onchange=update;
 if(movie){
 $('#aggTab').onclick=()=>{$('#method').value='aggregate';update()};
 $('#texTab').onclick=()=>{$('#method').value='texture';update()};
 $('#profile').onchange=sync;$('#compact').onchange=sync;
 $('#gapsTab').onclick=()=>{$('#method').value='gaps';update()};$('#cellsTab').onclick=()=>{$('#method').value='dark';update()}}
 update();
 $('#form').onsubmit=async ev=>{
    ev.preventDefault();const f=list(0),video=isVideo(),compact=movie&&$('#compact').checked;
    let files=f.concat(list(1));
    if(compact){
      const epoch=seq,form=$('#form');
      form.inert=true;
      try{files=await packCrops(f,epoch)}catch(e){if(epoch===seq)error(e.message);return}finally{form.inert=false}
      if(epoch!==seq)return
    }
    if(files.some(x=>!x.size)||files.reduce((t,x)=>t+x.size,0)>33554432+5000)return error('Choose nonempty files under 32 MiB total.');
    if(moving&&f.length>1&&f.some(x=>/\.(mp4|mov|avi)$/i.test(x.name)))return error('Use one video or one ordered set of images.');
    if(new Set(f.map(x=>x.name.toLowerCase())).size!==f.length)return error('Use unique numbered filenames.');
    const cfg={studio:true,input:video?'video':'images',method:method(),fps:$('#fps').value,scale:$('#scale')?.value};
    if(movie){
      if(['aggregate','texture','gaps'].includes(method()))cfg.crop=+$('#crop').value;
      if(['aggregate','gaps'].includes(method()))cfg.profile=$('#profile').value;
      if(method()==='aggregate')Object.assign(cfg,{resolved:$('#resolved').checked,diameter:+$('#diameter').value,polarity:$('#contrast').value});
      if(method()==='texture')cfg.compact=compact
    }
    if(movie&&!$('#eventGroup').hidden&&$('#event').checked){
      cfg.onset=$('#onset').value;cfg.event=true;if(!cfg.onset)return error('Enter the documented event time.')
    }
    if(movie&&list(1).length){
      if(!$('#presetOK').checked||files[1].size>5000)return error('Check the camera preset and confirm your settings.');
      try{cfg.presetRate=JSON.parse(await files[1].text()).fps;cfg.presetOK=true}catch{return error('Choose an Essentials 2 settings file.')}
    }
    st={m,files,cfg};await run()
 };
 document.querySelectorAll('[data-try]').forEach(el=>el.onclick=async()=>{
   const [file,,method]=demos[+el.dataset.try],token=seq;
   try{const response=await fetch('Samples/'+file);if(!response.ok)throw Error();
     const blob=await response.blob();if(token!==seq)return;
     st={m,files:[blob],cfg:{studio:true,input:file.endsWith('mp4')?'video':'images',method,practice:true,...(method==='aggregate'?{diameter:28,polarity:'dark',profile:'raw',resolved:true,crop:100}:{})}};await run()
   }catch{if(token===seq)error('The sample could not be opened. Try the ZIP instead.')}
 })
}


async function editMasks(d){
 const {m,cfg}=st,frames=d.frames,n=frames.length,tracking=m==='track'&&n>1,compare=m==='compare',gaps=m==='movie'&&cfg.method==='gaps';
 const expected=seq,agg=cfg.method==='aggregate',canSkip=tracking||(agg&&n>1);
 const framesName=compare?'Panel':'Frame',refs=compare?['Proposal','Reference']:[];
 const canvas=()=>document.createElement('canvas'),source=canvas(),raw=canvas();
 const labels=agg?'Review touching cells':tracking?'Follow the same cell':compare?'Review both masks':gaps?'Check the gaps':m==='movie'?'Check cell regions':'Check the outline';
 const intro=agg?'Orange marks the contact group. Cyan lines preview the automatic split. Edit the foreground or erase a bridge. Splits are recalculated after review.':tracking?'Keep only the target. Exclude a frame if you cannot identify the cell. Corrections affect this frame only.':gaps?'White marks gaps in the centre crop. Editing switches to gap geometry without normalized scores or half-time.':compare?'Check the proposal and reference separately. A white pixel belongs to the object.':'White pixels are measured. Add a missing area or erase unwanted pixels.';
 page(`<div class="between"><button class="back" data-task="${m}">← Change input</button><span class="pill">${cfg.practice?'Practice · ':''}${tasks[m][0]} ${d.fps?' · '+fmt(d.fps)+' fps':''}</span></div>
 <div class="between"><h1>${labels}</h1><span class="tag">2 · Review</span></div><p>${intro}</p>
 <div class="reviewBar" ${n===1?'hidden':''}><button class="secondary" id="prev">← Previous</button><select aria-label="Select frame" id="picker"></select><button class="secondary" id="next">Next →</button><span class="pill" id="progress"></span></div>
 ${agg?'<div class="splitPreview"><img id="splitShot" alt="Automatic split preview"><div><strong>Proposed separation</strong><p id="splitNote"></p><span class="small">Touching regions are candidates for review. Contact alone does not establish adhesion.</span></div></div>':''}
 <div id="advice" class="warning" hidden></div>
 <section class="workbench box"><div class="tools">
 <div class="methodTabs"><button id="brush" aria-pressed="true">Brush</button><button id="eraser" aria-pressed="false">Eraser</button></div>
 <label>Size <input id="size" aria-label="Brush size" type="range" min="1" max="60" value="6"> <output id="diam">6 px</output></label>
 <button id="undo">Undo</button><button id="resetMask">Reset</button><button id="empty">Clear</button>
 <label>Zoom <select id="zoomScale"><option value="1">1×</option><option value="2">2×</option><option value="4">4×</option></select></label>
 </div>
 <div class="desk">
 <div><div class="between"><strong>Editable outline</strong><span id="dims" class="small"></span></div><div class="paint"><canvas id="paint" aria-label="Draw on this outline"></canvas></div></div>
 <div class="sideViews"><div><strong>Original</strong><img alt="Original image" id="sourceShot"></div><div><strong>Selected area · Mask</strong><canvas id="mask"></canvas></div></div></div>
 <div class="tools"><label>Outline sensitivity <input type="range" min="-5" max="5" value="0" id="sensitivity"><output id="offset">0 px</output></label><span class="small">Shrink or grow the selection</span><button id="applySize" class="secondary">Apply</button><span class="small" id="pixels"></span></div>
 <div class="small">Draw directly on the orange outline. Clear removes the selection. Reset restores the automatic proposal.</div></section>
 <div class="reviewBar" ${n===1?'hidden':''}><button class="primary" id="accept">Approve mask</button>${canSkip?'<button class="secondary" id="skip">Exclude frame</button>':''}<span id="decision" role="status"></span></div>
 <form id="approve" class="box"><span class="tag">3 · Measure</span>
 ${tick('ok',tracking?'I checked identity and timing across all included frames.':compare?'Both masks describe the same aligned target.':'I inspected the original, mask and outline for every included image.')}
 <div class="row"><input aria-label="Reviewer initials" type="text" id="review" placeholder="Your initials" required pattern="[A-Za-z0-9_]{1,16}" maxlength="16"><button id="submit" class="primary">Accept and measure</button><button type="button" class="secondary" data-task="${m}">Cancel</button></div></form><div id="status" role="status"></div>`);
 const paint=$('#paint'),white=$('#mask'),ctx=paint.getContext('2d'),maskCtx=white.getContext('2d');
 let k=0,w,h,tool=1,ready=false,undo=[],stroke=null,revision=0;
 function loadImg(url){const x=new Image();x.src=url;return x.decode().then(()=>x)}
 function sync(){
    $('#prev').disabled=k===0;$('#next').disabled=k===n-1;
    const count=frames.filter(f=>f.approved).length;
    $('#picker').innerHTML=frames.map((f,i)=>`<option value="${i}" ${i===k?'selected':''}>${refs[i]||framesName+' '+(i+1)+' of '+n} ${f.skip?'· Excluded':f.approved?'✓':f.warning?'· Check':''}</option>`).join('');
    $('#progress').textContent=count+' of '+n+' checked';
    $('#decision').textContent=frames[k].skip?'Excluded':frames[k].approved?'Approved':frames[k].edited?'Changed · Review again':'Awaiting review';
    $('#accept').textContent=n>1?'Approve and continue':'Approve mask';
    $('#undo').disabled=!undo.length;$('#submit').disabled=n===1?!ready:count!==n||frames.every(f=>f.skip);
    $('#accept').disabled=!ready;
    if(canSkip)$('#skip').disabled=!ready;
 }
 function render(){
    const a=frames[k].bits,mono=maskCtx.createImageData(w,h),over=source.getContext('2d').getImageData(0,0,w,h);
    let total=0;
    for(let i=0;i<a.length;i++){
      const p=i*4;mono.data[p+3]=255;if(!a[i])continue;
      total++;mono.data[p]=mono.data[p+1]=mono.data[p+2]=255;
      const edge=i%w===0||i%w===w-1||!a[i-1]||!a[i+1]||!a[i+w]||!a[i-w];
      if(edge){over.data[p]=255;over.data[p+1]=150;over.data[p+2]=25}
      else{over.data[p]*=.78;over.data[p+1]=over.data[p+1]*.78+49;over.data[p+2]=over.data[p+2]*.78+38}
    }
    ctx.putImageData(over,0,0);maskCtx.putImageData(mono,0,0);
    $('#pixels').textContent=total.toLocaleString()+' selected pixels'
 }
 function zero(){ $('#sensitivity').value=0;$('#offset').textContent='0 px' }
 async function open(i){
    const id=++revision;k=i;undo=[];stroke=null;ready=false;sync();zero();const f=frames[i];
    if(agg){$('#splitShot').src=f.boundaries;$('#splitNote').textContent=f.edited?'Edited mask · splits will be recalculated':f.splitNote}
    $('#advice').hidden=!f.warning;$('#advice').textContent=f.warning;
    const [img,proposal]=await Promise.all([loadImg(f.src),loadImg(f.mask)]);
    if(id!==revision||expected!==seq)return;
    w=img.naturalWidth;h=img.naturalHeight;
    for(const c of [paint,source,white,raw]){c.width=w;c.height=h}
    $('.paint').classList.toggle('square',w/h<1.4);$('#dims').textContent=w+' × '+h+' px';
    source.getContext('2d').drawImage(img,0,0);$('#sourceShot').src=f.src;
    if(!f.bits){
      const ctx=raw.getContext('2d');ctx.drawImage(proposal,0,0);
      const data=ctx.getImageData(0,0,w,h).data;
      f.bits=new Uint8Array(w*h);for(let p=0;p<f.bits.length;p++)f.bits[p]=data[p*4]>127?1:0;
      f.origin=f.bits.slice()
    }
    ready=true;render();sync()
 }
 function invalidate(){
   if(agg)$('#splitNote').textContent='Initial proposal only · edits will trigger a new split';
   Object.assign(frames[k],{approved:false,skip:false,edited:true});$('#ok').checked=false;$('#status').innerHTML='';sync()
 }
 function save(){undo.push(frames[k].bits.slice());if(undo.length>14)undo.shift();invalidate()}
 function change(action){if(!ready)return;save();action(frames[k]);zero();render()}
 $('#prev').onclick=()=>open(k-1);$('#next').onclick=()=>open(k+1);$('#picker').onchange=ev=>open(+ev.target.value);
 $('#undo').onclick=()=>{if(!ready||!undo.length)return;frames[k].bits=undo.pop();invalidate();zero();render()};
 $('#resetMask').onclick=()=>change(f=>f.bits=f.origin.slice());$('#empty').onclick=()=>change(f=>f.bits.fill(0));
 $('#size').oninput=ev=>$('#diam').textContent=ev.target.value+' px';
 $('#zoomScale').onchange=ev=>paint.style.width=+ev.target.value*100+'%';
 $('#sensitivity').oninput=ev=>$('#offset').textContent=ev.target.value+' px';
 $('#applySize').onclick=()=>{const v=+$('#sensitivity').value;if(v)change(f=>{
   for(let j=0;j<Math.abs(v);j++){
     const a=f.bits,b=a.slice();
     for(let i=0;i<a.length;i++){
       const l=i%w&&a[i-1],r=i%w!==w-1&&a[i+1];
       b[i]=+(v>0?!!(a[i]||l||r||a[i+w]||a[i-w]):!!(a[i]&&l&&r&&a[i+w]&&a[i-w]))
     }f.bits=b
   }
 })};
 for(const [id,v] of [['brush',1],['eraser',0]])$('#'+id).onclick=()=>{tool=v;$('#brush').setAttribute('aria-pressed',!!v);$('#eraser').setAttribute('aria-pressed',!v)};
 function draw(ev){
    const rect=paint.getBoundingClientRect(),x=Math.floor((ev.clientX-rect.left)*w/rect.width),y=Math.floor((ev.clientY-rect.top)*h/rect.height);
    const r=(+$('#size').value-1)/2,step=Math.max(1,Math.ceil(Math.hypot(x-stroke.x,y-stroke.y)/Math.max(1,r*.7))||1);
    for(let t=1;t<=step;t++){
      const cx=Math.round(x+(stroke.x-x)*(1-t/step)),cy=Math.round(y+(stroke.y-y)*(1-t/step));
      for(let j=Math.max(0,Math.ceil(cy-r));j<=Math.min(h-1,cy+r);j++)
        for(let i=Math.max(0,Math.ceil(cx-r));i<=Math.min(w-1,cx+r);i++)
          if((i-cx)**2+(j-cy)**2<=r*r)frames[k].bits[j*w+i]=tool
    }
    stroke={x,y};render()
 }
 paint.onpointerdown=ev=>{
    if(!ready||ev.button!==0)return;ev.preventDefault();save();paint.setPointerCapture(ev.pointerId);
    const rect=paint.getBoundingClientRect();stroke={x:Math.floor((ev.clientX-rect.left)*w/rect.width),y:Math.floor((ev.clientY-rect.top)*h/rect.height)};draw(ev)
 };
 paint.onpointermove=ev=>{if(ready&&stroke&&paint.hasPointerCapture(ev.pointerId))draw(ev)};
 paint.onlostpointercapture=paint.onpointercancel=paint.onpointerup=()=>stroke=null;
 function approve(skip){
    const f=frames[k];if(!ready)return;
    if(!skip&&!f.bits.some(Boolean)&&m!=='movie'){ $('#decision').textContent='Draw a selection first.';return }
    f.skip=skip;f.approved=true;sync();
    const next=frames.findIndex((f,i)=>i>k&&!f.approved),other=frames.findIndex(f=>!f.approved);
    if(other>=0)open(next>=0?next:other);else $('#approve').scrollIntoView({block:'nearest'})
 }
 $('#accept').onclick=()=>approve(false);if(canSkip)$('#skip').onclick=()=>approve(true);
 $('#approve').onsubmit=async ev=>{
    ev.preventDefault();if(n===1)frames[0].approved=true;if(!frames.every(f=>f.approved))return;
    const edits={},skip=[];
    frames.forEach((f,i)=>{
      if(f.skip)skip.push(i);
      if(f.edited){
       const bits=new Uint8Array(Math.ceil(f.bits.length/8));f.bits.forEach((v,j)=>bits[j>>3]|=v<<(7-j%8));
       let str='';for(let j=0;j<bits.length;j+=8192)str+=String.fromCharCode(...bits.subarray(j,j+8192));edits[i]=btoa(str)
      }
    });
    const data={token:d.token,count:n,inspected:$('#ok').checked,code:$('#review').value,skip,edits};
    const board=$('.workbench');board.inert=true;
    document.querySelectorAll('.reviewBar').forEach(x=>x.inert=true);
    await run(data);
    if(expected===seq&&board.isConnected){board.inert=false;document.querySelectorAll('.reviewBar').forEach(x=>x.inert=false);sync()}
 };
 await open(0)
}

async function packCrops(files,epoch){
 if(files.length>200)throw Error('Use up to 200 frames.');
 const canvas=document.createElement('canvas');canvas.width=448;canvas.height=336;
 const ctx=canvas.getContext('2d',{willReadFrequently:true}),out=[];
 for(const f of files){
   if(epoch!==seq)throw Error('Cancelled.');
   $('#status').textContent='Preparing crop '+(out.length+1)+' of '+files.length;
   const header=new DataView(await f.slice(0,32).arrayBuffer());
   if(header.byteLength<26||header.getUint32(0)!==0x89504e47||header.getUint32(16)!==640||header.getUint32(20)!==480||header.getUint8(24)!==8||![0,2].includes(header.getUint8(25))||f.size>8388608)
     throw Error('Compact input requires 640 × 480 grayscale or RGB 8-bit PNGs.');
   const im=await createImageBitmap(f,{colorSpaceConversion:'none',imageOrientation:'none'});
   if(im.width!==640||im.height!==480){im.close();throw Error('Check image orientation.')}
   ctx.drawImage(im,96,72,448,336,0,0,448,336);im.close();
   const rgba=ctx.getImageData(0,0,448,336).data,gray=new Uint8Array(448*336);
   for(let j=0;j<gray.length;j++){
    const i=j*4;if(rgba[i+3]!==255)throw Error('Use images without transparency.');
    gray[j]=(19595*rgba[i]+38470*rgba[i+1]+7471*rgba[i+2]+32768)>>16
   }
   out.push(new Blob([gray]))
 }
 return out
}
