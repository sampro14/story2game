// Audio director: ambience per scene, music per mood, SFX per tag, voice per line.
// Ambience and music duck while a voice line plays. Missing files are skipped
// silently, so a game without audio assets still plays.

const FADE_MS = 700;
const ONE_SHOT_MUSIC = new Set(["sting_reveal"]);

export class AudioDirector {
  constructor(manifest, baseUrl) {
    this.baseUrl = baseUrl;
    this.files = {};
    for (const a of manifest?.audio ?? []) this.files[a.id] = a.file;
    this.voices = Object.fromEntries((manifest?.voice ?? []).map((v) => [v.line_id, v.file]));
    this.muted = false;
    this.ambience = null;
    this.music = null;
    this.musicId = null;
    this.level = { ambience: 0.35, music: 0.45, sfx: 0.8, voice: 1, duck: 0.15 };
  }

  url(id) {
    const file = this.files[id];
    return file ? new URL(file, this.baseUrl).href : null;
  }

  make(src, loop, volume) {
    const audio = new Audio(src);
    audio.loop = loop;
    audio.volume = this.muted ? 0 : volume;
    audio.dataset.base = String(volume);
    audio.play().catch(() => {}); // autoplay may be blocked until the first tap
    return audio;
  }

  fade(audio, to, ms = FADE_MS, then) {
    if (!audio) return then?.();
    const from = audio.volume;
    const start = performance.now();
    const step = (now) => {
      // A frame timestamp can be slightly older than `start`, so clamp both ends.
      const k = Math.max(0, Math.min(1, (now - start) / ms));
      audio.volume = this.muted ? 0 : from + (to - from) * k;
      if (k < 1) requestAnimationFrame(step);
      else then?.();
    };
    requestAnimationFrame(step);
  }

  stop(audio) {
    this.fade(audio, 0, FADE_MS, () => audio?.pause());
  }

  scene(scene) {
    const src = scene.ambience ? this.url(scene.ambience) : null;
    if (this.ambience?.src === src) return;
    this.stop(this.ambience);
    this.ambience = src ? this.make(src, true, 0) : null;
    this.fade(this.ambience, this.level.ambience);
  }

  setMusic(id) {
    if (!id || id === this.musicId) return;
    const src = this.url(`music_${id}`);
    if (!src) return;
    if (ONE_SHOT_MUSIC.has(id)) {
      this.make(src, false, this.level.music);
      return;
    }
    this.stop(this.music);
    this.musicId = id;
    this.music = this.make(src, true, 0);
    this.fade(this.music, this.level.music);
  }

  sfx(id) {
    const src = id ? this.url(`sfx_${id}`) : null;
    if (src) this.make(src, false, this.level.sfx);
  }

  voice(lineId) {
    const file = this.voices[lineId];
    if (!file) return;
    const audio = this.make(new URL(file, this.baseUrl).href, false, this.level.voice);
    for (const bed of [this.ambience, this.music]) this.fade(bed, this.level.duck, 250);
    audio.addEventListener("ended", () => {
      this.fade(this.ambience, this.level.ambience, 400);
      this.fade(this.music, this.level.music, 400);
    });
  }

  beat(beat, lineId) {
    this.setMusic(beat.music);
    this.sfx(beat.sfx);
    this.voice(lineId);
  }

  toggleMute() {
    this.muted = !this.muted;
    for (const a of [this.ambience, this.music]) {
      if (a) a.volume = this.muted ? 0 : Number(a.dataset.base);
    }
    return this.muted;
  }
}
