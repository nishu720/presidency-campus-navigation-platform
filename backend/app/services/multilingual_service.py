"""Multilingual support for exactly 6 languages: kn, en, hi, ta, te, ml."""

import re
from typing import Dict, List, Optional, Tuple

from .campus_vocabulary import localize_node_name, localize_road_name, normalize_spoken_query
from .speech_service import synthesize_speech_mp3

SUPPORTED_LANGUAGES = {
    "en": {"name": "English", "native": "English", "bcp47": "en-IN", "gtts": "en", "script": "Latin"},
    "kn": {"name": "Kannada", "native": "ಕನ್ನಡ", "bcp47": "kn-IN", "gtts": "kn", "script": "Kannada"},
    "hi": {"name": "Hindi", "native": "हिन्दी", "bcp47": "hi-IN", "gtts": "hi", "script": "Devanagari"},
    "ta": {"name": "Tamil", "native": "தமிழ்", "bcp47": "ta-IN", "gtts": "ta", "script": "Tamil"},
    "te": {"name": "Telugu", "native": "తెలుగు", "bcp47": "te-IN", "gtts": "te", "script": "Telugu"},
    "ml": {"name": "Malayalam", "native": "മലയാളം", "bcp47": "ml-IN", "gtts": "ml", "script": "Malayalam"},
}

