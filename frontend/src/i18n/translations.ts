import type { LanguageCode, LanguageOption } from "../types/campus";

export const LANGUAGES: LanguageOption[] = [
  {
    code: "en",
    name: "English",
    native: "English",
    bcp47: "en-IN",
    gtts: "en",
    sample_prompt: "Take me to D Block.",
  },
  {
    code: "kn",
    name: "Kannada",
    native: "ಕನ್ನಡ",
    bcp47: "kn-IN",
    gtts: "kn",
    sample_prompt: "ನನ್ನನ್ನು ಡಿ ಬ್ಲಾಕ್‌ಗೆ ಕರೆದುಕೊಂಡು ಹೋಗಿ.",
  },
  {
    code: "hi",
    name: "Hindi",
    native: "हिन्दी",
    bcp47: "hi-IN",
    gtts: "hi",
    sample_prompt: "मुझे डी ब्लॉक तक ले चलिए।",
  },
  {
    code: "ta",
    name: "Tamil",
    native: "தமிழ்",
    bcp47: "ta-IN",
    gtts: "ta",
    sample_prompt: "என்னை D பிளாக்கிற்கு அழைத்துச் செல்லுங்கள்.",
  },
  {
    code: "te",
    name: "Telugu",
    native: "తెలుగు",
    bcp47: "te-IN",
    gtts: "te",
    sample_prompt: "నన్ను D బ్లాక్‌కు తీసుకెళ్లండి.",
  },
  {
    code: "ml",
    name: "Malayalam",
    native: "മലയാളം",
    bcp47: "ml-IN",
    gtts: "ml",
    sample_prompt: "എന്നെ D ബ്ലോക്കിലേക്ക് കൊണ്ടുപോകൂ.",
  },
];

export interface UIStrings {
  fromLabel: string;
  toLabel: string;
  findRoutes: string;
  swapLabel: string;
  map2D: string;
  map3D: string;
  shortestDistance: string;
  walkTime: string;
  turns: string;
  routeOptions: string;
  turnByTurn: string;
  voiceAssistant: string;
  campusChatbot: string;
  speak: string;
  stopSpeaking: string;
  repeat: string;
  listening: string;
  processing: string;
  speaking: string;
  paused: string;
  pause: string;
  resume: string;
  retry: string;
  speedLabel: string;
  voiceLabel: string;
  autoVoice: string;
  cloudVoice: string;
  tapToSpeak: string;
  samePlaceError: string;
  chatbotPlaceholder: string;
  send: string;
  welcomeGreeting: string;
}

