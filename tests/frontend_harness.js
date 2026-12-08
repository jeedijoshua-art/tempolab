(function () {
// Controlled DOM geometry and independent media/context clocks for regression tests.
const elements = new Map(), timers = new Set(), scheduled = [];
const noop = ()=>{};
const painter = new Proxy({}, {get:()=>noop,set:()=>true});
const window = {devicePixelRatio:3,addEventListener:noop};
const document = {
  addEventListener:noop,querySelectorAll:()=>[], createElement:()=>({}),
  getElementById(id){
    if(!elements.has(id)) elements.set(id,{
      style:{},dataset:{},value:'0',currentTime:0,duration:60,playbackRate:1,readyState:4,
      paused:true,classList:{toggle:noop},addEventListener:noop,replaceChildren:noop,
      getBoundingClientRect:()=>({width:700,height:id==='graph'?125:190,left:0}),
      getContext:()=>painter
    });
    return elements.get(id);
  }
};
class ResizeObserver{observe(){}}
function setInterval(fn){timers.add(fn);return fn;}
function clearInterval(fn){timers.delete(fn);}
function check(ok, msg){if(!ok)throw Error(msg);}
function Option(){}
// PRODUCTION CODE
const clock = {
  state:'running',currentTime:10,destination:{},
  createPeriodicWave:noop,
  createOscillator(){
    const osc={setPeriodicWave:noop,frequency:{},connect:node=>node,disconnect:noop,stop:noop,
      start(t){scheduled.push(t);}};
    return osc;
  },
  createGain(){return {gain:{setValueAtTime:noop,linearRampToValueAtTime:noop,exponentialRampToValueAtTime:noop},connect:noop,disconnect:noop};}
};
result={metadata:{duration:60},beats:Array.from({length:119},(_,i)=>(i+1)*.5),
  downbeats:[2,4],bpm:120,first_beat:.5,time_signature:'4/4',bpm_unit:'quarter note',
  stability:'Stable',waveform:[.2,.3],waveform_peaks:[[-.2,.1],[-.1,.3]],tempo_map:[]};
$('zoom').value=1;$('pan').value=0;
restore();
for(let i=0;i<200;i++){draw();graph();position();}
check($('wave').height===380 && $('graph').height===250,'canvas allocation grew');
$('zoom').value=4;$('pan').value=.5;
$('wave').onclick({clientX:350});
check(audio.currentTime===30,'zoomed click-to-seek');
clicks.context=clock;clicks.master={gain:{}};
audio.currentTime=0;audio.paused=false;$('metronome').checked=true;
clicks.restart();
for(let i=0;i<=2400;i++){
  audio.currentTime=i*.025;clock.currentTime=10+i*.025;
  for(const fn of timers)fn();
}
check(scheduled.length===119,'duplicate or missing beat');
const error=Math.max(...scheduled.map((t,i)=>Math.abs(t-10-result.beats[i])));
check(error<1e-9,'scheduler accumulated drift');
for(let i=0;i<100;i++){
  clicks.stop();check(!timers.size && !clicks.nodes.size,'stale schedule');
  audio.currentTime=i%2?10.46:2.48;clicks.restart();clicks.restart();
  check(timers.size===1,'duplicate timer');
}
$('double').onclick();check(clicks.events[1]-clicks.events[0]===.25,'double tempo');
$('half').onclick();check(clicks.events[1]-clicks.events[0]===.5,'half tempo');
setOffset(.123);check(clicks.events[0]===.123,'offset');
$('restore').onclick();check(clicks.events===result.beats,'restore');
// Exercise identical production scheduling with known timestamps at four durations.
for (const seconds of [30,180,300,600]) {
  clicks.stop(); scheduled.length=0;
  clicks.events=Array.from({length:Math.floor(seconds/.497)},(_,i)=>.103+i*.497);
  clicks.accents=new Set(clicks.events.filter((_,i)=>i%4===0));
  clock.currentTime=20;audio.currentTime=0;clicks.restart();
  for(let t=0;t<=seconds;t+=.018+.014*(1+Math.sin(t*7))){
    clock.currentTime=20+t;audio.currentTime=t;
    for(const fn of timers)fn();
  }
  check(scheduled.length===clicks.events.length,'long transport count '+seconds);
  for(let i=0;i<scheduled.length;i++)check(Math.abs(scheduled[i]-20-clicks.events[i])<1e-9,'long transport phase '+seconds);
}
let smoothed;
clicks.master.gain.setTargetAtTime=value=>{smoothed=value;};
$('metrovolume').value=18;gainChanged();check(Math.abs(smoothed-7.943282347)<1e-8,'boost');
$('mute').checked=true;gainChanged();check(smoothed===0,'mute');
$('mute').checked=false;$('unity').onclick();check(smoothed===1,'unity');
audio.paused=true;$('mode').value='manual';rebuild();selectedBeat=1;
audio.currentTime=1.02;$('movebeat').onclick();
check(Math.abs(clicks.events[1]-1.02)<1e-10 && result.beats[1]===1,'manual correction');
clicks.stop();
})();
