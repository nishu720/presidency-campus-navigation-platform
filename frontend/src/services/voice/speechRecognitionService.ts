import type { LanguageCode } from "../../types/campus";

export const RECOGNITION_LOCALES: Record<LanguageCode, string> = {
  en: "en-IN",
  kn: "kn-IN",
  hi: "hi-IN",
  ta: "ta-IN",
  te: "te-IN",
  ml: "ml-IN",
};

const TARGET_SCRIPT_REGEX: Partial<Record<LanguageCode, RegExp>> = {
  kn: /[\u0C80-\u0CFF]/,
  hi: /[\u0900-\u097F]/,
  ta: /[\u0B80-\u0BFF]/,
  te: /[\u0C00-\u0C7F]/,
  ml: /[\u0D00-\u0D7F]/,
};

const ASR_REPLACEMENTS: [RegExp, string][] = [
  [/\b(?:de\s+block|deblock|deepak\s+block|dee\s+block|d\s*[-]\s*block)\b/gi, "D Block"],
  [/\b(?:l\s*[-]\s*block|el\s+block|hell\s+block|lblock|yell\s+block)\b/gi, "L Block"],
  [/\b(?:h\s+r\s+plaza|hr\s+plaza|h\.r\.?\s*block|h\s+r\s+block)\b/gi, "HR Block"],
  [/\b(?:fountain\s+circle|water\s+fountain)\b/gi, "Fountain"],
  [/\b(?:medical\s+cent(?:er|re)|campus\s+clinic|health\s+cent(?:er|re))\b/gi, "Medical Room"],
  [/\b(?:student\s+(?:two|2)\s*wheeler(?:\s+parking)?|bike\s+parking)\b/gi, "Student 2-Wheeler Parking"],
  [/\b(?:admissions?\s+(?:office|block|cell)|admission\s+centre)\b/gi, "Admission Block"],
  [/\b(?:central\s+library|librari|krc)\b/gi, "Library"],
];

export type SpeechErrorKind =
  | "unsupported"
  | "permission-denied"
  | "no-speech"
  | "no-microphone"
  | "language-unsupported"
  | "network"
  | "aborted"
  | "unknown";

export interface RecognitionCallbacks {
  onStart: () => void;
  onInterim: (text: string) => void;
  onFinal: (normalizedText: string, rawText: string, confidence: number) => void;
  onError: (kind: SpeechErrorKind, message: string) => void;
  onEnd: () => void;
}

