class SoundEffectsManager {
  private ctx: AudioContext | null = null;
  private muted = false;

  constructor() {
    try {
      this.muted = localStorage.getItem('starlight_dollhouse_muted') === '1';
    } catch {
      this.muted = false;
    }
  }

  private getContext(): AudioContext | null {
    if (this.muted || typeof window === 'undefined') return null;
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
      if (!AudioCtx) return null;
      this.ctx = new AudioCtx();
    }
    if (this.ctx.state === 'suspended') {
      void this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  isMuted(): boolean {
    return this.muted;
  }

  setMuted(next: boolean): void {
    this.muted = next;
    try {
      localStorage.setItem('starlight_dollhouse_muted', next ? '1' : '0');
    } catch {
      // ignore
    }
    if (next && typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
  }

  private playTone(
    freq: number,
    duration: number,
    delay = 0,
    type: OscillatorType = 'sine',
    volume = 0.12,
    slideToFreq?: number
  ): void {
    const ctx = this.getContext();
    if (!ctx) return;

    const now = ctx.currentTime + delay;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, now);
    if (slideToFreq) {
      osc.frequency.exponentialRampToValueAtTime(slideToFreq, now + duration);
    }

    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.linearRampToValueAtTime(volume, now + 0.015);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);

    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + duration + 0.02);
  }

  playPop(): void {
    const pitchJitter = 0.94 + Math.random() * 0.12;
    this.playTone(520 * pitchJitter, 0.11, 0, 'triangle', 0.14, 720 * pitchJitter);
  }

  playColorTap(): void {
    this.playTone(660, 0.09, 0, 'sine', 0.1, 880);
  }

  playDollGiggle(): void {
    this.playTone(587.33, 0.1, 0, 'triangle', 0.12, 740);
    this.playTone(783.99, 0.14, 0.09, 'triangle', 0.12, 987.77);
  }

  playMagicSparkle(): void {
    const notes = [523.25, 659.25, 783.99, 1046.5, 1318.5];
    notes.forEach((n, idx) => {
      this.playTone(n, 0.16, idx * 0.055, 'sine', 0.1);
    });
  }

  playCelebration(): void {
    const fanfare = [
      { f: 523.25, d: 0.14, t: 0 },
      { f: 659.25, d: 0.14, t: 0.11 },
      { f: 783.99, d: 0.14, t: 0.22 },
      { f: 1046.5, d: 0.35, t: 0.34 },
      { f: 880.0, d: 0.14, t: 0.54 },
      { f: 1046.5, d: 0.45, t: 0.68 },
    ];
    fanfare.forEach((n) => this.playTone(n.f, n.d, n.t, 'triangle', 0.14));
  }

  playCameraShutter(): void {
    this.playTone(1200, 0.04, 0, 'square', 0.06, 400);
    this.playTone(880, 0.15, 0.08, 'sine', 0.11, 1320);
  }

  speakChinese(text: string): void {
    if (this.muted || typeof window === 'undefined' || !('speechSynthesis' in window)) {
      return;
    }
    try {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = 'zh-CN';
      utter.rate = 0.96;
      utter.pitch = 1.18;
      window.speechSynthesis.speak(utter);
    } catch {
      // Ignore speech synthesis errors on unsupported environments
    }
  }
}

export const soundFX = new SoundEffectsManager();