# Multilingual destination & facility aliases (Latin + native scripts across all 6 languages)
PLACE_ALIASES: Dict[str, List[str]] = {
    "MG": [
        "main gate", "entrance", "front gate", "entry gate",
        "ಮೇನ್ ಗೇಟ್", "ಮುಖ್ಯ ದ್ವಾರ", "मेन गेट", "मुख्य द्वार",
        "மெயின் கேட்", "பிரதான வாயில்", "మెయిన్ గేట్", "ప్రధాన ద్వారం",
        "മെയിൻ ഗേറ്റ്", "പ്രധാന കവാടം",
    ],
    "G2": ["gate 2", "second gate", "ಗೇಟ್ 2", "गेट 2", "கேட் 2", "గేట్ 2", "ഗേറ്റ് 2"],
    "EX": ["entry exit", "entry / exit", "exit gate"],
    "TW2": ["west entry", "west main road"],
    "MR3": ["north entry", "north main road"],
    "TRE": ["east entry", "east main road"],
    "VP": ["visitor parking", "guest parking", "ವಿಸಿಟರ್ ಪಾರ್ಕಿಂಗ್", "विजिटर पार्किंग"],
    "MSP": ["main student parking", "msp", "student main parking"],
    "S2W": [
        "student 2-wheeler parking", "student 2 wheeler", "student two wheeler", "2 wheeler parking", "bike parking",
        "ವಿದ್ಯಾರ್ಥಿ ಪಾರ್ಕಿಂಗ್", "स्टूडेंट पार्किंग", "ಬೈಕ್ ಪಾರ್ಕಿಂಗ್", "बाइक पार्किंग",
    ],
    "P4W": ["4-wheeler parking", "4 wheeler parking", "four wheeler", "car parking", "ಕಾರ್ ಪಾರ್ಕಿಂಗ್", "कार पार्किंग"],
    "F2W": ["faculty 2-wheeler", "faculty 2 wheeler", "staff bike parking"],
    "F4W": ["faculty 4-wheeler", "faculty 4 wheeler", "staff parking", "staff car parking"],
    "AUD": [
        "auditorium", "main auditorium", "audi", "audi hall",
        "ಆಡಿಟೋರಿಯಂ", "ಸಭಾಂಗಣ", "ऑडिटोरियम", "सभागार",
        "ஆடிட்டோரியம்", "అడిటోరియం", "ఆడిటోరియం", "ഓഡിറ്റോറിയം",
    ],
    "OAT": ["oat", "o.a.t", "open air theatre", "open air theater"],
    "LIB": [
        "library", "central library", "krc", "knowledge resource", "books",
        "ಲೈಬ್ರರಿ", "ಗ್ರಂಥಾಲಯ", "लाइब्रेरी", "पुस्तकालय",
        "நூலகம்", "லைப்ரரி", "లైబ్రరీ", "గ్రంథాలయం", "ലൈബ്രറി", "ഗ്രന്ഥശാല", "സെൻട്രൽ ലൈബ്രറി",
    ],
    "ADM": [
        "admission block", "admissions", "admission",
        "ಅಡ್ಮಿಷನ್", "ಪ್ರವೇಶ", "ಪ್ರವೇಶ ವಿಭಾಗ", "एडमिशन", "प्रवेश", "प्रवेश भवन",
        "அட்மிஷன்", "சேர்க்கை", "అడ్మిషన్", "ప్రవేశ విభాగం", "അഡ്മിഷൻ", "അഡ്മിഷൻ ബ്ലോക്ക്",
    ],
    "REG": ["registrar", "registrar's office", "register office"],
    "FEE": ["fee counter", "fees", "accounts", "ಫೀ ಕೌಂಟರ್", "ಫೀಸ್", "फीस काउंटर", "शुल्क काउंटर", "கட்டண கவுண்டர்", "ఫీజు కౌంటర్", "ഫീസ് കൗണ്ടർ"],
    "HR": ["hr block", "hr", "admin block", "reception", "ಎಚ್‌ಆರ್ ಬ್ಲಾಕ್", "एचआर ब्लॉक", "எச்ஆர் பிளாக்", "హెచ్ఆర్ బ్లాక్", "എച്ച്ആർ ബ്ലോക്ക്"],
    "MBA": ["mba", "som", "school of management", "management block"],
    "COE": ["coe", "controller of exam", "exam section", "exam cell"],
    "DSA": ["dsa", "student affairs", "dsa lawn"],
    "MED": [
        "medical room", "medical", "doctor", "clinic", "hospital", "first aid", "ambulance",
        "ಮೆಡಿಕಲ್", "ವೈದ್ಯಕೀಯ", "ವೈದ್ಯಕೀಯ ಕೊಠಡಿ", "मेडिकल", "अस्पताल", "चिकित्सा कक्ष",
        "மருத்துவம்", "மருத்துவ அறை", "మెడికల్", "వైద్య గది", "മെഡിക്കൽ", "മെഡിക്കൽ റൂം",
    ],
    "FT": [
        "fountain", "water fountain",
        "ಫೌಂಟೇನ್", "ಕಾರಂಜಿ", "फाउंटेन", "फव्वारा", "ஃபவுண்டைன்", "நீரூற்று", "ఫౌంటైన్", "ഫൗണ്ടൻ",
    ],
    "PZ": ["plaza", "central plaza", "ಪ್ಲಾಜಾ", "प्लाजा", "பிளாசா", "ప్లాజా", "പ്ലാസ"],
    "BB": ["bus boarding", "bus", "shuttle", "ಬಸ್", "ಬಸ್ ನಿಲ್ದಾಣ", "बस", "बस स्टैंड", "பேருந்து", "బస్సు", "ബസ്", "ബസ് പോയിന്റ്"],
    "BP2": ["bus point 2", "bp2"],
    "ATM": ["atm", "federal bank", "cash", "ಎಟಿಎಂ", "एटीएम", "ஏடிஎம்", "ఏటీఎం", "എടിഎം"],
    "ATM2": ["atm 2", "atm2", "fee counter atm"],
    "FOOD1": [
        "food", "food point", "canteen", "cafeteria", "snacks", "eat", "hungry", "lunch",
        "ಫುಡ್", "ಫುಡ್ ಪಾಯಿಂಟ್", "ಕ್ಯಾಂಟೀನ್", "ಆಹಾರ", "ಆಹಾರ ಕೇಂದ್ರ",
        "फूड", "फूड पॉइंट", "कैंटीन", "खाना", "भोजन",
        "உணவு", "உணவகம்", "கேண்டீன்", "ஃபுட்", "ஃபுட் பாயிண்ட்",
        "ఫుడ్", "ఫుడ్ పాయింట్", "క్యాంటీన్", "ఆహారం",
        "ഭക്ഷണം", "കാന്റീൻ", "ഫുഡ്", "ഫുഡ് പോയിന്റ്", "ഫുഡ്‌",
    ],
    "FOOD2": ["food point 2", "j block food"],
    "FOOD3": ["food point 3", "s block food"],
    "FOOD4": ["food point 4", "coe food", "dsa food"],
    "FOOD5": ["food point 5", "auditorium food"],
    "HM": ["hostel mess", "hostel", "mess", "ಹಾಸ್ಟೆಲ್ ಮೆಸ್", "ಹಾಸ್ಟೆಲ್", "हॉस्टल मेस", "हॉस्टल", "விடுதி", "விடுதி உணவகம்", "హాస్టల్", "హాస్టల్ మెస్", "ഹോസ്റ്റൽ", "ഹോസ്റ്റൽ മെസ്"],
    "FB": ["football", "football court", "ಫುಟ್ಬಾಲ್", "ಫುಟ್‌ಬಾಲ್", "फुटबॉल", "கால்பந்து", "ఫుట్‌బాల్", "ഫുട്ബോൾ"],
    "BBC": ["basketball", "basketball court", "ಬ್ಯಾಸ್ಕೆಟ್ಬಾಲ್", "ಬ್ಯಾಸ್ಕೆಟ್‌ಬಾಲ್", "बास्केटबॉल", "கூடைப்பந்து", "బాస్కెట్‌బాల్", "ബാസ്കറ്റ്ബോൾ"],
    "VBL": ["volleyball", "volleyball nets", "ವಾಲಿಬಾಲ್", "वॉलीबॉल", "கைப்பந்து", "వాలీబాల్", "വോളിബോൾ"],
    "CN": ["cricket", "cricket nets", "ಕ್ರಿಕೆಟ್", "क्रिकेट", "கிரிக்கெட்", "క్రికెట్", "ക്രിക്കറ്റ്"],
    "F": ["f block", "seminar hall 2", "f-003", "f 003"],
}

