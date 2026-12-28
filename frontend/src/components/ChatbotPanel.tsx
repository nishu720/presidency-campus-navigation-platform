import React, { useEffect, useRef, useState } from "react";
import { Bot, Send, Sparkles, Volume2 } from "lucide-react";
import { LANGUAGES, UI_TEXT } from "../i18n/translations";
import { api } from "../services/api";
import type {
  AlgoType,
  ChatbotResponse,
  LanguageCode,
  RouteResponse,
  TimeSlotType,
  WeatherType,
  WeightMode,
} from "../types/campus";

interface ChatMsg {
  id: number;
  sender: "user" | "bot";
  text: string;
  speechText?: string;
  navAction?: { source_id: string; destination_id: string } | null;
}

interface ChatbotPanelProps {
  language: LanguageCode;
  englishOnly?: boolean;
  onLanguageChange: (lang: LanguageCode) => void;
  currentSource: string;
  algo: AlgoType;
  weightMode: WeightMode;
  congestion: number;
  weather: WeatherType;
  timeSlot: TimeSlotType;
  onNavigateFromBot: (src: string, dst: string, nav?: RouteResponse | null) => void;
  onOpenTour: () => void;
  onSimulateWalk: () => void;
  onOpenIndoor: (buildingId: string, roomId?: string, mode?: "auto" | "stairs" | "lift") => void;
  onSpeakReply: (text: string, lang: LanguageCode) => void;
  onBusyChange?: (busy: boolean) => void;
  externalQuery?: { text: string; ts: number } | null;
}

const LOCALIZED_CHIPS: Record<LanguageCode, { label: string; q: string }[]> = {
  en: [
    { label: "S2W → D Block", q: "How can I reach D Block from Student 2-Wheeler Parking?" },
    { label: "Where is Library?", q: "Where is the Central Library?" },
    { label: "Parking Areas", q: "Where are the campus parking areas located?" },
    { label: "Food Points", q: "Where can I find food points?" },
    { label: "Medical Room", q: "Where is the Medical Room?" },
    { label: "Sports", q: "Tell me about sports facilities" },
  ],
  kn: [
    { label: "ಡಿ ಬ್ಲಾಕ್ ದಾರಿ", q: "ನನ್ನನ್ನು ಡಿ ಬ್ಲಾಕ್‌ಗೆ ಕರೆದುಕೊಂಡು ಹೋಗಿ." },
    { label: "ಗ್ರಂಥಾಲಯ ಎಲ್ಲಿದೆ?", q: "ಗ್ರಂಥಾಲಯ ಎಲ್ಲಿದೆ?" },
    { label: "ಪಾರ್ಕಿಂಗ್ ವಲಯಗಳು", q: "ಕ್ಯಾಂಪಸ್ ಪಾರ್ಕಿಂಗ್ ಎಲ್ಲಿದೆ?" },
    { label: "ಆಹಾರ ಕೇಂದ್ರಗಳು", q: "ಫುಡ್ ಪಾಯಿಂಟ್ ಎಲ್ಲಿದೆ?" },
    { label: "ವೈದ್ಯಕೀಯ ಕೊಠಡಿ", q: "ಮೆಡಿಕಲ್ ರೂಮ್ ಎಲ್ಲಿದೆ?" },
    { label: "ಕ್ರೀಡಾ ಸೌಲಭ್ಯಗಳು", q: "ಕ್ರೀಡಾ ಸೌಲಭ್ಯಗಳ ಬಗ್ಗೆ ತಿಳಿಸಿ." },
  ],
  hi: [
    { label: "डी ब्लॉक मार्ग", q: "मुझे डी ब्लॉक तक ले चलिए।" },
    { label: "पुस्तकालय कहाँ है?", q: "लाइब्रेरी कहाँ है?" },
    { label: "पार्किंग क्षेत्र", q: "पार्किंग कहाँ है?" },
    { label: "भोजन केंद्र", q: "फूड पॉइंट कहाँ स्थित है?" },
    { label: "चिकित्सा कक्ष", q: "मेडिकल रूम कहाँ है?" },
    { label: "खेल सुविधाएँ", q: "खेल सुविधाओं की जानकारी दें।" },
  ],
  ta: [
    { label: "டி பிளாக் வழி", q: "என்னை D பிளாக்கிற்கு அழைத்துச் செல்லுங்கள்." },
    { label: "நூலகம் எங்கே?", q: "நூலகம் எங்கே உள்ளது?" },
    { label: "பார்க்கிங்", q: "பார்க்கிங் எங்கே உள்ளது?" },
    { label: "உணவு மையம்", q: "உணவு மையம் எங்கே உள்ளது?" },
    { label: "மருத்துவ அறை", q: "மருத்துவ அறை எங்கே உள்ளது?" },
    { label: "விளையாட்டு", q: "விளையாட்டு வசதிகள் பற்றி சொல்லுங்கள்." },
  ],
  te: [
    { label: "డి బ్లాక్ దారి", q: "నన్ను D బ్లాక్‌కు తీసుకెళ్లండి." },
    { label: "గ్రంథాలయం ఎక్కడ?", q: "లైబ్రరీ ఎక్కడ ఉంది?" },
    { label: "పార్కింగ్", q: "పార్కింగ్ ఎక్కడ ఉంది?" },
    { label: "ఆహార కేంద్రాలు", q: "ఫుడ్ పాయింట్ ఎక్కడ ఉంది?" },
    { label: "వైద్య గది", q: "మెడికల్ రూమ్ ఎక్కడ ఉంది?" },
    { label: "క్రీడా సౌకర్యాలు", q: "క్రీడా సౌకర్యాల గురించి చెప్పండి." },
  ],
  ml: [
    { label: "ഡി ബ്ലോക്ക് വഴി", q: "എന്നെ D ബ്ലോക്കിലേക്ക് കൊണ്ടുപോകൂ." },
    { label: "ലൈബ്രറി എവിടെ?", q: "ലൈബ്രറി എവിടെയാണ്?" },
    { label: "പാർക്കിംഗ്", q: "പാർക്കിംഗ് എവിടെയാണ്?" },
    { label: "ഭക്ഷണ കേന്ദ്രം", q: "ഫുഡ് പോയിന്റ് എവിടെയാണ്?" },
    { label: "മെഡിക്കൽ റൂം", q: "മെഡിക്കൽ റൂം എവിടെയാണ്?" },
    { label: "കായിക സൗകര്യങ്ങൾ", q: "കായിക സൗകര്യങ്ങളെക്കുറിച്ച് പറയൂ." },
  ],
};