export const UI_TEXT: Record<LanguageCode, UIStrings> = {
  en: {
    fromLabel: "Starting Location (From)",
    toLabel: "Destination (To)",
    findRoutes: "Calculate Routes",
    swapLabel: "Swap source and destination",
    map2D: "2D Map",
    map3D: "3D Campus",
    shortestDistance: "Distance",
    walkTime: "Walk Time",
    turns: "Turns",
    routeOptions: "Available Route Options",
    turnByTurn: "Turn-by-Turn Directions",
    voiceAssistant: "Multilingual AI Voice Assistant",
    campusChatbot: "Presidency Campus Assistant",
    speak: "Voice On",
    stopSpeaking: "Stop",
    repeat: "Repeat",
    listening: "Listening… speak naturally",
    processing: "Processing query…",
    speaking: "Speaking guidance…",
    paused: "Speech paused",
    pause: "Pause",
    resume: "Resume",
    retry: "Retry",
    speedLabel: "Speed",
    voiceLabel: "Voice",
    autoVoice: "Auto (Best Voice)",
    cloudVoice: "Cloud Natural Voice",
    tapToSpeak: "Tap mic & speak",
    samePlaceError: "Please choose two different campus locations.",
    chatbotPlaceholder: "Ask directions, library, food, parking, medical…",
    send: "Send",
    welcomeGreeting:
      "Welcome! I am the Presidency University Campus Assistant. Ask me how to reach any block, where facilities are located, or click a quick suggestion.",
  },
  kn: {
    fromLabel: "ಪ್ರಾರಂಭದ ಸ್ಥಳ",
    toLabel: "ಗಮ್ಯಸ್ಥಾನ",
    findRoutes: "ಮಾರ್ಗಗಳನ್ನು ಹುಡುಕಿ",
    swapLabel: "ಸ್ಥಳಗಳನ್ನು ಬದಲಿಸಿ",
    map2D: "2D ನಕ್ಷೆ",
    map3D: "3D ಕ್ಯಾಂಪಸ್",
    shortestDistance: "ದೂರ",
    walkTime: "ನಡಿಗೆ ಸಮಯ",
    turns: "ತಿರುವುಗಳು",
    routeOptions: "ಲಭ್ಯವಿರುವ ಮಾರ್ಗ ಆಯ್ಕೆಗಳು",
    turnByTurn: "ಹಂತ-ಹಂತದ ದಿಕ್ಕುಗಳು",
    voiceAssistant: "ಬಹುಭಾಷಾ ಧ್ವನಿ ಸಹಾಯಕ",
    campusChatbot: "ಪ್ರೆಸಿಡೆನ್ಸಿ ಕ್ಯಾಂಪಸ್ ಸಹಾಯಕ",
    speak: "ಧ್ವನಿ ಆನ್",
    stopSpeaking: "ನಿಲ್ಲಿಸಿ",
    repeat: "ಪುನರಾವರ್ತಿಸಿ",
    listening: "ಕೇಳುತ್ತಿದೆ… ಮಾತನಾಡಿ",
    processing: "ಪ್ರಶ್ನೆಯನ್ನು ಪರಿಶೀಲಿಸುತ್ತಿದೆ…",
    speaking: "ಮಾತನಾಡುತ್ತಿದೆ…",
    paused: "ಧ್ವನಿ ವಿರಾಮಗೊಂಡಿದೆ",
    pause: "ವಿರಾಮ",
    resume: "ಮುಂದುವರಿಸಿ",
    retry: "ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ",
    speedLabel: "ವೇಗ",
    voiceLabel: "ಧ್ವನಿ",
    autoVoice: "ಸ್ವಯಂ (ಉತ್ತಮ ಧ್ವನಿ)",
    cloudVoice: "ಕ್ಲೌಡ್ ಸ್ವಾಭಾವಿಕ ಧ್ವನಿ",
    tapToSpeak: "ಮೈಕ್ ಒತ್ತಿ ಮಾತನಾಡಿ",
    samePlaceError: "ದಯವಿಟ್ಟು ಎರಡು ವಿಭಿನ್ನ ಕ್ಯಾಂಪಸ್ ಸ್ಥಳಗಳನ್ನು ಆಯ್ಕೆಮಾಡಿ.",
    chatbotPlaceholder: "ದಾರಿ, ಗ್ರಂಥಾಲಯ, ಆಹಾರ, ಪಾರ್ಕಿಂಗ್ ಬಗ್ಗೆ ಕೇಳಿ…",
    send: "ಕಳುಹಿಸಿ",
    welcomeGreeting:
      "ಸ್ವಾಗತ! ನಾನು ಪ್ರೆಸಿಡೆನ್ಸಿ ವಿಶ್ವವಿದ್ಯಾಲಯದ ಕ್ಯಾಂಪಸ್ ಸಹಾಯಕ. ಯಾವುದೇ ಬ್ಲಾಕ್‌ಗೆ ದಾರಿ ಅಥವಾ ಕ್ಯಾಂಪಸ್ ಸೌಲಭ್ಯಗಳ ಬಗ್ಗೆ ಕೇಳಿ.",
  },
  hi: {
    fromLabel: "प्रारंभिक स्थान",
    toLabel: "गंतव्य स्थान",
    findRoutes: "मार्ग खोजें",
    swapLabel: "स्रोत और गंतव्य बदलें",
    map2D: "2D मानचित्र",
    map3D: "3D कैंपस",
    shortestDistance: "दूरी",
    walkTime: "पैदल समय",
    turns: "मोड़",
    routeOptions: "उपलब्ध मार्ग विकल्प",
    turnByTurn: "कदम-दर-कदम दिशा-निर्देश",
    voiceAssistant: "बहुभाषी वॉइस सहायक",
    campusChatbot: "प्रेसीडेंसी कैंपस सहायक",
    speak: "वॉइस चालू",
    stopSpeaking: "रोकें",
    repeat: "दोहराएँ",
    listening: "सुन रहा है… बोलें",
    processing: "प्रक्रिया चल रही है…",
    speaking: "बोल रहा है…",
    paused: "आवाज़ रोकी गई",
    pause: "विराम",
    resume: "फिर से शुरू",
    retry: "पुनः प्रयास करें",
    speedLabel: "गति",
    voiceLabel: "आवाज़",
    autoVoice: "स्वतः (सर्वोत्तम आवाज़)",
    cloudVoice: "क्लाउड प्राकृतिक आवाज़",
    tapToSpeak: "माइक दबाकर बोलें",
    samePlaceError: "कृपया दो अलग-अलग कैंपस स्थान चुनें।",
    chatbotPlaceholder: "रास्ता, पुस्तकालय, भोजन, पार्किंग के बारे में पूछें…",
    send: "भेजें",
    welcomeGreeting:
      "स्वागत है! मैं प्रेसीडेंसी विश्वविद्यालय कैंपस सहायक हूँ। किसी भी ब्लॉक का रास्ता या सुविधाओं की जानकारी पूछें।",
  },
  ta: {
    fromLabel: "தொடங்கும் இடம்",
    toLabel: "சேருமிடம்",
    findRoutes: "வழிகளைக் கணக்கிடு",
    swapLabel: "இடங்களை மாற்று",
    map2D: "2D வரைபடம்",
    map3D: "3D வளாகம்",
    shortestDistance: "தூரம்",
    walkTime: "நடை நேரம்",
    turns: "திருப்பங்கள்",
    routeOptions: "கிடைக்கும் வழி விருப்பங்கள்",
    turnByTurn: "படிப்படியான வழிகாட்டல்",
    voiceAssistant: "பன்மொழி குரல் உதவியாளர்",
    campusChatbot: "பிரெசிடென்சி வளாக உதவியாளர்",
    speak: "ஒலி ஆன்",
    stopSpeaking: "நிறுத்து",
    repeat: "மீண்டும்",
    listening: "கேட்கிறது… பேசுங்கள்",
    processing: "செயலாக்குகிறது…",
    speaking: "பேசுகிறது…",
    paused: "இடைநிறுத்தப்பட்டது",
    pause: "இடைநிறுத்து",
    resume: "தொடர்",
    retry: "மீண்டும் முயற்சி",
    speedLabel: "வேகம்",
    voiceLabel: "குரல்",
    autoVoice: "தானியங்கி (சிறந்த குரல்)",
    cloudVoice: "இயற்கை கிளவுட் குரல்",
    tapToSpeak: "மைக்கை அழுத்தி பேசவும்",
    samePlaceError: "தயவுசெய்து இரண்டு வெவ்வேறு வளாக இடங்களைத் தேர்ந்தெடுக்கவும்.",
    chatbotPlaceholder: "வழி, நூலகம், உணவு, பார்க்கிங் பற்றி கேளுங்கள்…",
    send: "அனுப்பு",
    welcomeGreeting:
      "வணக்கம்! நான் பிரெசிடென்சி பல்கலைக்கழக வளாக உதவியாளர். எந்த பிளாக்கிற்கும் வழி அல்லது வசதிகள் பற்றி கேளுங்கள்.",
  },
  te: {
    fromLabel: "ప్రారంభ స్థానం",
    toLabel: "గమ్యస్థానం",
    findRoutes: "మార్గాలను కనుగొనండి",
    swapLabel: "స్థానాలను మార్చండి",
    map2D: "2D మ్యాప్",
    map3D: "3D క్యాంపస్",
    shortestDistance: "దూరం",
    walkTime: "నడక సమయం",
    turns: "మలుపులు",
    routeOptions: "అందుబాటులో ఉన్న మార్గాలు",
    turnByTurn: "అడుగుల వారీగా దిశలు",
    voiceAssistant: "బహుభాషా వాయిస్ అసిస్టెంట్",
    campusChatbot: "ప్రెసిడెన్సీ క్యాంపస్ సహాయకుడు",
    speak: "వాయిస్ ఆన్",
    stopSpeaking: "ఆపు",
    repeat: "మళ్ళీ చెప్పు",
    listening: "వింటోంది… మాట్లాడండి",
    processing: "ప్రాసెస్ చేస్తోంది…",
    speaking: "మాట్లాడుతోంది…",
    paused: "విరామం",
    pause: "ఆపి ఉంచు",
    resume: "కొనసాగించు",
    retry: "మళ్ళీ ప్రయత్నించండి",
    speedLabel: "వేగం",
    voiceLabel: "గొంతు",
    autoVoice: "స్వయంచాలక (ఉత్తమ గొంతు)",
    cloudVoice: "క్లౌడ్ సహజ గొంతు",
    tapToSpeak: "మైక్ నొక్కి మాట్లాడండి",
    samePlaceError: "దయచేసి రెండు వేర్వేరు క్యాంపస్ స్థానాలను ఎంచుకోండి.",
    chatbotPlaceholder: "దారి, గ్రంథాలయం, ఆహారం, పార్కింగ్ గురించి అడగండి…",
    send: "పంపండి",
    welcomeGreeting:
      "స్వాగతం! నేను ప్రెసిడెన్సీ యూనివర్సిటీ క్యాంపస్ సహాయకుడిని. ఏదైనా బ్లాక్ దారి లేదా సౌకర్యాల గురించి అడగండి.",
  },
  ml: {
    fromLabel: "ആരംഭ സ്ഥലം",
    toLabel: "ലക്ഷ്യസ്ഥാനം",
    findRoutes: "വഴികൾ കണ്ടെത്തുക",
    swapLabel: "സ്ഥലങ്ങൾ മാറ്റുക",
    map2D: "2D മാപ്പ്",
    map3D: "3D ക്യാമ്പസ്",
    shortestDistance: "ദൂരം",
    walkTime: "നടത്ത സമയം",
    turns: "തിരിവുകൾ",
    routeOptions: "ലഭ്യമായ വഴികൾ",
    turnByTurn: "ഘട്ടം ഘട്ടമായുള്ള ദിശകൾ",
    voiceAssistant: "ബഹുഭാഷാ വോയ്‌സ് അസിസ്റ്റന്റ്",
    campusChatbot: "പ്രസിഡൻസി ക്യാമ്പസ് അസിസ്റ്റന്റ്",
    speak: "ശബ്ദം ഓൺ",
    stopSpeaking: "നിർത്തുക",
    repeat: "ആവർത്തിക്കുക",
    listening: "കേൾക്കുന്നു… സംസാരിക്കുക",
    processing: "പരിശോധിക്കുന്നു…",
    speaking: "സംസാരിക്കുന്നു…",
    paused: "താൽക്കാലികമായി നിർത്തി",
    pause: "നിർത്തുക",
    resume: "തുടരുക",
    retry: "വീണ്ടും ശ്രമിക്കുക",
    speedLabel: "വേഗത",
    voiceLabel: "ശബ്ദം",
    autoVoice: "ഓട്ടോ (മികച്ച ശബ്ദം)",
    cloudVoice: "ക്ലൗഡ് സ്വാഭാവിക ശബ്ദം",
    tapToSpeak: "മൈക്ക് അമർത്തി സംസാരിക്കുക",
    samePlaceError: "ദയവായി രണ്ട് വ്യത്യസ്ത ക്യാമ്പസ് സ്ഥലങ്ങൾ തിരഞ്ഞെടുക്കുക.",
    chatbotPlaceholder: "വഴി, ലൈബ്രറി, ഭക്ഷണം, പാർക്കിംഗ് എന്നിവ ചോദിക്കൂ…",
    send: "അയക്കുക",
    welcomeGreeting:
      "സ്വാഗതം! ഞാൻ പ്രസിഡൻസി യൂണിവേഴ്സിറ്റി ക്യാമ്പസ് അസിസ്റ്റന്റാണ്. ഏതെങ്കിലും ബ്ലോക്കിലേക്കുള്ള വഴിയോ സൗകര്യങ്ങളോ ചോദിക്കൂ.",
  },
};