# Block letter extraction across English & Indian scripts (D, E, F, H, J, K, L, N, P, Q, R, S, U)
INDIC_BLOCK_LETTERS = {
    "D": ["d", "ಡಿ", "डी", "டி", "డి", "ഡി"],
    "E": ["e", "ಇ", "ई", "இ", "ఇ", "ഇ"],
    "F": ["f", "ಎಫ್", "एफ", "எஃப்", "ఎఫ్", "എഫ്"],
    "H": ["h", "ಎಚ್", "एच", "எச்", "హెచ్", "എച്ച്"],
    "J": ["j", "ಜೆ", "जे", "ஜே", "జె", "ജെ"],
    "K": ["k", "ಕೆ", "के", "கே", "కె", "കെ"],
    "L": ["l", "ಎಲ್", "एल", "எல்", "ఎల్", "എൽ"],
    "N": ["n", "ಎನ್", "एन", "என்", "ఎన్", "എൻ"],
    "P": ["p", "ಪಿ", "पी", "பி", "పి", "പി"],
    "Q": ["q", "ಕ್ಯೂ", "क्यू", "க்யூ", "క్యూ", "ക്യു"],
    "R": ["r", "ಆರ್", "आर", "ஆர்", "ఆర్", "ആർ"],
    "S": ["s", "ಎಸ್", "एस", "எஸ்", "ఎస్", "എസ്"],
    "U": ["u", "ಯು", "यू", "யூ", "యు", "യു"],
}

BLOCK_WORDS = [
    "block",
    "ಬ್ಲಾಕ", "ಬ್ಲಾಕ್",
    "ब्लॉक", "ब्लोक",
    "பிளாக", "பிளாக்",
    "బ్లాక", "బ్లాక్",
    "ബ്ലോക്ക", "ബ്ലോക്",
]

