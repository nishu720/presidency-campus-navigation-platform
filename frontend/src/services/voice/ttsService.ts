import type { LanguageCode } from "../../types/campus";
import { RECOGNITION_LOCALES } from "./speechRecognitionService";

export type TtsPlaybackState = "idle" | "speaking" | "paused";

export interface BrowserVoiceOption {
  voiceURI: string;
  name: string;
  lang: string;
  isNatural: boolean;
}

export interface TtsSpeakOptions {
  lang: LanguageCode;
  rate: number;
  preferredVoiceURI: string; // "auto" | "cloud-gtts" | specific voiceURI
  onStateChange: (state: TtsPlaybackState) => void;
  onStatus: (msg: string | null) => void;
}

function scoreBrowserVoice(v: SpeechSynthesisVoice, targetLocale: string, lang: LanguageCode): number {
  const vLang = (v.lang || "").toLowerCase();
  const target = targetLocale.toLowerCase();
  if (vLang !== target && !vLang.startsWith(`${lang.toLowerCase()}-`) && vLang !== lang.toLowerCase()) {
    return -1;
  }
  let score = vLang === target ? 50 : 25;
  const lowName = (v.name || "").toLowerCase();
  if (lowName.includes("natural") || lowName.includes("neural") || lowName.includes("online")) score += 40;
  if (lowName.includes("google")) score += 30;
  if (!v.localService) score += 10;
  return score;
}

export function getVoicesForLanguage(lang: LanguageCode): BrowserVoiceOption[] {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return [];
  const targetLocale = RECOGNITION_LOCALES[lang];
  const voices = window.speechSynthesis.getVoices() || [];
  return voices
    .map((v) => ({ voice: v, score: scoreBrowserVoice(v, targetLocale, lang) }))
    .filter((item) => item.score >= 0)
    .sort((a, b) => b.score - a.score)
    .map(({ voice }) => ({
      voiceURI: voice.voiceURI,
      name: voice.name,
      lang: voice.lang,
      isNatural: /natural|neural|google|online/i.test(voice.name),
    }));
}

