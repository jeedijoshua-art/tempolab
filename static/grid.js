// All grid times are seconds from the beginning of the original recording.
function lowerBound(values, time) {
  let lo = 0, hi = values.length;
  while (lo < hi) {
    const mid = (lo + hi) >>> 1;
    if (values[mid] < time) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}

const clickPresets = {
  classic: [1030, .030, [1, .16]],
  woodblock: [690, .047, [.8, .35, .12]],
  cowbell: [550, .065, [.55, .1, .55, .22]],
  soft: [730, .042, [1]],
  sharp: [1640, .021, [.85, .32, .16]]
};
const linearGain = db => Math.pow(10, db / 20);

class ClickTrack {
  constructor(media, enabled, volume) {
    this.media = media;
    this.enabled = enabled;
    this.volume = volume;
    this.events = [];
    this.waves = new Map();
    this.preset = 'classic';
    this.accentDb = 3;
    this.muted = false;
    this.nodes = new Set();
  }
  async activate() {
    if (!this.context) {
      const context = this.context = new (window.AudioContext || window.webkitAudioContext)();
      // Route both signals through the same output while keeping media streamed.
      this.source = context.createMediaElementSource(this.media);
      // Instantaneous soft knee on the shared mix. Scale before shaping so
      // the curve represents inputs above unity without adding lookahead.
      const mix = context.createGain();
      mix.gain.value = .25;
      const limiter = context.createWaveShaper();
      limiter.curve = Float32Array.from({length:4097}, (_, i) => {
        const x = (i / 2048 - 1) * 4, a = Math.abs(x);
        return Math.sign(x) * (a <= .75 ? a : .75 + .23*Math.tanh((a-.75)/.23));
      });
      mix.connect(limiter).connect(context.destination);
      this.source.connect(mix);
      this.master = context.createGain();
      this.meter = context.createAnalyser();
      this.meter.fftSize = 2048;
      this.samples = new Float32Array(this.meter.fftSize);
      this.master.connect(this.meter).connect(mix);
      this.updateGain();
      context.onstatechange = () => this.restart();
    }
    if (this.context.state !== 'running') await this.context.resume();
  }
  updateGain() {
    if (!this.master) return;
    const t = this.context.currentTime;
    this.master.gain.setTargetAtTime(this.muted ? 0 : linearGain(+this.volume.value), t, .012);
  }
  peak() {
    if (!this.meter) return 0;
    this.meter.getFloatTimeDomainData(this.samples);
    let peak = 0;
    for (const sample of this.samples) peak = Math.max(peak, Math.abs(sample));
    return peak;
  }
  stop() {
    clearInterval(this.timer);
    for (const osc of this.nodes) {
      osc.disconnect();
      osc.stop();
    }
    this.nodes.clear();
  }
  click(time, start) {
    const c = this.context;
    const osc = c.createOscillator(), gain = c.createGain();
    const [hz, length, harmonics] = clickPresets[this.preset];
    const accent = this.accents.has(time);
    osc.frequency.value = hz * (accent ? 1.43 : 1);
    if (!this.waves.has(this.preset)) {
      const imag = Float32Array.from([0,...harmonics]);
      this.waves.set(this.preset, c.createPeriodicWave(new Float32Array(imag.length), imag));
    }
    osc.setPeriodicWave(this.waves.get(this.preset));
    gain.gain.setValueAtTime(0, start);
    gain.gain.linearRampToValueAtTime(.18 * linearGain(accent ? this.accentDb : 0), start + .0007);
    gain.gain.exponentialRampToValueAtTime(.001, start + length);
    osc.connect(gain).connect(this.master);
    this.nodes.add(osc);
    osc.onended = () => { osc.disconnect(); gain.disconnect(); this.nodes.delete(osc); };
    osc.start(start);
    osc.stop(start + length + .001);
  }
  restart() {
    this.stop();
    const a = this.media, c = this.context;
    if (!this.enabled.checked || !c || c.state !== 'running' || a.paused || a.seeking || a.ended || a.readyState < 3) return;
    let index = lowerBound(this.events, a.currentTime);
    let anchor = c.currentTime - a.currentTime / a.playbackRate;
    const schedule = () => {
      const position = a.currentTime, now = c.currentTime;
      const residual = now - position / a.playbackRate - anchor;
      anchor += Math.abs(residual) > .030 ? residual : residual * .12;
      if (this.onPeak) this.onPeak(this.peak());
      while (index < this.events.length) {
        const delta = (this.events[index] - position) / a.playbackRate;
        if (delta > .09) break;
        const time = this.events[index++];
        if (delta < -.008) continue;
        const start = Math.max(now, anchor + time / a.playbackRate);
        this.click(time, start);
      }
    };
    schedule();
    this.timer = setInterval(schedule, 25);
  }
}