NAV_VERBS = [
    "route", "go to", "take me", "direction", "directions", "walk", "way to", "navigate",
    "how can i reach", "how to reach", "how far", "distance", "reach", "guide me",
    "ಕರೆದುಕೊಂಡು ಹೋಗಿ", "ದಾರಿ", "ಹೋಗುವುದು", "ತಲುಪುವುದು", "ನ್ಯಾವಿಗೇಟ್",
    "ले चलिए", "ले चलो", "रास्ता", "जाना है", "कैसे पहुँचें", "कैसे जाएं", "दिशा",
    "அழைத்துச் செல்லுங்கள்", "வழி", "செல்ல", "எப்படி செல்வது",
    "తీసుకెళ్లండి", "దారి", "ఎలా వెళ్ళాలి", "చూపించండి",
    "കൊണ്ടുപോകൂ", "വഴി", "എങ്ങനെ പോകാം", "എത്തിച്ചേരാൻ",
]

LOC_VERBS = [
    "where is", "where are", "located", "location of", "find",
    "ಎಲ್ಲಿದೆ", "ಎಲ್ಲಿವೆ", "ಎಲ್ಲಿ ಇದೆ", "कहाँ", "किधर", "कहाँ स्थित", "எங்கே", "ఎక్కడ", "എവിടെ",
]

FROM_TO_PATTERNS = [
    re.compile(r"\bfrom\s+(.+?)\s+to\s+(.+)", re.I),
    re.compile(r"(.+?)\s+(?:ಇಂದ|ನಿಂದ)\s+(.+?)(?:ಗೆ|ಕ್ಕೆ)", re.I),
    re.compile(r"(.+?)\s+से\s+(.+?)\s+(?:तक|की ओर|जाना|ले)", re.I),
    re.compile(r"(.+?)\s+இலிருந்து\s+(.+?)(?:க்கு|இற்கு)", re.I),
    re.compile(r"(.+?)\s+నుండి\s+(.+?)(?:కి|కు)", re.I),
    re.compile(r"(.+?)\s+നിന്ന്\s+(.+?)(?:ലേക്ക്|യിലേക്ക്)", re.I),
]

