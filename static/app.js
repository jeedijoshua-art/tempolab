'use strict';
const $ = id => document.getElementById(id);
const audio = $('audio'), drop = $('drop');
const clicks = new ClickTrack(audio, $('metronome'), $('metrovolume'));
const fmt = t => Number.isFinite(t) ? Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0') : '—';
let selectedBeat = null, edits = new Map();
let file, result, url, request, bars = [], taps = [], barAnchor = null;
const meters = ['2/4','3/4','4/4','5/4','6/8','7/8','9/8','12/8'];
const pulses = [2,3,4,5,2,7,3,4];
const fixed = () => $('mode').value === 'fixed';
function choose(f) {
  if (!f || request) return;
  file = f;
  $('fileinfo').textContent = f.name+' · '+(f.size/1048576).toFixed(2)+' MB';
  $('selected').hidden = false;
  $('error').textContent = '';
}
$('browse').onclick = () => $('file').click();
$('file').onchange = e => choose(e.target.files[0]);
drop.onkeydown = e => {
  if (e.target === drop && ['Enter',' '].includes(e.key)) { e.preventDefault(); $('file').click(); }
};
drop.onclick = e => { if (![ $('file'), $('browse') ].includes(e.target)) $('file').click(); };
for (const type of ['dragenter','dragover','dragleave','drop']) drop.addEventListener(type,e => {
  e.preventDefault();
  drop.classList.toggle('drag', ['dragenter','dragover'].includes(type));
  if (type === 'drop') choose(e.dataTransfer.files[0]);
});
async function json(path, options) {
  const response = await fetch(path, options);
  const body = await response.json();
  if (!response.ok) throw Error(body.detail || 'Server error. Try analysing again.');
  return body;
}
$('analyze').onclick = async () => {
  if (!file || request) return;
  const controller = request = new AbortController(), signal = controller.signal;
  const selected = file;
  $('analyze').disabled = $('browse').disabled = true;
  $('progress').hidden = false;
  $('stage').textContent = 'Uploading locally';
  $('error').textContent = '';
  try {
    const data = new FormData();
    data.append('file',selected);
    const job = await json('/api/jobs',{method:'POST',body:data,signal});
    while (!signal.aborted) {
      const state = await json('/api/jobs/'+job.id,{signal});
      $('stage').textContent = state.stage;
      if (state.status === 'error') throw Error(state.error);
      if (state.status === 'complete') {
        result = state.result;
        url = URL.createObjectURL(selected);
        audio.src = url;
        show();
        break;
      }
      await new Promise(resolve=>setTimeout(resolve,400));
    }
  } catch (err) { if (!signal.aborted) $('error').textContent = err.message; }
  finally {
    request = null;
    $('analyze').disabled = $('browse').disabled = false;
    $('progress').hidden = true;
  }
};
function canvas(id) {
  const el = $(id), {width:w,height:h} = el.getBoundingClientRect();
  const scale = Math.min(2, window.devicePixelRatio || 1);
  const width = Math.max(1,Math.round(w*scale)), height = Math.max(1,Math.round(h*scale));
  if (el.width !== width) el.width = width;
  if (el.height !== height) el.height = height;
  const ctx = el.getContext('2d');
  ctx.setTransform(scale,0,0,scale,0,0);
  ctx.clearRect(0,0,w,h);
  return [ctx,w,h];
}
function view() {
  const duration = result.metadata.duration, span = duration / +$('zoom').value;
  return [+$('pan').value*(duration-span),span];
}
function draw() {
  if (!result) return;
  const [c,w,h] = canvas('wave'), [start,span] = view();
  const peaks = result.waveform_peaks, n = result.waveform.length;
  c.strokeStyle = '#80bda1';
  c.beginPath();
  for (let x=0;x<w;x++) {
    const first = Math.floor((start+x/w*span)/result.metadata.duration*n);
    const end = Math.min(n,Math.max(first+1,Math.ceil((start+(x+1)/w*span)/result.metadata.duration*n)));
    let lo=1, hi=-1;
    for(let i=first;i<end;i++) {
      lo=Math.min(lo,peaks ? peaks[i][0] : -result.waveform[i]);
      hi=Math.max(hi,peaks ? peaks[i][1] : result.waveform[i]);
    }
    c.moveTo(x,(1-hi)*h/2); c.lineTo(x,(1-lo)*h/2);
  }
  c.stroke();
  for (const [times,color,spacing] of [[clicks.events,$('mode').value==='manual'?'#a3acff':'#94d2b566',12],[bars,'#e5bb73',38]]) {
    c.strokeStyle=c.fillStyle=color;
    let previous=-Infinity;
    for(let i=lowerBound(times,start); i<times.length && times[i]<start+span;i++) {
      const x=(times[i]-start)/span*w;
      if(x-previous<spacing) continue;
      c.fillRect(x,0,1,h);
      if(times===bars && x-previous>=50) c.fillText(String(i+1),x+3,12);
      previous=x;
    }
  }
  if(selectedBeat!=null && clicks.events[selectedBeat]!=null){
    c.fillStyle='#fff'; c.fillRect((clicks.events[selectedBeat]-start)/span*w,0,2,h);
  }
  c.fillStyle='#ddd';
  c.fillText(start.toFixed(3)+' s',3,h-4);
  c.fillText((start+span).toFixed(3)+' s',Math.max(0,w-70),h-4);
  position();
}
function position() {
  if(!result) return;
  const [start,span]=view(), fraction=(audio.currentTime-start)/span;
  $('head').hidden=fraction<0 || fraction>1;
  $('head').style.left=100*fraction+'%';
  $('current').textContent=fmt(audio.currentTime);
  $('seek').value=audio.currentTime/result.metadata.duration*1000;
}
function graph() {
  if(!result) return;
  const [c,w,h]=canvas('graph'), points=result.tempo_map, values=points.map(p=>p.bpm).filter(v=>v!=null);
  c.fillStyle='#9ca8a5';
  if(!values.length){c.fillText('Insufficient local pulse evidence',5,20);return;}
  const low=Math.floor(Math.min(...values)-2), high=Math.ceil(Math.max(...values)+2);
  c.fillText(high+' BPM',0,12); c.fillText(low+' BPM',0,h-20);
  c.fillText('0:00',48,h-2); c.fillText(fmt(result.metadata.duration),w-30,h-2);
  c.strokeStyle='#a7e8ca';c.beginPath();let connected=false;
  for(const p of points){
    if(p.bpm==null){connected=false;continue;}
    const x=48+p.time/result.metadata.duration*(w-52), y=12+(high-p.bpm)/(high-low)*(h-35);
    if(connected)c.lineTo(x,y);else c.moveTo(x,y);
    c.fillRect(x-1,y-1,2,2);connected=true;
  }
  c.stroke();
}
new ResizeObserver(()=>{draw();graph();}).observe($('viewport'));
$('zoom').oninput=$('pan').oninput=draw;
function seek(t){if(Number.isFinite(audio.duration)) audio.currentTime=Math.max(0,Math.min(audio.duration,t));}
$('wave').onclick=e=>{const [s,d]=view(), rect=$('wave').getBoundingClientRect();const t=s+d*(e.clientX-rect.left)/rect.width;
  const right=lowerBound(clicks.events,t), left=Math.max(0,right-1);
  selectedBeat=right<clicks.events.length && Math.abs(clicks.events[right]-t)<Math.abs(clicks.events[left]-t)?right:left;
  seek(t);draw();};
