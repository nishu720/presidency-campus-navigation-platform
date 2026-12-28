import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Mic,
  MicOff,
  Pause,
  Play,
  RefreshCw,
  RotateCcw,
  SlidersHorizontal,
  Square,
  Volume2,
  VolumeX,
} from "lucide-react";
import { LANGUAGES, UI_TEXT } from "../i18n/translations";
import {
  isSpeechRecognitionAvailable,
  RECOGNITION_LOCALES,
  SpeechRecognitionController,
} from "../services/voice/speechRecognitionService";
import {
  type BrowserVoiceOption,
  getVoicesForLanguage,
  MultilingualTtsController,
  type TtsPlaybackState,
} from "../services/voice/ttsService";
import type { LanguageCode } from "../types/campus";

interface VoiceAssistantWidgetProps {
  language: LanguageCode;
  englishOnly?: boolean;
  onLanguageChange: (lang: LanguageCode) => void;
  onTranscript: (text: string) => void;
  lastSpokenText: string;
  spokenLanguage?: LanguageCode;
  processing?: boolean;
  speakerEnabled: boolean;
  onToggleSpeaker: () => void;
}

export const VoiceAssistantWidget: React.FC<VoiceAssistantWidgetProps> = ({
  language,
  englishOnly = false,
  onLanguageChange,
  onTranscript,
  lastSpokenText,
  spokenLanguage,
  processing = false,
  speakerEnabled,
  onToggleSpeaker,
}) => {
  const activeLang: LanguageCode = englishOnly ? "en" : language;
  const [listening, setListening] = useState(false);
  const [playbackState, setPlaybackState] = useState<TtsPlaybackState>("idle");
  const [recognizedText, setRecognizedText] = useState("");
  const [statusNote, setStatusNote] = useState<string | null>(null);
  const [canRetryMic, setCanRetryMic] = useState(false);
  const [speechRate, setSpeechRate] = useState<number>(1.0);
  const [preferredVoiceURI, setPreferredVoiceURI] = useState<string>("auto");
  const [browserVoices, setBrowserVoices] = useState<BrowserVoiceOption[]>([]);
  const [showVoiceSettings, setShowVoiceSettings] = useState(false);

  const recCtrlRef = useRef<SpeechRecognitionController>(new SpeechRecognitionController());
  const ttsCtrlRef = useRef<MultilingualTtsController>(new MultilingualTtsController());
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const animRef = useRef<number>(0);

  const ui = UI_TEXT[activeLang];
  const langMeta = useMemo(() => LANGUAGES.find((l) => l.code === activeLang) || LANGUAGES[0], [activeLang]);
  const recognitionLocale = RECOGNITION_LOCALES[activeLang];
  const speechRecSupported = isSpeechRecognitionAvailable();

  const stopSpeaking = () => {
    ttsCtrlRef.current.stop(true);
    setPlaybackState("idle");
  };

  const speakText = (text: string, targetLang: LanguageCode = activeLang) => {
    if (!text.trim() || !speakerEnabled) return;
    ttsCtrlRef.current.speak(text, {
      lang: englishOnly ? "en" : targetLang,
      rate: speechRate,
      preferredVoiceURI,
      onStateChange: setPlaybackState,
      onStatus: setStatusNote,
    });
  };

  // Subscribe to async browser voice loading (`voiceschanged`) per language
  useEffect(() => {
    const syncVoices = () => setBrowserVoices(getVoicesForLanguage(activeLang));
    syncVoices();
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.addEventListener("voiceschanged", syncVoices);
      return () => window.speechSynthesis.removeEventListener("voiceschanged", syncVoices);
    }
  }, [activeLang]);

  // Strict Language-Switch Isolation: stop ongoing playback & recognition immediately
  useEffect(() => {
    recCtrlRef.current.abort();
    ttsCtrlRef.current.stop(true);
    setListening(false);
    setPlaybackState("idle");
    setRecognizedText("");
    setStatusNote(null);
    setCanRetryMic(false);
    setPreferredVoiceURI("auto");
  }, [activeLang]);

  // Auto-speak ONLY when `lastSpokenText` updates and matches the active UI language
  useEffect(() => {
    const effectiveLang = spokenLanguage || activeLang;
    if (lastSpokenText && speakerEnabled && effectiveLang === activeLang) {
      speakText(lastSpokenText, activeLang);
    }
  }, [lastSpokenText, spokenLanguage]);

  // Stop audio and mic safely on unmount
  useEffect(() => {
    return () => {
      recCtrlRef.current.abort();
      ttsCtrlRef.current.stop(false);
      cancelAnimationFrame(animRef.current);
    };
  }, []);

  // Waveform visualization for Listening / Speaking / Processing states
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    let phase = 0;
    const speakingNow = playbackState === "speaking";
    const draw = () => {
      const w = canvas.width;
      const h = canvas.height;
      ctx.clearRect(0, 0, w, h);
      const bars = 26;
      const bw = w / bars;
      for (let i = 0; i < bars; i++) {
        const amp = listening
          ? 0.35 + 0.65 * Math.abs(Math.sin(phase * 0.16 + i * 0.55))
          : speakingNow
          ? 0.28 + 0.58 * Math.abs(Math.cos(phase * 0.14 + i * 0.48))
          : processing
          ? 0.22 + 0.32 * Math.abs(Math.sin(phase * 0.08 + i * 0.3))
          : 0.12;
        const bh = Math.max(4, amp * (h - 6));
        ctx.fillStyle = listening ? "#d97706" : speakingNow ? "#0c1f3f" : processing ? "#0284c7" : "#cbd5e1";
        ctx.beginPath();
        ctx.roundRect(i * bw + 2, (h - bh) / 2, Math.max(3, bw - 4), bh, 3);
        ctx.fill();
      }
      phase += 1;
      animRef.current = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(animRef.current);
  }, [listening, playbackState, processing]);

  const startRecognition = () => {
    stopSpeaking();
    setStatusNote(null);
    setCanRetryMic(false);
    recCtrlRef.current.start(activeLang, {
      onStart: () => {
        setListening(true);
        setRecognizedText("");
      },
      onInterim: (interimText) => setRecognizedText(interimText),
      onFinal: (normalizedText) => {
        setListening(false);
        setRecognizedText(normalizedText);
        onTranscript(normalizedText);
      },
      onError: (_kind, message) => {
        setListening(false);
        setStatusNote(message);
        setCanRetryMic(true);
      },
      onEnd: () => setListening(false),
    });
  };

  const toggleMic = () => {
    if (listening) {
      recCtrlRef.current.stop();
      setListening(false);
      return;
    }
    startRecognition();
  };

  const statusText = listening
    ? ui.listening
    : processing
    ? ui.processing
    : playbackState === "speaking"
    ? ui.speaking
    : playbackState === "paused"
    ? ui.paused
    : recognizedText
    ? `“${recognizedText}”`
    : ui.tapToSpeak;

  const canRepeat = Boolean(lastSpokenText && (!spokenLanguage || spokenLanguage === activeLang));

  return (
    <div className="bg-white border border-slate-200 rounded-2xl p-3.5 shadow-sm space-y-3">
      {/* Header + Language Selector + Settings Toggle */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs font-extrabold uppercase tracking-wider text-[#0c1f3f] flex items-center gap-1.5">
          <Volume2 className="w-4 h-4 text-amber-600 shrink-0" />
          <span>{ui.voiceAssistant}</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span
            title="Active Speech Recognition Locale"
            className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200 text-slate-600"
          >
            {recognitionLocale}
          </span>
          <button
            type="button"
            aria-label="Voice Settings"
            onClick={() => setShowVoiceSettings((v) => !v)}
            className={`p-1.5 rounded-lg border text-xs transition ${
              showVoiceSettings
                ? "bg-[#0c1f3f] text-white border-[#0c1f3f]"
                : "bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100"
            }`}
            title="Speed & Voice Settings"
          >
            <SlidersHorizontal className="w-3.5 h-3.5" />
          </button>
          {!englishOnly && (
            <select
              aria-label="Voice Assistant Language"
              value={activeLang}
              onChange={(e) => onLanguageChange(e.target.value as LanguageCode)}
              className="text-xs font-bold border border-slate-300 rounded-lg px-2 py-1 bg-slate-50 text-[#0c1f3f]"
            >
              {LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.native} ({l.name})
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      {/* Mic Button + Animated Waveform + Status */}
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={toggleMic}
          className={`w-12 h-12 rounded-full flex items-center justify-center shrink-0 transition shadow ${
            listening
              ? "bg-amber-500 text-white voice-listening-ring"
              : "bg-[#0c1f3f] hover:bg-[#16325c] text-white"
          }`}
          title={listening ? ui.listening : ui.tapToSpeak}
          aria-label={listening ? ui.listening : ui.tapToSpeak}
        >
          {listening ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
        </button>

        <div className="flex-1 min-w-0">
          <canvas ref={canvasRef} width={220} height={32} className="w-full h-8 rounded-lg bg-slate-50" />
          <div className="flex items-center justify-between gap-2 mt-1">
            <p className="text-[11px] font-semibold text-slate-700 truncate">{statusText}</p>
            <span className="text-[10px] font-bold text-slate-400 shrink-0">
              {speechRecSupported ? (browserVoices.length > 0 ? `${browserVoices.length} voice(s)` : "Cloud TTS") : "Text/Cloud"}
            </span>
          </div>
        </div>
      </div>

      {/* Primary Audio Controls: Voice On/Off, Pause/Resume, Stop, Repeat */}
      <div className="grid grid-cols-4 gap-1.5 text-[11px]">
        <button
          type="button"
          onClick={onToggleSpeaker}
          className={`inline-flex items-center justify-center gap-1 py-2 px-1 rounded-lg font-bold border transition ${
            speakerEnabled
              ? "bg-emerald-50 border-emerald-200 text-emerald-800"
              : "bg-slate-50 border-slate-200 text-slate-600"
          }`}
        >
          {speakerEnabled ? <Volume2 className="w-3.5 h-3.5 shrink-0" /> : <VolumeX className="w-3.5 h-3.5 shrink-0" />}
          <span className="truncate">{ui.speak}</span>
        </button>

        <button
          type="button"
          onClick={() => (playbackState === "paused" ? ttsCtrlRef.current.resume() : ttsCtrlRef.current.pause())}
          disabled={playbackState === "idle"}
          className="inline-flex items-center justify-center gap-1 py-2 px-1 rounded-lg font-bold border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100 disabled:opacity-40"
        >
          {playbackState === "paused" ? <Play className="w-3 h-3 shrink-0" /> : <Pause className="w-3 h-3 shrink-0" />}
          <span className="truncate">{playbackState === "paused" ? ui.resume : ui.pause}</span>
        </button>

        <button
          type="button"
          onClick={stopSpeaking}
          disabled={playbackState === "idle"}
          className="inline-flex items-center justify-center gap-1 py-2 px-1 rounded-lg font-bold border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100 disabled:opacity-40"
        >
          <Square className="w-3 h-3 shrink-0" />
          <span className="truncate">{ui.stopSpeaking}</span>
        </button>

        <button
          type="button"
          onClick={() => canRepeat && speakText(lastSpokenText, activeLang)}
          disabled={!canRepeat}
          className="inline-flex items-center justify-center gap-1 py-2 px-1 rounded-lg font-bold border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100 disabled:opacity-40"
        >
          <RotateCcw className="w-3.5 h-3.5 shrink-0" />
          <span className="truncate">{ui.repeat}</span>
        </button>
      </div>

      {/* Expandable Voice & Speed Configuration */}
      {showVoiceSettings && (
        <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200 space-y-2 text-[11px]">
          <div className="flex items-center justify-between gap-2">
            <label className="font-bold text-slate-700">{ui.speedLabel}</label>
            <div className="flex items-center gap-1">
              {[0.85, 1.0, 1.15].map((r) => (
                <button
                  key={r}
                  type="button"
                  onClick={() => setSpeechRate(r)}
                  className={`px-2 py-0.5 rounded font-bold border transition ${
                    speechRate === r
                      ? "bg-[#0c1f3f] text-white border-[#0c1f3f]"
                      : "bg-white text-slate-700 border-slate-200 hover:bg-slate-100"
                  }`}
                >
                  {r}x
                </button>
              ))}
            </div>
          </div>

          <div className="flex items-center justify-between gap-2">
            <label className="font-bold text-slate-700 shrink-0">{ui.voiceLabel}</label>
            <select
              aria-label={ui.voiceLabel}
              value={preferredVoiceURI}
              onChange={(e) => setPreferredVoiceURI(e.target.value)}
              className="flex-1 min-w-0 border border-slate-300 rounded-lg px-2 py-1 bg-white text-[#0c1f3f] font-semibold"
            >
              <option value="auto">{ui.autoVoice}</option>
              <option value="cloud-gtts">{ui.cloudVoice}</option>
              {browserVoices.map((v) => (
                <option key={v.voiceURI} value={v.voiceURI}>
                  {v.name} ({v.lang})
                </option>
              ))}
            </select>
          </div>
        </div>
      )}

      {/* 6-Language Quick Voice Sample Trigger */}
      <div className="flex items-center justify-between gap-2 pt-1.5 border-t border-slate-100">
        <span className="text-[11px] text-slate-500 truncate">{langMeta.native}:</span>
        <button
          type="button"
          onClick={() => {
            setRecognizedText(langMeta.sample_prompt);
            onTranscript(langMeta.sample_prompt);
          }}
          className="text-[11px] font-bold text-[#0c1f3f] bg-amber-50 hover:bg-amber-100 border border-amber-200 px-2.5 py-1 rounded-full truncate max-w-[78%]"
        >
          🎙️ {langMeta.sample_prompt}
        </button>
      </div>

      {/* Clear Error Feedback + Retry Button */}
      {statusNote && (
        <div className="flex items-center justify-between gap-2 text-[11px] text-amber-900 bg-amber-50 border border-amber-200 rounded-xl px-2.5 py-2">
          <span className="flex-1 leading-snug">{statusNote}</span>
          {canRetryMic && (
            <button
              type="button"
              onClick={startRecognition}
              className="shrink-0 inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-[#0c1f3f] text-white font-bold"
            >
              <RefreshCw className="w-3 h-3" /> {ui.retry}
            </button>
          )}
        </div>
      )}
    </div>
  );
};