TURN_PHRASES: Dict[str, Dict[str, str]] = {
    "en": {
        "start": "Start walking along",
        "straight": "continue straight on",
        "left": "turn left onto",
        "right": "turn right onto",
        "slightL": "bear slightly left onto",
        "slightR": "bear slightly right onto",
        "uturn": "turn back onto",
        "arrived": "You have arrived at",
        "route_summary": "Route from {src} to {dst}: {dist} meters, estimated walking time {time}, {turns} turn(s).",
        "no_route": "No open walkable route is currently available between {src} and {dst} because connecting pathways are closed or restricted.",
        "toward": "towards",
    },
    "kn": {
        "start": "ನಡೆಯಲು ಪ್ರಾರಂಭಿಸಿ",
        "straight": "ನೇರವಾಗಿ ಮುಂದುವರಿಯಿರಿ",
        "left": "ಎಡಕ್ಕೆ ತಿರುಗಿ",
        "right": "ಬಲಕ್ಕೆ ತಿರುಗಿ",
        "slightL": "ಸ್ವಲ್ಪ ಎಡಕ್ಕೆ ಸಾಗಿ",
        "slightR": "ಸ್ವಲ್ಪ ಬಲಕ್ಕೆ ಸಾಗಿ",
        "uturn": "ಹಿಂದಕ್ಕೆ ತಿರುಗಿ",
        "arrived": "ನೀವು ತಲುಪಿದ್ದೀರಿ",
        "route_summary": "{src} ನಿಂದ {dst} ಗೆ ಮಾರ್ಗ: {dist} ಮೀಟರ್, ಅಂದಾಜು ನಡಿಗೆ ಸಮಯ {time}, {turns} ತಿರುವುಗಳು.",
        "no_route": "ಮುಚ್ಚಿದ ಮಾರ್ಗಗಳ ಕಾರಣ {src} ಮತ್ತು {dst} ನಡುವೆ ಪ್ರಸ್ತುತ ಯಾವುದೇ ತೆರೆದ ನಡಿಗೆ ಮಾರ್ಗವಿಲ್ಲ.",
        "toward": "ಕಡೆಗೆ",
    },
    "hi": {
        "start": "चलना शुरू करें",
        "straight": "सीधे आगे बढ़ें",
        "left": "बाएँ मुड़ें",
        "right": "दाएँ मुड़ें",
        "slightL": "हल्का बाएँ मुड़ें",
        "slightR": "हल्का दाएँ मुड़ें",
        "uturn": "पीछे मुड़ें",
        "arrived": "आप पहुँच गए हैं",
        "route_summary": "{src} से {dst} तक मार्ग: {dist} मीटर, अनुमानित पैदल समय {time}, {turns} मोड़।",
        "no_route": "वर्तमान में बंद रास्तों के कारण {src} और {dst} के बीच कोई खुला पैदल मार्ग उपलब्ध नहीं है।",
        "toward": "की ओर",
    },
    "ta": {
        "start": "நடக்கத் தொடங்குங்கள்",
        "straight": "நேராகச் செல்லுங்கள்",
        "left": "இடதுபுறம் திரும்புங்கள்",
        "right": "வலதுபுறம் திரும்புங்கள்",
        "slightL": "சற்று இடதுபுறம் செல்லுங்கள்",
        "slightR": "சற்று வலதுபுறம் செல்லுங்கள்",
        "uturn": "திரும்பிச் செல்லுங்கள்",
        "arrived": "நீங்கள் சென்றடைந்துவிட்டீர்கள்",
        "route_summary": "{src} முதல் {dst} வரை வழி: {dist} மீட்டர், நடை நேரம் {time}, {turns} திருப்பங்கள்.",
        "no_route": "பாதைகள் மூடப்பட்டுள்ளதால் {src} மற்றும் {dst} இடையே திறந்த நடைபாதை இல்லை.",
        "toward": "நோக்கி",
    },
    "te": {
        "start": "నడవడం ప్రారంభించండి",
        "straight": "నేరుగా ముందుకు వెళ్ళండి",
        "left": "ఎడమవైపు తిరగండి",
        "right": "కుడివైపు తిరగండి",
        "slightL": "కొంచెం ఎడమవైపు వెళ్ళండి",
        "slightR": "కొంచెం కుడివైపు వెళ్ళండి",
        "uturn": "వెనక్కి తిరగండి",
        "arrived": "మీరు చేరుకున్నారు",
        "route_summary": "{src} నుండి {dst} వరకు మార్గం: {dist} మీటర్లు, అంచనా నడక సమయం {time}, {turns} మలుపులు.",
        "no_route": "మూసివేసిన మార్గాల కారణంగా {src} మరియు {dst} మధ్య ప్రస్తుతం నడక మార్గం అందుబాటులో లేదు.",
        "toward": "వైపు",
    },
    "ml": {
        "start": "നടക്കാൻ തുടങ്ങുക",
        "straight": "നേരെ മുന്നോട്ട് നടക്കുക",
        "left": "ഇടത്തേക്ക് തിരിയുക",
        "right": "വലത്തേക്ക് തിരിയുക",
        "slightL": "അല്പം ഇടത്തേക്ക് പോകുക",
        "slightR": "അല്പം വലത്തേക്ക് പോകുക",
        "uturn": "തിരികെ നടക്കുക",
        "arrived": "നിങ്ങൾ എത്തിച്ചേർന്നു",
        "route_summary": "{src} മുതൽ {dst} വരെയുള്ള വഴി: {dist} മീറ്റർ, ഏകദേശ നടത്ത സമയം {time}, {turns} തിരിവുകൾ.",
        "no_route": "പാതകൾ അടച്ചിരിക്കുന്നതിനാൽ {src} നും {dst} നും ഇടയിൽ തുറന്ന വഴി ലഭ്യമല്ല.",
        "toward": "ഭാഗത്തേക്ക്",
    },
}