export const ChatbotPanel: React.FC<ChatbotPanelProps> = ({
  language,
  englishOnly = false,
  onLanguageChange,
  currentSource,
  algo,
  weightMode,
  congestion,
  weather,
  timeSlot,
  onNavigateFromBot,
  onOpenTour,
  onSimulateWalk,
  onOpenIndoor,
  onSpeakReply,
  onBusyChange,
  externalQuery,
}) => {
  const activeLang: LanguageCode = englishOnly ? "en" : language;
  const ui = UI_TEXT[activeLang];
  const [messages, setMessages] = useState<ChatMsg[]>([
    { id: 1, sender: "bot", text: ui.welcomeGreeting, speechText: ui.welcomeGreeting },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const logRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setMessages((prev) => {
      if (prev.length === 1 && prev[0].id === 1) {
        return [{ id: 1, sender: "bot", text: ui.welcomeGreeting, speechText: ui.welcomeGreeting }];
      }
      return prev;
    });
  }, [activeLang]);

  useEffect(() => {
    onBusyChange?.(busy);
  }, [busy]);

  useEffect(() => {
    if (logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight;
    }
  }, [messages]);

  const sendMessage = async (rawText: string) => {
    const q = rawText.trim();
    if (!q || busy) return;
    const uid = Date.now();
    setMessages((prev) => [...prev, { id: uid, sender: "user", text: q }]);
    setInput("");
    setBusy(true);
    try {
      const res: ChatbotResponse = await api.askChatbot({
        query: q,
        language: activeLang,
        current_source: currentSource,
        algo,
        weight_mode: weightMode,
        congestion,
        weather,
        time_slot: timeSlot,
      });

      const navAct =
        res.action?.type === "navigate" && res.action.source_id && res.action.destination_id
          ? { source_id: res.action.source_id, destination_id: res.action.destination_id }
          : null;

      const replyLang = englishOnly ? "en" : (res.language || activeLang);
      setMessages((prev) => [
        ...prev,
        { id: uid + 1, sender: "bot", text: res.reply, speechText: res.speech_text, navAction: navAct },
      ]);

      onSpeakReply(res.speech_text || res.reply, replyLang);

      if (res.action?.type === "navigate" && res.action.source_id && res.action.destination_id) {
        onNavigateFromBot(res.action.source_id, res.action.destination_id, res.navigation);
      } else if (res.action?.type === "open_tour") {
        onOpenTour();
      } else if (res.action?.type === "simulate_walk") {
        onSimulateWalk();
      } else if (res.action?.type === "open_indoor" && res.action.building_id) {
        onOpenIndoor(res.action.building_id, res.action.room_id, res.action.mode || "auto");
      }
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        { id: uid + 2, sender: "bot", text: err.message || "Unable to reach Campus Assistant API." },
      ]);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (externalQuery?.text) {
      sendMessage(externalQuery.text);
    }
  }, [externalQuery?.ts]);

  const quickChips = LOCALIZED_CHIPS[activeLang] || LOCALIZED_CHIPS.en;

  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-sm flex flex-col h-[460px] overflow-hidden">
      <div className="pu-navy-grad text-white px-4 py-3 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <Bot className="w-5 h-5 text-amber-400 shrink-0" />
          <div className="truncate">
            <div className="text-xs font-extrabold truncate">{ui.campusChatbot}</div>
            <div className="text-[10px] text-slate-300">
              {englishOnly ? "RAG Grounded · English Only" : "RAG Grounded · 6 Languages"}
            </div>
          </div>
        </div>
        {!englishOnly && (
          <select
            aria-label="Chatbot Language"
            value={activeLang}
            onChange={(e) => onLanguageChange(e.target.value as LanguageCode)}
            className="bg-white/15 border border-white/20 rounded-md px-2 py-1 text-[11px] font-bold text-white"
          >
            {LANGUAGES.map((l) => (
              <option key={l.code} value={l.code} className="text-slate-900">
                {l.native}
              </option>
            ))}
          </select>
        )}
      </div>

      {/* Messages */}
      <div ref={logRef} className="flex-1 overflow-y-auto p-3 space-y-2.5 bg-slate-50 text-xs">
        {messages.map((m) => (
          <div key={m.id} className={`flex flex-col ${m.sender === "user" ? "items-end" : "items-start"}`}>
            <div
              className={`max-w-[90%] rounded-xl px-3 py-2.5 leading-relaxed whitespace-pre-line ${
                m.sender === "user"
                  ? "bg-[#0c1f3f] text-white"
                  : "bg-white border border-slate-200 text-slate-800 shadow-xs"
              }`}
            >
              {m.text.replace(/\*\*/g, "")}
              {m.sender === "bot" && (
                <div className="flex flex-wrap items-center gap-2 mt-2 pt-1.5 border-t border-slate-100">
                  {m.speechText && (
                    <button
                      type="button"
                      onClick={() => onSpeakReply(m.speechText!, activeLang)}
                      className="inline-flex items-center gap-1 text-[11px] font-bold text-[#0c1f3f] hover:text-amber-600"
                    >
                      <Volume2 className="w-3.5 h-3.5" /> Hear Voice
                    </button>
                  )}
                  {m.navAction && (
                    <button
                      type="button"
                      onClick={() => onNavigateFromBot(m.navAction!.source_id, m.navAction!.destination_id)}
                      className="inline-flex items-center gap-1 text-[11px] font-bold text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full border border-amber-200"
                    >
                      <Sparkles className="w-3 h-3" /> Show Route on Map
                    </button>
                  )}
                </div>
              )}
            </div>
          </div>
        ))}
        {busy && <div className="text-[11px] text-slate-500 italic px-1">Searching Campus Knowledge Base &amp; calculating route…</div>}
      </div>

      {/* Quick Chips */}
      <div className="px-2.5 py-2 bg-white border-t border-slate-200 flex gap-1.5 overflow-x-auto">
        {quickChips.map((c) => (
          <button
            key={c.label}
            type="button"
            onClick={() => sendMessage(c.q)}
            className="shrink-0 text-[11px] font-semibold px-2.5 py-1 rounded-full bg-slate-100 hover:bg-amber-50 text-slate-700 hover:text-[#0c1f3f] border border-slate-200 transition"
          >
            {c.label}
          </button>
        ))}
      </div>

      {/* Input */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage(input);
        }}
        className="p-2.5 bg-white border-t border-slate-200 flex gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={ui.chatbotPlaceholder}
          className="flex-1 text-xs border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-[#0c1f3f]"
        />
        <button
          type="submit"
          disabled={busy || !input.trim()}
          className="px-3.5 py-2 rounded-lg bg-[#0c1f3f] hover:bg-[#16325c] text-white text-xs font-bold inline-flex items-center gap-1 disabled:opacity-50"
        >
          <Send className="w-3.5 h-3.5" />
          <span className="hidden sm:inline">{ui.send}</span>
        </button>
      </form>
    </div>
  );
};