export function isSpeechRecognitionAvailable(): boolean {
  if (typeof window === "undefined") return false;
  return Boolean((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition);
}

export function normalizeCampusTranscript(rawText: string): string {
  let out = rawText.replace(/\s+/g, " ").trim();
  for (const [pat, repl] of ASR_REPLACEMENTS) {
    out = out.replace(pat, repl);
  }
  return out.trim();
}

function selectBestAlternative(result: any, lang: LanguageCode): { transcript: string; confidence: number } {
  const targetRx = TARGET_SCRIPT_REGEX[lang];
  let bestTranscript = result?.[0]?.transcript || "";
  let bestConf = typeof result?.[0]?.confidence === "number" ? result[0].confidence : 0.85;

  if (!targetRx || !result || result.length <= 1) {
    return { transcript: bestTranscript, confidence: bestConf };
  }

  // Prefer alternatives matching the selected Indic script when confidence is reasonable
  for (let i = 0; i < result.length; i++) {
    const cand = result[i]?.transcript || "";
    const conf = typeof result[i]?.confidence === "number" ? result[i].confidence : 0.7;
    if (targetRx.test(cand) && conf >= 0.35) {
      return { transcript: cand, confidence: conf };
    }
  }
  return { transcript: bestTranscript, confidence: bestConf };
}

function classifyRecognitionError(errCode: string, lang: LanguageCode): { kind: SpeechErrorKind; message: string } {
  const locale = RECOGNITION_LOCALES[lang];
  switch (errCode) {
    case "not-allowed":
    case "service-not-allowed":
      return {
        kind: "permission-denied",
        message: "Microphone permission was denied. Allow mic access in browser settings or type below.",
      };
    case "no-speech":
      return {
        kind: "no-speech",
        message: "No speech detected. Speak clearly near the microphone and tap Retry, or use text input.",
      };
    case "audio-capture":
      return {
        kind: "no-microphone",
        message: "No active microphone detected on this device. Connect a mic or type your query in chat.",
      };
    case "language-not-supported":
      return {
        kind: "language-unsupported",
        message: `Browser speech recognition does not support ${locale} here. Use the sample button or type below.`,
      };
    case "network":
      return {
        kind: "network",
        message: "Speech recognition service network interrupted. Retry or type your question in chat.",
      };
    case "aborted":
      return { kind: "aborted", message: "" };
    default:
      return {
        kind: "unknown",
        message: `Voice input paused (${errCode || "unavailable"}). You can retry or type in the assistant.`,
      };
  }
}

export class SpeechRecognitionController {
  private activeRec: any = null;
  private sessionSeq = 0;

  abort() {
    this.sessionSeq += 1;
    if (this.activeRec) {
      try {
        this.activeRec.onresult = null;
        this.activeRec.onerror = null;
        this.activeRec.onend = null;
        this.activeRec.abort();
      } catch {
        // ignore abort errors
      }
      this.activeRec = null;
    }
  }

  stop() {
    if (this.activeRec) {
      try {
        this.activeRec.stop();
      } catch {
        this.abort();
      }
    }
  }

  start(lang: LanguageCode, callbacks: RecognitionCallbacks): boolean {
    this.abort();
    if (!isSpeechRecognitionAvailable()) {
      callbacks.onError(
        "unsupported",
        `Browser Speech Recognition is unavailable for ${RECOGNITION_LOCALES[lang]}. Type your question or tap the sample prompt.`
      );
      return false;
    }

    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    const rec = new SpeechRec();
    const mySeq = this.sessionSeq;

    // Lock strict recognition locale to the user-selected language
    rec.lang = RECOGNITION_LOCALES[lang];
    rec.continuous = false;
    rec.interimResults = true;
    rec.maxAlternatives = 3;
    this.activeRec = rec;

    rec.onstart = () => {
      if (this.sessionSeq !== mySeq) return;
      callbacks.onStart();
    };

    rec.onresult = (evt: any) => {
      if (this.sessionSeq !== mySeq) return;
      let interim = "";
      let finalRaw = "";
      let finalConf = 0.85;
      let hasFinal = false;

      for (let i = 0; i < evt.results.length; i++) {
        const res = evt.results[i];
        const chosen = selectBestAlternative(res, lang);
        if (res.isFinal) {
          finalRaw += (finalRaw ? " " : "") + chosen.transcript;
          finalConf = chosen.confidence;
          hasFinal = true;
        } else {
          interim += chosen.transcript;
        }
      }

      if (interim.trim()) {
        callbacks.onInterim(interim.trim());
      }
      if (hasFinal && finalRaw.trim()) {
        const normalized = normalizeCampusTranscript(finalRaw);
        this.activeRec = null;
        callbacks.onFinal(normalized, finalRaw.trim(), finalConf);
      }
    };

    rec.onerror = (evt: any) => {
      if (this.sessionSeq !== mySeq) return;
      const errCode = evt?.error || "unknown";
      this.activeRec = null;
      const info = classifyRecognitionError(errCode, lang);
      if (info.kind !== "aborted") {
        callbacks.onError(info.kind, info.message);
      }
    };

    rec.onend = () => {
      if (this.sessionSeq !== mySeq) return;
      this.activeRec = null;
      callbacks.onEnd();
    };

    try {
      rec.start();
      return true;
    } catch {
      this.activeRec = null;
      callbacks.onError("unknown", "Unable to activate microphone right now. Please try again.");
      return false;
    }
  }
}