def format_duration(sec: float, lang: str = "en") -> str:
    if sec < 60:
        val = max(1, int(round(sec)))
        unit = {"en": "sec", "kn": "ಸೆಕೆಂಡ್", "hi": "सेकंड", "ta": "விநாடி", "te": "సెకన్లు", "ml": "സെക്കൻഡ്"}.get(lang, "sec")
        return f"{val} {unit}"
    mins = round(sec / 60.0, 1)
    unit = {"en": "min", "kn": "ನಿಮಿಷ", "hi": "मिनट", "ta": "நிமிடம்", "te": "నిమిషాలు", "ml": "മിനിറ്റ്"}.get(lang, "min")
    return f"{mins} {unit}"


def format_distance(dist_m: int, lang: str = "en") -> str:
    unit = {
        "en": "m",
        "kn": "ಮೀಟರ್",
        "hi": "मीटर",
        "ta": "மீட்டர்",
        "te": "మీటర్లు",
        "ml": "മീറ്റർ",
    }.get(lang, "m")
    return f"{dist_m} {unit}"


def localize_step(step: dict, lang: str, for_speech: bool = False) -> str:
    tr = TURN_PHRASES.get(lang, TURN_PHRASES["en"])
    verb = tr.get(step["turn"], tr["straight"])
    road = localize_road_name(step["road"], lang)
    to_name = localize_node_name(step.get("to_id", ""), step.get("to_name", ""), lang, for_speech=for_speech)
    dist_txt = format_distance(step["distance_m"], lang)
    time_txt = format_duration(step["time_sec"], lang)

    if lang == "en":
        action = verb if step["turn"] == "start" else verb.capitalize()
        return f"{action} {road} {tr['toward']} {to_name} ({dist_txt}, {time_txt})."
    if lang == "kn":
        return f"{to_name} ಕಡೆಗೆ {road} ನಲ್ಲಿ {verb} ({dist_txt}, {time_txt})."
    if lang == "hi":
        return f"{to_name} की ओर {road} पर {verb} ({dist_txt}, {time_txt})।"
    if lang == "ta":
        return f"{to_name} நோக்கி {road} வழியாக {verb} ({dist_txt}, {time_txt})."
    if lang == "te":
        return f"{to_name} వైపు {road} మీదుగా {verb} ({dist_txt}, {time_txt})."
    if lang == "ml":
        return f"{to_name} ഭാഗത്തേക്ക് {road} വഴി {verb} ({dist_txt}, {time_txt})."
    return f"{verb} {road} {tr['toward']} {to_name} ({dist_txt}, {time_txt})."


def find_place_ids(text: str, valid_nodes: Dict[str, str]) -> List[str]:
    q = normalize_spoken_query(text).lower().strip()
    found: List[Tuple[int, str]] = []

    # 1. Exact node names from DB
    for nid, nname in valid_nodes.items():
        if not nname:
            continue
        low_n = nname.lower()
        if low_n.isascii():
            m = re.search(rf"\b{re.escape(low_n)}\b", q)
            if m:
                found.append((m.start(), nid))
        else:
            pos = q.find(low_n)
            if pos != -1:
                found.append((pos, nid))

    # 2. Multilingual block patterns e.g., "D Block", "ಡಿ ಬ್ಲಾಕ್", "डी ब्लॉक", "D பிளாக்"
    for blk, letters in INDIC_BLOCK_LETTERS.items():
        if blk not in valid_nodes:
            continue
        for lt in letters:
            for bw in BLOCK_WORDS:
                pat = re.compile(rf"(?:^|[\s,'\"(]){re.escape(lt)}[\u0ccd\u0cbe-\u0ccc\u0900-\u097f\u0b80-\u0bff\u0c00-\u0c7f\u0d00-\u0d7f]*\s*{re.escape(bw)}", re.I)
                m = pat.search(q)
                if m:
                    found.append((m.start(), blk))

    # 3. Multilingual aliases (use word boundary for ASCII aliases to avoid false matches like "syllabus" -> "bus")
    for nid, aliases in PLACE_ALIASES.items():
        if nid not in valid_nodes:
            continue
        for alias in aliases:
            al = alias.lower()
            if al.isascii():
                m = re.search(rf"\b{re.escape(al)}\b", q)
                if m:
                    found.append((m.start(), nid))
            else:
                pos = q.find(al)
                if pos != -1:
                    found.append((pos, nid))

    found.sort(key=lambda item: item[0])
    dedup: List[str] = []
    for _, nid in found:
        if nid not in dedup:
            dedup.append(nid)
    return dedup