$('seek').oninput=e=>seek(result.metadata.duration*e.target.value/1000);
audio.volume=.8;
$('volume').oninput=e=>audio.volume=+e.target.value;
function gainChanged(){
  $('gainvalue').textContent=$('metrovolume').value+' dB';
  clicks.muted=$('mute').checked;
  clicks.updateGain();
}
$('metrovolume').oninput=$('mute').onchange=gainChanged;
$('unity').onclick=$('metrovolume').ondblclick=()=>{$('metrovolume').value=0;gainChanged();};
$('accent').oninput=()=>{clicks.accentDb=+$('accent').value;$('accentvalue').textContent=clicks.accentDb+' dB';clicks.restart();};
$('preset').onchange=()=>{clicks.preset=$('preset').value;clicks.restart();};
clicks.onPeak=peak=>{$('peak').value=peak;};
async function activate(){try{await clicks.activate();clicks.restart();}catch(err){$('playerror').textContent=err.message;}}
$('metronome').onchange=()=>{if($('metronome').checked)activate();else clicks.stop();};
$('play').onclick=async()=>{
  try{
    if(!audio.paused){audio.pause();return;}
    if($('metronome').checked || clicks.context) await clicks.activate();
    await audio.play();
  }catch(err){$('playerror').textContent='Playback unavailable. Try WAV or MP3. '+err.message;}
};
for(const event of ['pause','ended','waiting','seeking','emptied'])audio.addEventListener(event,()=>clicks.stop());
for(const event of ['playing','seeked','ratechange'])audio.addEventListener(event,()=>clicks.restart());
audio.ontimeupdate=position;
audio.onplay=()=>$('play').textContent='❚❚';
audio.onpause=()=>$('play').textContent='▶';
audio.onerror=()=>{if(url)$('playerror').textContent='This browser could not play this file. Try a WAV or MP3 copy.';};
function reset(){
  request?.abort();clicks.stop();audio.pause();
  if(url) URL.revokeObjectURL(url);
  url=null;audio.removeAttribute('src');audio.load();
  result=file=null;bars=[];clicks.events=[];clicks.accents=new Set();taps=[];
  $('file').value='';$('selected').hidden=$('results').hidden=true;$('upload').hidden=false;
  $('playerror').textContent='';$('metronome').checked=false;
}
$('reset').onclick=reset;
window.addEventListener('pagehide',()=>{request?.abort();clicks.stop();audio.pause();});
function restore() {
  edits.clear();selectedBeat=null;
  $('mode').value='detected';
  $('manual').value=result.bpm ?? '';
  $('offset').value=result.first_beat ?? 0;
  $('signature').value=result.time_signature ?? '';
  barAnchor=null;taps=[];$('signature').dataset.explicit='';
  rebuild();
}
function rebuild() {
  const bpm=$('mode').value!=='detected'?+$('manual').value:result.bpm;
  const meter=$('mode').value!=='detected'?$('signature').value:result.time_signature;
  const offset=$('mode').value!=='detected'?+$('offset').value:result.first_beat;
  if(fixed()) {
    const valid=Number.isFinite(bpm)&&bpm>=10&&bpm<=600&&Number.isFinite(offset)&&offset>=0;
    const count=valid?Math.max(0,Math.ceil((result.metadata.duration-offset)*bpm/60)):0;
    clicks.events=Array.from({length:count},(_,i)=>offset+i*60/bpm);
    const group=pulses[meters.indexOf(meter)];
    const origin=barAnchor ?? (result.downbeats[0] ?? offset);
    const phase=Math.round((origin-offset)*bpm/60);
    const allowBarAccent=barAnchor!=null || $('signature').dataset.explicit==='yes' || result.downbeats.length>0;
    bars=group && allowBarAccent?clicks.events.filter((_,i)=>(i-phase)%group===0):barAnchor==null?[]:clicks.events.slice(phase,phase+1);
  } else if ($('mode').value==='manual') {
    const scale=result.bpm && +$('manual').value>0 ? result.bpm/+$('manual').value : 1;
    const first=result.beats[0] ?? 0;
    const accentTimes=new Set(result.downbeats);
    const pairs=result.beats.map((t,i)=>({time:(+$('offset').value)+(t-first+(edits.get(i)??0))*scale,accent:accentTimes.has(t)}));
    clicks.events=pairs.map(p=>p.time);
    const group=pulses[meters.indexOf($('signature').value)];
    if(barAnchor!=null || $('signature').dataset.explicit==='yes'){
      const origin=lowerBound(clicks.events,barAnchor??result.downbeats[0]??first);
      bars=clicks.events.filter((_,i)=>group?(i-origin)%group===0:i===origin);
    }else bars=pairs.filter(p=>p.accent).map(p=>p.time);
  } else { clicks.events=result.beats; bars=result.downbeats; }
  clicks.accents=new Set(bars);clicks.restart();
  const unit=$('mode').value!=='detected' ? (['6/8','9/8','12/8'].includes(meter)?'dotted quarter':meter==='7/8'?'eighth note':meter?'quarter note':'selected pulse') : result.bpm_unit;
  const rows=[['Grid',$('mode').value],['Pulse BPM',bpm||'Undetermined'],['Time signature',meter||'Undetermined'],['Beat unit',unit],['First beat',offset==null?'Unknown':offset+' s'],['Stability',result.stability]];
  if(['dotted quarter','eighth note'].includes(unit)&&bpm) rows.push(['Quarter-note project BPM',+(bpm*(unit==='dotted quarter'?1.5:.5)).toFixed(2)]);
  $('logic').replaceChildren(...rows.flatMap(([k,v])=>{const a=document.createElement('dt'),b=document.createElement('dd');a.textContent=k;b.textContent=v;return[a,b];}));
  $('logicwarning').textContent=['Variable','Gradual tempo drift'].includes(result.stability)?'Use a tempo map. One project BPM cannot follow this recording.':'';
  draw();
}
function manual(){ if($('mode').value!=='manual') $('mode').value='fixed';rebuild(); }
function setTempo(value){if(Number.isFinite(value)&&value>=10&&value<=600){$('manual').value=value.toFixed(2);manual();}}
function setOffset(value){$('offset').value=Math.max(0,Math.min(result.metadata.duration,value)).toFixed(3);manual();}
$('mode').onchange=rebuild;
$('manual').onchange=()=>setTempo(+$('manual').value);
$('signature').onchange=()=>{$('signature').dataset.explicit='yes';manual();};
$('offset').onchange=()=>setOffset(+$('offset').value);
$('half').onclick=()=>setTempo(+$('manual').value/2);
$('double').onclick=()=>setTempo(+$('manual').value*2);
$('candidates').onchange=()=>setTempo(+$('candidates').value);
$('first').onclick=()=>setOffset(audio.currentTime);
$('bar').onclick=()=>{barAnchor=audio.currentTime;if($('mode').value==='manual')rebuild();else setOffset(audio.currentTime);};
$('movebeat').onclick=()=>{
  if($('mode').value!=='manual'||selectedBeat==null){$('playerror').textContent='Choose Manual beat grid, click a beat, then seek to its new position.';return;}
  const i=selectedBeat,t=audio.currentTime;
  if(i>=clicks.events.length || t<=(clicks.events[i-1]??-.001) || t>=(clicks.events[i+1]??Infinity)){ $('playerror').textContent='Keep the beat between its neighbours.';return; }
  const scale=result.bpm && +$('manual').value>0 ? result.bpm/+$('manual').value : 1;
  edits.set(i,(edits.get(i)??0)+(t-clicks.events[i])/scale);rebuild();
};
$('restore').onclick=restore;
for(const button of document.querySelectorAll('[data-ms]'))button.onclick=()=>setOffset(+$('offset').value+Number(button.dataset.ms)/1000);
$('tap').onclick=()=>{
  const now=performance.now();
  if(now-(taps.at(-1)??0)>3000)taps=[];
  taps.push(now);taps=taps.slice(-9);
  if(taps.length<3)return;
  const gaps=taps.slice(1).map((t,i)=>t-taps[i]).sort((a,b)=>a-b);
  const median=gaps[Math.floor(gaps.length/2)], good=gaps.filter(t=>Math.abs(t-median)<median*.22);
  setTempo(60000*good.length/good.reduce((a,b)=>a+b,0));
};
$('copy').onclick=async()=>{
  try{
    const terms=[...$('logic').querySelectorAll('dt')];
    await navigator.clipboard.writeText(terms.map(t=>t.textContent+': '+t.nextElementSibling.textContent).concat($('logicwarning').textContent).join('\n'));
    $('playerror').textContent='Settings copied.';
  }catch{ $('playerror').textContent='Clipboard unavailable. Select and copy the settings below.'; }
};
function show(){
  $('upload').hidden=true;$('results').hidden=false;
  $('bpm').textContent=result.bpm??'—';$('meter').textContent=result.time_signature??'Undetermined';
  $('meter').classList.toggle('smallvalue',!result.time_signature);
  $('meterconfidence').textContent=result.meter_confidence.level+' confidence';
  $('bpmconfidence').textContent=result.tempo_confidence.level+' confidence · '+result.bpm_unit;
  $('stability').textContent=result.stability;
  $('range').textContent=result.tempo_min==null?'':result.tempo_min+'–'+result.tempo_max+' BPM';
  $('duration').textContent=fmt(result.metadata.duration);
  $('details').textContent=[result.metadata.filename,result.processing_seconds+' s processing',result.tempo_confidence.explanation,result.meter_confidence.explanation,'First reliable beat: '+(result.first_reliable_beat??'unknown')+' s','First downbeat: '+(result.first_downbeat??'unknown')+' s','Bar one: user-defined','Meter alternatives: '+(result.alternative_meters.join(', ')||'none')].join(' · ');
  $('warnings').textContent=[...result.warnings,...result.tempo_changes].join(' ');
  $('signature').replaceChildren(new Option('Undetermined',''),...meters.map(m=>new Option(m,m)));
  $('candidates').replaceChildren(new Option('Tempo candidates',''),...[result.bpm,...result.alternative_tempos].filter(Boolean).map(b=>new Option(b+' BPM',b)));
  $('pan').value=0;$('zoom').value=1;restore();graph();
}

document.addEventListener('visibilitychange',()=>{if(document.hidden){audio.pause();clicks.stop();}});