export function cleanSpeechClientText(text: string): string {
  return (text || "")
    .replace(/\*\*/g, "")
    .replace(/[*`#]/g, "")
    .replace(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/gu, " ")
    .replace(/·/g, ", ")
    .replace(/\s+/g, " ")
    .trim();
}

function splitNaturalSentences(text: string): string[] {
  const parts = text
    .split(/(?<=[.!?।])\s+|\n+/)
    .map((s) => s.trim())
    .filter(Boolean);
  return parts.length > 0 ? parts : [text];
}

export class MultilingualTtsController {
  private audioEl: HTMLAudioElement | null = null;
  private objectUrl: string | null = null;
  private sessionToken = 0;
  private activeProvider: "browser" | "cloud" | null = null;
  private activeState: TtsPlaybackState = "idle";
  private lastOnState: ((s: TtsPlaybackState) => void) | null = null;

  stop(notifyIdle = true) {
    this.sessionToken += 1;
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      try {
        window.speechSynthesis.cancel();
      } catch {
        // ignore cancel errors
      }
    }
    if (this.audioEl) {
      try {
        this.audioEl.pause();
        this.audioEl.onended = null;
        this.audioEl.onerror = null;
        this.audioEl.src = "";
      } catch {
        // ignore
      }
      this.audioEl = null;
    }
    if (this.objectUrl) {
      URL.revokeObjectURL(this.objectUrl);
      this.objectUrl = null;
    }
    this.activeProvider = null;
    this.activeState = "idle";
    if (notifyIdle && this.lastOnState) {
      this.lastOnState("idle");
    }
  }

  pause() {
    if (this.activeState !== "speaking") return;
    if (this.activeProvider === "cloud" && this.audioEl) {
      this.audioEl.pause();
      this.activeState = "paused";
      this.lastOnState?.("paused");
    } else if (this.activeProvider === "browser" && typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.pause();
      this.activeState = "paused";
      this.lastOnState?.("paused");
    }
  }

  resume() {
    if (this.activeState !== "paused") return;
    if (this.activeProvider === "cloud" && this.audioEl) {
      this.audioEl.play().catch(() => {});
      this.activeState = "speaking";
      this.lastOnState?.("speaking");
    } else if (this.activeProvider === "browser" && typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.resume();
      this.activeState = "speaking";
      this.lastOnState?.("speaking");
    }
  }

  async speak(rawText: string, options: TtsSpeakOptions): Promise<void> {
    const clean = cleanSpeechClientText(rawText);
    if (!clean) return;

    this.stop(false);
    const myToken = this.sessionToken;
    this.lastOnState = options.onStateChange;
    options.onStatus(null);

    const locale = RECOGNITION_LOCALES[options.lang];
    const synth = typeof window !== "undefined" && "speechSynthesis" in window ? window.speechSynthesis : null;
    const allVoices = synth ? synth.getVoices() : [];
    const rankedOptions = getVoicesForLanguage(options.lang);

    let chosenVoice: SpeechSynthesisVoice | null = null;
    if (options.preferredVoiceURI !== "cloud-gtts" && synth && rankedOptions.length > 0) {
      const targetURI =
        options.preferredVoiceURI === "auto"
          ? rankedOptions[0].voiceURI
          : rankedOptions.find((v) => v.voiceURI === options.preferredVoiceURI)?.voiceURI || rankedOptions[0].voiceURI;
      chosenVoice = allVoices.find((v) => v.voiceURI === targetURI) || null;
    }

    // For Indian languages, prefer high-quality Cloud gTTS unless user chose a Natural/explicit browser voice
    const bestOptionMeta = rankedOptions[0];
    const shouldPreferCloudForIndic =
      options.preferredVoiceURI === "cloud-gtts" ||
      (options.preferredVoiceURI === "auto" &&
        options.lang !== "en" &&
        (!bestOptionMeta || !bestOptionMeta.isNatural));

    if (shouldPreferCloudForIndic) {
      const playedCloud = await this.playBackendGtts(clean, options, myToken);
      if (playedCloud || this.sessionToken !== myToken) return;
      // Fallback to browser voice if cloud gTTS unavailable (e.g., offline)
    }

    if (synth && chosenVoice) {
      this.playBrowserChunks(clean, locale, chosenVoice, options, myToken);
      return;
    }

    const playedCloud = await this.playBackendGtts(clean, options, myToken);
    if (!playedCloud && this.sessionToken === myToken) {
      options.onStateChange("idle");
      options.onStatus(`No ${options.lang.toUpperCase()} speech voice available offline; translated captions remain active.`);
    }
  }

  private playBrowserChunks(
    cleanText: string,
    locale: string,
    voice: SpeechSynthesisVoice,
    options: TtsSpeakOptions,
    myToken: number
  ) {
    const synth = window.speechSynthesis;
    const chunks = splitNaturalSentences(cleanText);
    this.activeProvider = "browser";
    this.activeState = "speaking";
    options.onStateChange("speaking");

    let idx = 0;
    const speakNext = () => {
      if (this.sessionToken !== myToken) return;
      if (idx >= chunks.length) {
        this.activeProvider = null;
        this.activeState = "idle";
        options.onStateChange("idle");
        return;
      }

      const utt = new SpeechSynthesisUtterance(chunks[idx]);
      utt.lang = locale;
      utt.voice = voice;
      utt.rate = Math.max(0.75, Math.min(1.4, options.rate));
      utt.pitch = 1.0;

      utt.onend = () => {
        if (this.sessionToken !== myToken) return;
        idx += 1;
        speakNext();
      };
      utt.onerror = async () => {
        if (this.sessionToken !== myToken) return;
        const ok = await this.playBackendGtts(cleanText, options, myToken);
        if (!ok && this.sessionToken === myToken) {
          this.activeState = "idle";
          options.onStateChange("idle");
          options.onStatus(`Voice synthesis interrupted for ${locale}. Text guidance remains visible.`);
        }
      };
      synth.speak(utt);
    };

    speakNext();
  }

  private async playBackendGtts(cleanText: string, options: TtsSpeakOptions, myToken: number): Promise<boolean> {
    try {
      const slowFlag = options.rate <= 0.86 ? "true" : "false";
      const url = `/api/chatbot/tts?lang=${encodeURIComponent(options.lang)}&text=${encodeURIComponent(
        cleanText.slice(0, 880)
      )}&slow=${slowFlag}`;
      const resp = await fetch(url);
      if (!resp.ok || this.sessionToken !== myToken) return false;

      const blob = await resp.blob();
      if (this.sessionToken !== myToken) return false;

      const objUrl = URL.createObjectURL(blob);
      const audio = new Audio(objUrl);
      audio.playbackRate = Math.max(0.75, Math.min(1.35, options.rate));

      this.objectUrl = objUrl;
      this.audioEl = audio;
      this.activeProvider = "cloud";
      this.activeState = "speaking";
      options.onStateChange("speaking");

      audio.onended = () => {
        if (this.sessionToken !== myToken) return;
        this.stop(true);
      };
      audio.onerror = () => {
        if (this.sessionToken !== myToken) return;
        this.stop(true);
        options.onStatus("Audio playback blocked by browser autoplay policy. Tap Repeat to play.");
      };

      await audio.play();
      return true;
    } catch {
      return false;
    }
  }
}