def extract_from_to(text: str, valid_nodes: Dict[str, str], default_src: str) -> Tuple[str, Optional[str]]:
    norm = normalize_spoken_query(text)
    # 1. Explicit "from X to Y" or native-script "X ... Y"
    for pat in FROM_TO_PATTERNS:
        m = pat.search(norm)
        if m:
            left = find_place_ids(m.group(1), valid_nodes)
            right = find_place_ids(m.group(2), valid_nodes)
            src = left[0] if left else default_src
            dst = right[0] if right else None
            if dst:
                return src, dst

    # 2. Inverted English pattern: "reach/go to <DST> from <SRC>"
    inv = re.search(r"(.+?)\s+\bfrom\s+(.+)", norm, re.I)
    if inv:
        left_dst = find_place_ids(inv.group(1), valid_nodes)
        right_src = find_place_ids(inv.group(2), valid_nodes)
        if left_dst and right_src:
            return right_src[0], left_dst[0]
        if right_src and not left_dst:
            return right_src[0], None

    ids = find_place_ids(norm, valid_nodes)
    if len(ids) >= 2:
        return ids[0], ids[1]
    if len(ids) == 1:
        return default_src, ids[0]
    return default_src, None


GREETING_WORDS = (
    "hello", "hi", "hey", "good morning", "good afternoon", "good evening", "namaste", "namaskara",
    "vanakkam", "ನಮಸ್ಕಾರ", "ಹಲೋ", "नमस्ते", "हेलो", "வணக்கம்", "నమస్కారం", "നമസ്കാരം", "ഹലോ",
)
THANKS_WORDS = (
    "thank", "thanks", "ಧನ್ಯವಾದ", "ಥ್ಯಾಂಕ್ಸ್", "धन्यवाद", "शुक्रिया", "நன்றி", "ధన్యవాదాలు", "നന്ദി",
)


def detect_intent(text: str, valid_nodes: Dict[str, str]) -> str:
    q = normalize_spoken_query(text).lower()
    if any(k in q for k in ("360", "virtual tour", "street view")):
        return "virtual_tour"
    if any(k in q for k in ("simulate", "live walk", "track me")):
        return "simulate_walk"
    if any(k in q for k in ("dijkstra", "a*", "astar", "minheap", "min-heap", "adjacency", "random forest", "algorithm")):
        return "dsa_ai_info"
    if any(v in q for v in NAV_VERBS):
        return "navigation"
    if any(v in q for v in LOC_VERBS):
        return "location_lookup"
    if find_place_ids(q, valid_nodes):
        return "facility_or_location"
    if any(re.search(rf"(?:^|\s){re.escape(g)}(?:$|[!.,\s])", q) for g in GREETING_WORDS):
        return "greeting"
    if any(t in q for t in THANKS_WORDS):
        return "thanks"
    return "general"


def synthesize_tts_mp3(text: str, lang: str = "en", slow: bool = False) -> Tuple[Optional[bytes], str]:
    """Generate MP3 audio bytes via speech_service with punctuation cleanup and caching."""
    audio, msg, _ = synthesize_speech_mp3(text=text, lang=lang, slow=slow)
    return audio, msg
