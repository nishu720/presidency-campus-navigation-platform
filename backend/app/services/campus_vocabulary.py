"""Database-grounded Campus Vocabulary, Phonetic ASR Normalization & Localization Glossary."""

import re
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from ..models import Building, CampusNode, ParkingLot

SUPPORTED_LANGUAGE_CODES = ("en", "kn", "hi", "ta", "te", "ml")

# Localized block letters for clear Indic TTS pronunciation & native script handling
BLOCK_LETTER_PHONETICS: Dict[str, Dict[str, str]] = {
    "D": {"en": "D", "kn": "ಡಿ", "hi": "डी", "ta": "டி", "te": "డి", "ml": "ഡി"},
    "E": {"en": "E", "kn": "ಇ", "hi": "ई", "ta": "இ", "te": "ఇ", "ml": "ഇ"},
    "F": {"en": "F", "kn": "ಎಫ್", "hi": "एफ", "ta": "எஃப்", "te": "ఎఫ్", "ml": "എഫ്"},
    "H": {"en": "H", "kn": "ಎಚ್", "hi": "एच", "ta": "எச்", "te": "హెచ్", "ml": "എച്ച്"},
    "J": {"en": "J", "kn": "ಜೆ", "hi": "जे", "ta": "ஜே", "te": "జె", "ml": "ജെ"},
    "K": {"en": "K", "kn": "ಕೆ", "hi": "के", "ta": "கே", "te": "కె", "ml": "കെ"},
    "L": {"en": "L", "kn": "ಎಲ್", "hi": "एल", "ta": "எல்", "te": "ఎల్", "ml": "എൽ"},
    "N": {"en": "N", "kn": "ಎನ್", "hi": "एन", "ta": "என்", "te": "ఎన్", "ml": "എൻ"},
    "P": {"en": "P", "kn": "ಪಿ", "hi": "पी", "ta": "பி", "te": "పి", "ml": "പി"},
    "Q": {"en": "Q", "kn": "ಕ್ಯೂ", "hi": "क्यू", "ta": "க்யூ", "te": "క్యూ", "ml": "ക്യു"},
    "R": {"en": "R", "kn": "ಆರ್", "hi": "आर", "ta": "ஆர்", "te": "ఆర్", "ml": "ആർ"},
    "S": {"en": "S", "kn": "ಎಸ್", "hi": "एस", "ta": "எஸ்", "te": "ఎస్", "ml": "എസ്"},
    "U": {"en": "U", "kn": "ಯು", "hi": "यू", "ta": "யூ", "te": "యు", "ml": "യു"},
}

BLOCK_WORD_LOCAL: Dict[str, str] = {
    "en": "Block",
    "kn": "ಬ್ಲಾಕ್",
    "hi": "ब्लॉक",
    "ta": "பிளாக்",
    "te": "బ్లాక్",
    "ml": "ബ്ലോക്ക്",
}

# Localized road names matching seed_data.ROAD_GROUPS
ROAD_TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "Main Avenue": {
        "en": "Main Avenue",
        "kn": "ಮೇನ್ ಅವೆನ್ಯೂ",
        "hi": "मेन एवेन्यू",
        "ta": "மெயின் அவென்யூ",
        "te": "మెయిన్ అవెన్యూ",
        "ml": "മെയിൻ അവന്യൂ",
    },
    "Entry Road": {
        "en": "Entry Road",
        "kn": "ಪ್ರವೇಶ ರಸ್ತೆ",
        "hi": "प्रवेश मार्ग",
        "ta": "நுழைவு சாலை",
        "te": "ప్రవేశ రహదారి",
        "ml": "പ്രവേശന റോഡ്",
    },
    "Outer Ring Road": {
        "en": "Outer Ring Road",
        "kn": "ಹೊರ ವರ್ತುಲ ರಸ್ತೆ",
        "hi": "आउटर रिंग रोड",
        "ta": "வெளி வட்ட சாலை",
        "te": "ఔటర్ రింగ్ రోడ్",
        "ml": "ഔട്ടർ റിംഗ് റോഡ്",
    },
    "Football Court Road": {
        "en": "Football Court Road",
        "kn": "ಫುಟ್‌ಬಾಲ್ ಕೋರ್ಟ್ ರಸ್ತೆ",
        "hi": "फुटबॉल कोर्ट रोड",
        "ta": "கால்பந்து மைதான சாலை",
        "te": "ఫుట్‌బాల్ కోర్ట్ రోడ్",
        "ml": "ഫുട്ബോൾ കോർട്ട് റോഡ്",
    },
    "East Perimeter Road": {
        "en": "East Perimeter Road",
        "kn": "ಪೂರ್ವ ಪರಿಧಿ ರಸ್ತೆ",
        "hi": "पूर्वी परिधि मार्ग",
        "ta": "கிழக்கு சுற்று சாலை",
        "te": "తూర్పు పరిధి రహదారి",
        "ml": "കിഴക്കൻ പെരിമീറ്റർ റോഡ്",
    },
    "Hostel Road": {
        "en": "Hostel Road",
        "kn": "ಹಾಸ್ಟೆಲ್ ರಸ್ತೆ",
        "hi": "हॉस्टल रोड",
        "ta": "விடுதி சாலை",
        "te": "హాస్టల్ రోడ్",
        "ml": "ഹോസ്റ്റൽ റോഡ്",
    },
    "Fountain Circle": {
        "en": "Fountain Circle",
        "kn": "ಫೌಂಟೇನ್ ವೃತ್ತ",
        "hi": "फाउंटेन सर्कल",
        "ta": "நீரூற்று வட்டம்",
        "te": "ఫౌంటైన్ సర్కిల్",
        "ml": "ഫൗണ്ടൻ സർക്കിൾ",
    },
    "Lawn East Road": {
        "en": "Lawn East Road",
        "kn": "ಲಾನ್ ಪೂರ್ವ ರಸ್ತೆ",
        "hi": "लॉन ईस्ट रोड",
        "ta": "புல்வெளி கிழக்கு சாலை",
        "te": "లాన్ ఈస్ట్ రోడ్",
        "ml": "ലോൺ ഈസ്റ്റ് റോഡ്",
    },
    "Academic Spine Road": {
        "en": "Academic Spine Road",
        "kn": "ಅಕಾಡೆಮಿಕ್ ಸ್ಪೈನ್ ರಸ್ತೆ",
        "hi": "एकेडमिक स्पाइन रोड",
        "ta": "கல்வி மையச் சாலை",
        "te": "అకడమిక్ స్పైన్ రోడ్",
        "ml": "അക്കാദമിക് സ്പൈൻ റോഡ്",
    },
    "North Block Road": {
        "en": "North Block Road",
        "kn": "ಉತ್ತರ ಬ್ಲಾಕ್ ರಸ್ತೆ",
        "hi": "नॉर्थ ब्लॉक रोड",
        "ta": "வடக்கு பிளாக் சாலை",
        "te": "నార్త్ బ్లాక్ రోడ్",
        "ml": "നോർത്ത് ബ്ലോക്ക് റോഡ്",
    },
    "West Loop Road": {
        "en": "West Loop Road",
        "kn": "ಪಶ್ಚಿಮ ಲೂಪ್ ರಸ್ತೆ",
        "hi": "वेस्ट लूप रोड",
        "ta": "மேற்கு லூப் சாலை",
        "te": "వెస్ట్ లూప్ రోడ్",
        "ml": "വെസ്റ്റ് ലൂപ്പ് റോഡ്",
    },
    "East Loop Road": {
        "en": "East Loop Road",
        "kn": "ಪೂರ್ವ ಲೂಪ್ ರಸ್ತೆ",
        "hi": "ईस्ट लूप रोड",
        "ta": "கிழக்கு லூப் சாலை",
        "te": "ఈస్ట్ లూప్ రోడ్",
        "ml": "ഈസ്റ്റ് ലൂപ്പ് റോഡ്",
    },
    "Campus Footpath": {
        "en": "Campus Footpath",
        "kn": "ಕ್ಯಾಂಪಸ್ ನಡಿಗೆ ದಾರಿ",
        "hi": "कैंपस पैदल पथ",
        "ta": "வளாக நடைபாதை",
        "te": "క్యాంపస్ నడక దారి",
        "ml": "ക്യാമ്പസ് നടപ്പാത",
    },
    "Campus Road": {
        "en": "Campus Road",
        "kn": "ಕ್ಯಾಂಪಸ್ ರಸ್ತೆ",
        "hi": "कैंपस मार्ग",
        "ta": "வளாக சாலை",
        "te": "క్యాంపస్ రహదారి",
        "ml": "ക്യാമ്പസ് റോഡ്",
    },
}

# Localized place names aligned strictly to official CampusNode IDs in DB
NODE_NAME_TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "MG": {"en": "Main Gate", "kn": "ಮುಖ್ಯ ದ್ವಾರ", "hi": "मुख्य द्वार", "ta": "பிரதான வாயில்", "te": "ప్రధాన ద్వారం", "ml": "പ്രധാന കവാടം"},
    "EX": {"en": "Entry / Exit", "kn": "ಪ್ರವೇಶ ಮತ್ತು ನಿರ್ಗಮನ ದ್ವಾರ", "hi": "प्रवेश और निकास द्वार", "ta": "நுழைவு மற்றும் வெளியேறும் வழி", "te": "ప్రవేశ మరియు నిష్క్రమణ ద్వారం", "ml": "പ്രവേശന കവാടം"},
    "G2": {"en": "Gate 2", "kn": "ಗೇಟ್ 2", "hi": "गेट 2", "ta": "வாயில் 2", "te": "గేట్ 2", "ml": "ഗേറ്റ് 2"},
    "TRE": {"en": "East Entry Point", "kn": "ಪೂರ್ವ ಪ್ರವೇಶ ಬಿಂದು", "hi": "पूर्वी प्रवेश बिंदु", "ta": "கிழக்கு நுழைவு", "te": "తూర్పు ప్రవేశ మార్గం", "ml": "കിഴക്കൻ പ്രവേശനം"},
    "MR3": {"en": "North Entry Point", "kn": "ಉತ್ತರ ಪ್ರವೇಶ ಬಿಂದು", "hi": "उत्तरी प्रवेश बिंदु", "ta": "வடக்கு நுழைவு", "te": "ఉత్తర ప్రవేశ మార్గం", "ml": "വടക്കൻ പ്രവേശനം"},
    "TW2": {"en": "West Entry Point", "kn": "ಪಶ್ಚಿಮ ಪ್ರವೇಶ ಬಿಂದು", "hi": "पश्चिमी प्रवेश बिंदु", "ta": "மேற்கு நுழைவு", "te": "పశ్చిమ ప్రవేశ మార్గం", "ml": "പടിഞ്ഞാറൻ പ്രവേശനം"},
    "MSP": {"en": "Main Student Parking", "kn": "ಮುಖ್ಯ ವಿದ್ಯಾರ್ಥಿ ಪಾರ್ಕಿಂಗ್", "hi": "मुख्य छात्र पार्किंग", "ta": "முதன்மை மாணவர் வாகன நிறுத்துமிடம்", "te": "ప్రధాన విద్యార్థి పార్కింగ్", "ml": "പ്രധാന വിദ്യാർത്ഥി പാർക്കിംഗ്"},
    "VP": {"en": "Visitor Parking", "kn": "ಸಂದರ್ಶಕರ ಪಾರ್ಕಿಂಗ್", "hi": "आगंतुक पार्किंग", "ta": "பார்வையாளர் வாகன நிறுத்துமிடம்", "te": "సందర్శకుల పార్కింగ్", "ml": "സന്ദർശക പാർക്കിംഗ്"},
    "BP2": {"en": "Bus Point 2", "kn": "ಬಸ್ ನಿಲ್ದಾಣ 2", "hi": "बस पॉइंट 2", "ta": "பேருந்து நிறுத்தம் 2", "te": "బస్సు పాయింట్ 2", "ml": "ബസ് പോയിന്റ് 2"},
    "S2W": {"en": "Student 2-Wheeler Parking", "kn": "ವಿದ್ಯಾರ್ಥಿ ದ್ವಿಚಕ್ರ ಪಾರ್ಕಿಂಗ್", "hi": "छात्र दुपहिया पार्किंग", "ta": "மாணவர் இருசக்கர வாகன நிறுத்துமிடம்", "te": "విద్యార్థి ద్విచక్ర వాహన పార్కింగ్", "ml": "വിദ്യാർത്ഥി ഇരുചക്ര പാർക്കിംഗ്"},
    "P4W": {"en": "4-Wheeler Parking", "kn": "ನಾಲ್ಕು ಚಕ್ರ ಪಾರ್ಕಿಂಗ್", "hi": "चार पहिया पार्किंग", "ta": "நான்கு சக்கர வாகன நிறுத்துமிடம்", "te": "నాలుగు చక్రాల పార్కింగ్", "ml": "നാലുചക്ര പാർക്കിംഗ്"},
    "F2W": {"en": "Faculty 2-Wheeler Parking", "kn": "ಅಧ್ಯಾಪಕರ ದ್ವಿಚಕ್ರ ಪಾರ್ಕಿಂಗ್", "hi": "संकाय दुपहिया पार्किंग", "ta": "ஆசிரியர் இருசக்கர வாகன நிறுத்துமிடம்", "te": "అధ్యాపక ద్విచక్ర పార్కింగ్", "ml": "അധ്യാപക ഇരുചക്ര പാർക്കിംഗ്"},
    "F4W": {"en": "Faculty 4-Wheeler Parking", "kn": "ಅಧ್ಯಾಪಕರ ನಾಲ್ಕು ಚಕ್ರ ಪಾರ್ಕಿಂಗ್", "hi": "संकाय चार पहिया पार्किंग", "ta": "ஆசிரியர் நான்கு சக்கர வாகன நிறுத்துமிடம்", "te": "అధ్యాపక నాలుగు చక్రాల పార్కింగ్", "ml": "അധ്യാപക നാലുചക്ര പാർക്കിംഗ്"},
    "BB": {"en": "Bus Boarding", "kn": "ಬಸ್ ಹತ್ತುವ ಸ್ಥಳ", "hi": "बस बोर्डिंग स्थल", "ta": "பேருந்து ஏறும் இடம்", "te": "బస్సు ఎక్కే స్థలం", "ml": "ബസ് ബോർഡിംഗ്"},
    "FB": {"en": "Football Court", "kn": "ಫುಟ್‌ಬಾಲ್ ಮೈದಾನ", "hi": "फुटबॉल मैदान", "ta": "கால்பந்து மைதானம்", "te": "ఫుట్‌బాల్ మైదానం", "ml": "ഫുട്ബോൾ കോർട്ട്"},
    "BBC": {"en": "Basketball Court", "kn": "ಬ್ಯಾಸ್ಕೆಟ್‌ಬಾಲ್ ಮೈದಾನ", "hi": "बास्केटबॉल कोर्ट", "ta": "கூடைப்பந்து மைதானம்", "te": "బాస్కెట్‌బాల్ కోర్ట్", "ml": "ബാസ്കറ്റ്ബോൾ കോർട്ട്"},
    "VBL": {"en": "Volleyball Nets", "kn": "ವಾಲಿಬಾಲ್ ಮೈದಾನ", "hi": "वॉलीबॉल कोर्ट", "ta": "கைப்பந்து மைதானம்", "te": "వాలీబాల్ కోర్ట్", "ml": "വോളിബോൾ കോർട്ട്"},
    "CN": {"en": "Cricket Nets", "kn": "ಕ್ರಿಕೆಟ್ ನೆಟ್ಸ್", "hi": "क्रिकेट नेट्स", "ta": "கிரிக்கெட் வலைகள்", "te": "క్రికెట్ నెట్స్", "ml": "ക്രിക്കറ്റ് നെറ്റ്സ്"},
    "FT": {"en": "Fountain", "kn": "ಫೌಂಟೇನ್ ಕಾರಂಜಿ", "hi": "फाउंटेन", "ta": "நீரூற்று", "te": "ఫౌంటైన్", "ml": "ഫൗണ്ടൻ"},
    "PZ": {"en": "Central Plaza", "kn": "ಸೆಂಟ್ರಲ್ ಪ್ಲಾಜಾ", "hi": "सेंट्रल प्लाजा", "ta": "மையப் பிளாசா", "te": "సెంట్రల్ ప్లాజా", "ml": "സെൻട്രൽ പ്ലാസ"},
    "HM": {"en": "Hostel Mess", "kn": "ಹಾಸ್ಟೆಲ್ ಭೋಜನಶಾಲೆ", "hi": "हॉस्टल मेस", "ta": "விடுதி உணவகம்", "te": "హాస్టల్ మెస్", "ml": "ഹോസ്റ്റൽ മെസ്"},
    "ADM": {"en": "Admission Block", "kn": "ಪ್ರವೇಶ ವಿಭಾಗ", "hi": "प्रवेश भवन", "ta": "சேர்க்கை பிரிவு", "te": "ప్రవేశ విభాగం", "ml": "അഡ്മിഷൻ ബ്ലോക്ക്"},
    "REG": {"en": "Registrar's Office", "kn": "ಕುಲಸಚಿವರ ಕಚೇರಿ", "hi": "कुलसचिव कार्यालय", "ta": "பதிவாளர் அலுவலகம்", "te": "రిజిస్ట్రార్ కార్యాలయం", "ml": "രജിസ്ട്രാർ ഓഫീസ്"},
    "HR": {"en": "HR Block", "kn": "ಎಚ್‌ಆರ್ ಬ್ಲಾಕ್", "hi": "एचआर ब्लॉक", "ta": "எச்ஆர் பிளாக்", "te": "హెచ్ఆర్ బ్లాక్", "ml": "എച്ച്ആർ ബ്ലോക്ക്"},
    "FEE": {"en": "Fee Counter", "kn": "ಶುಲ್ಕ ಕೌಂಟರ್", "hi": "शुल्क काउंटर", "ta": "கட்டண கவுண்டர்", "te": "ఫీజు కౌంటర్", "ml": "ഫീസ് കൗണ്ടർ"},
    "LIB": {"en": "Central Library", "kn": "ಕೇಂದ್ರೀಯ ಗ್ರಂಥಾಲಯ", "hi": "केंद्रीय पुस्तकालय", "ta": "மத்திய நூலகம்", "te": "కేంద్ర గ్రంథాలయం", "ml": "കേന്ദ്ര ലൈബ്രറി"},
    "MED": {"en": "Medical Room", "kn": "ವೈದ್ಯಕೀಯ ಕೊಠಡಿ", "hi": "चिकित्सा कक्ष", "ta": "மருத்துவ அறை", "te": "వైద్య గది", "ml": "മെഡിക്കൽ റൂം"},
    "COE": {"en": "Controller of Examinations", "kn": "ಪರೀಕ್ಷಾ ನಿಯಂತ್ರಣ ಕಚೇರಿ", "hi": "परीक्षा नियंत्रक कार्यालय", "ta": "தேர்வு கட்டுப்பாட்டு அலுவலகம்", "te": "పరీక్షల నియంత్రణ కార్యాలయం", "ml": "പരീക്ഷാ കൺട്രോളർ ഓഫീസ്"},
    "DSA": {"en": "Student Affairs Lawn", "kn": "ವಿದ್ಯಾರ್ಥಿ ವ್ಯವಹಾರಗಳ ವಿಭಾಗ", "hi": "छात्र कार्य विभाग", "ta": "மாணவர் நல பிரிவு", "te": "విద్యార్థి వ్యవహారాల విభాగం", "ml": "വിദ്യാർത്ഥി കാര്യാലയം"},
    "MBA": {"en": "School of Management Block", "kn": "ನಿರ್ವಹಣಾ ಅಧ್ಯಯನ ವಿಭಾಗ", "hi": "प्रबंधन संकाय भवन", "ta": "மேலாண்மை கல்விப் பிரிவு", "te": "నిర్వహణ అధ్యయన విభాగం", "ml": "മാനേജ്മെന്റ് ബ്ലോക്ക്"},
    "AUD": {"en": "Main Auditorium", "kn": "ಮುಖ್ಯ ಸಭಾಂಗಣ", "hi": "मुख्य सभागार", "ta": "முதன்மை கலையரங்கம்", "te": "ప్రధాన సభామందిరం", "ml": "പ്രധാന ഓഡിറ്റോറിയം"},
    "OAT": {"en": "Open Air Theatre", "kn": "ತೆರೆದ ರಂಗಮಂದಿರ", "hi": "मुक्त आकाश रंगमंच", "ta": "திறந்தவெளி அரங்கம்", "te": "ఓపెన్ ఎయిర్ థియేటర్", "ml": "ഓപ്പൺ എയർ തിയേറ്റർ"},
    "ATM": {"en": "D Block ATM", "kn": "ಡಿ ಬ್ಲಾಕ್ ಎಟಿಎಂ", "hi": "डी ब्लॉक एटीएम", "ta": "டி பிளாக் ஏடிஎம்", "te": "డి బ్లాక్ ఏటీఎం", "ml": "ഡി ബ്ലോക്ക് എടിഎം"},
    "ATM2": {"en": "Central Plaza ATM", "kn": "ಸೆಂಟ್ರಲ್ ಪ್ಲಾಜಾ ಎಟಿಎಂ", "hi": "सेंट्रल प्लाजा एटीएम", "ta": "மையப் பிளாசா ஏடிஎம்", "te": "సెంట్రల్ ప్లాజా ఏటీఎం", "ml": "സെൻട്രൽ പ്ലാസ എടിഎം"},
    "FOOD1": {"en": "D Block Food Point", "kn": "ಡಿ ಬ್ಲಾಕ್ ಆಹಾರ ಕೇಂದ್ರ", "hi": "डी ब्लॉक फूड पॉइंट", "ta": "டி பிளாக் உணவகம்", "te": "డి బ్లాక్ ఆహార కేంద్రం", "ml": "ഡി ബ്ലോക്ക് ഫുഡ് പോയിന്റ്"},
    "FOOD2": {"en": "J Block Food Point", "kn": "ಜೆ ಬ್ಲಾಕ್ ಆಹಾರ ಕೇಂದ್ರ", "hi": "जे ब्लॉक फूड पॉइंट", "ta": "ஜே பிளாக் உணவகம்", "te": "జె బ్లాక్ ఆహార కేంద్రం", "ml": "ജെ ബ്ലോക്ക് ഫുഡ് പോയിന്റ്"},
    "FOOD3": {"en": "S Block Food Point", "kn": "ಎಸ್ ಬ್ಲಾಕ್ ಆಹಾರ ಕೇಂದ್ರ", "hi": "एस ब्लॉक फूड पॉइंट", "ta": "எஸ் பிளாக் உணவகம்", "te": "ఎస్ బ్లాక్ ఆహార కేంద్రం", "ml": "എസ് ബ്ലോക്ക് ഫുഡ് പോയിന്റ്"},
    "FOOD4": {"en": "Student Affairs Food Point", "kn": "ಡಿಎಸ್‌ಎ ಆಹಾರ ಕೇಂದ್ರ", "hi": "डीएसए फूड पॉइंट", "ta": "டிஎஸ்ஏ உணவகம்", "te": "డిఎస్‌ఎ ఆహార కేంద్రం", "ml": "ഡിഎസ്‌എ ഫുഡ് പോയിന്റ്"},
    "FOOD5": {"en": "Auditorium Food Point", "kn": "ಸಭಾಂಗಣ ಆಹಾರ ಕೇಂದ್ರ", "hi": "सभागार फूड पॉइंट", "ta": "கலையரங்க உணவகம்", "te": "ఆడిటోరియం ఆహార కేంద్రం", "ml": "ഓഡിറ്റോറിയം ഫുഡ് പോയിന്റ്"},
}

CATEGORY_LABELS: Dict[str, Dict[str, str]] = {
    "academic": {"en": "Academic Block", "kn": "ಶೈಕ್ಷಣಿಕ ವಿಭಾಗ", "hi": "शैक्षणिक भवन", "ta": "கல்விப் பிரிவு", "te": "విద్యా విభాగం", "ml": "അക്കാദമിക് ബ്ലോക്ക്"},
    "admin": {"en": "Administrative Office", "kn": "ಆಡಳಿತ ಕಚೇರಿ", "hi": "प्रशासनिक कार्यालय", "ta": "நிர்வாக அலுவலகம்", "te": "పరిపాలనా కార్యాలయం", "ml": "ഭരണകാര്യാലയം"},
    "gate_entry": {"en": "Campus Gate", "kn": "ಕ್ಯಾಂಪಸ್ ದ್ವಾರ", "hi": "कैंपस प्रवेश द्वार", "ta": "வளாக வாயில்", "te": "క్యాంపస్ ద్వారం", "ml": "ക്യാമ്പസ് കവാടം"},
    "parking": {"en": "Parking Area", "kn": "ಪಾರ್ಕಿಂಗ್ ವಲಯ", "hi": "पार्किंग क्षेत्र", "ta": "வாகன நிறுத்துமிடம்", "te": "పార్కింగ్ ప్రాంతం", "ml": "പാർക്കിംഗ് മേഖല"},
    "transport": {"en": "Bus Point", "kn": "ಬಸ್ ನಿಲ್ದಾಣ", "hi": "बस स्थान", "ta": "பேருந்து நிறுத்தம்", "te": "బస్సు స్టాప్", "ml": "ബസ് സ്റ്റോപ്പ്"},
    "food": {"en": "Food Facility", "kn": "ಆಹಾರ ಸೌಲಭ್ಯ", "hi": "भोजन सुविधा", "ta": "உணவு வசதி", "te": "ఆహార సౌకర్యం", "ml": "ഭക്ഷണ സൗകര്യം"},
    "medical": {"en": "Medical Centre", "kn": "ವೈದ್ಯಕೀಯ ಕೇಂದ್ರ", "hi": "चिकित्सा केंद्र", "ta": "மருத்துவ மையம்", "te": "వైద్య కేంద్రం", "ml": "മെഡിക്കൽ സെന്റർ"},
    "sports": {"en": "Sports Facility", "kn": "ಕ್ರೀಡಾ ಸೌಲಭ್ಯ", "hi": "खेल सुविधा", "ta": "விளையாட்டு வசதி", "te": "క్రీడా సౌకర్యం", "ml": "കായിക സൗകര്യം"},
    "facility": {"en": "Campus Facility", "kn": "ಕ್ಯಾಂಪಸ್ ಸೌಲಭ್ಯ", "hi": "कैंपस सुविधा", "ta": "வளாக வசதி", "te": "క్యాంపస్ సౌకర్యం", "ml": "ക്യാമ്പസ് സൗകര്യം"},
}

# Common browser STT recognition errors & phonetic campus location corrections
ASR_NORMALIZATION_RULES: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"\b(?:de\s+block|deblock|deepak\s+block|dee\s+block|d\s*[-]\s*block)\b", re.I), "D Block"),
    (re.compile(r"\b(?:l\s*[-]\s*block|el\s+block|hell\s+block|lblock|yell\s+block)\b", re.I), "L Block"),
    (re.compile(r"\b([efhjknpqrsu])\s*[-]\s*block\b", re.I), lambda m: f"{m.group(1).upper()} Block"),  # type: ignore[arg-type]
    (re.compile(r"\b(?:h\s+r\s+plaza|hr\s+plaza|h\.r\.?\s*block|h\s+r\s+block)\b", re.I), "HR Block"),
    (re.compile(r"\b(?:seminar\s+hall\s*(?:two|2|ii)|f\s*[-]\s*003)\b", re.I), "Seminar Hall 2"),
    (re.compile(r"\b(?:fountain\s+circle|water\s+fountain)\b", re.I), "Fountain"),
    (re.compile(r"\b(?:medical\s+cent(?:er|re)|campus\s+clinic|health\s+cent(?:er|re))\b", re.I), "Medical Room"),
    (re.compile(r"\b(?:student\s+(?:two|2)\s*wheeler(?:\s+parking)?|bike\s+parking)\b", re.I), "Student 2-Wheeler Parking"),
    (re.compile(r"\b(?:main\s+gate\s+way|front\s+gate|entrance\s+gate)\b", re.I), "Main Gate"),
    (re.compile(r"\b(?:bus\s+stand|bus\s+stop|shuttle\s+point)\b", re.I), "Bus Boarding"),
    (re.compile(r"\b(?:admissions?\s+(?:office|block|cell)|admission\s+centre)\b", re.I), "Admission Block"),
    (re.compile(r"\b(?:central\s+library|librari|reading\s+hall|krc)\b", re.I), "Library"),
]


def normalize_spoken_query(text: str) -> str:
    """Clean ASR transcript whitespace and normalize known campus phonetic variations."""
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    for pat, repl in ASR_NORMALIZATION_RULES:
        cleaned = pat.sub(repl, cleaned)  # type: ignore[arg-type]
    return cleaned.strip()


def localize_road_name(road_name: str, lang: str) -> str:
    if lang == "en":
        return road_name
    table = ROAD_TRANSLATIONS.get(road_name)
    if table and lang in table:
        return table[lang]
    return ROAD_TRANSLATIONS["Campus Footpath"].get(lang, road_name)


def localize_node_name(node_id: str, official_name: Optional[str], lang: str, for_speech: bool = False) -> str:
    """
    Return clean campus location names in the target language.
    - In Indic written text, keeps official academic block codes crisp alongside localized block word or preserves official names cleanly.
    - When `for_speech=True`, spells block letters phonetically in the target script so Indic TTS pronounces cleanly without language switching.
    """
    raw = official_name or node_id
    if lang == "en":
        return raw

    if node_id in BLOCK_LETTER_PHONETICS:
        if for_speech:
            letter = BLOCK_LETTER_PHONETICS[node_id].get(lang, node_id)
            blk_word = BLOCK_WORD_LOCAL.get(lang, "Block")
            return f"{letter} {blk_word}"
        return f"{node_id} {BLOCK_WORD_LOCAL.get(lang, 'Block')}"

    entry = NODE_NAME_TRANSLATIONS.get(node_id)
    if entry and lang in entry:
        return entry[lang]

    return raw


def localize_node_summary(node: CampusNode, bld: Optional[Building], lang: str) -> str:
    """Generate a grammatically natural description for any database node without English leakage."""
    name = localize_node_name(node.id, node.name, lang, for_speech=False)
    cat_label = CATEGORY_LABELS.get(node.category, CATEGORY_LABELS["facility"]).get(lang, "Campus Location")
    if lang == "en":
        return node.description or node.accessibility_info

    floors = bld.floors if bld else None
    has_lift = bld.has_lift if bld else False

    if floors:
        if lang == "kn":
            lift = "ಲಿಫ್ಟ್ ಮತ್ತು ಮೆಟ್ಟಿಲುಗಳ ಸೌಲಭ್ಯದೊಂದಿಗೆ" if has_lift else "ಮೆಟ್ಟಿಲುಗಳ ಸೌಲಭ್ಯದೊಂದಿಗೆ"
            return f"{name} ಪ್ರೆಸಿಡೆನ್ಸಿ ವಿಶ್ವವಿದ್ಯಾಲಯದ ಕ್ಯಾಂಪಸ್‌ನಲ್ಲಿರುವ {floors} ಮಹಡಿಗಳ {cat_label} ಆಗಿದ್ದು, {lift} ಸುಗಮ ಪ್ರವೇಶವನ್ನು ಹೊಂದಿದೆ."
        if lang == "hi":
            lift = "लिफ्ट और सीढ़ियों की सुविधा सहित" if has_lift else "सीढ़ियों की सुविधा सहित"
            return f"{name} प्रेसीडेंसी विश्वविद्यालय परिसर में {floors} मंजिलों वाला {cat_label} है, जहाँ {lift} सुगम प्रवेश उपलब्ध है।"
        if lang == "ta":
            lift = "லிஃப்ட் மற்றும் படிக்கட்டு வசதியுடன்" if has_lift else "படிக்கட்டு வசதியுடன்"
            return f"{name} பிரெசிடென்சி பல்கலைக்கழக வளாகத்தில் {floors} தளங்களைக் கொண்ட {cat_label} ஆகும்; {lift} எளிதான அணுகல் உள்ளது."
        if lang == "te":
            lift = "లిఫ్ట్ మరియు మెట్ల సౌకర్యంతో" if has_lift else "మెట్ల సౌకర్యంతో"
            return f"{name} ప్రెసిడెన్సీ యూనివర్సిటీ క్యాంపస్‌లో {floors} అంతస్తులు గల {cat_label}; {lift} సులభమైన ప్రవేశం ఉంది."
        if lang == "ml":
            lift = "ലിഫ്റ്റ്, പടിക്കെട്ട് സൗകര്യങ്ങളോടെ" if has_lift else "പടിക്കെട്ട് സൗകര്യത്തോടെ"
            return f"{name} പ്രസിഡൻസി യൂണിവേഴ്സിറ്റി ക്യാമ്പസിലെ {floors} നിലകളുള്ള {cat_label} ആണ്; {lift} പ്രവേശനം ലഭ്യമാണ്."

    if lang == "kn":
        return f"{name} ಪ್ರೆಸಿಡೆನ್ಸಿ ವಿಶ್ವವಿದ್ಯಾಲಯದ ಕ್ಯಾಂಪಸ್‌ನಲ್ಲಿರುವ ಪ್ರಮುಖ {cat_label} ಆಗಿದ್ದು, ಪಾದಚಾರಿ ಮಾರ್ಗದ ಮೂಲಕ ಸುಲಭವಾಗಿ ತಲುಪಬಹುದು."
    if lang == "hi":
        return f"{name} प्रेसीडेंसी विश्वविद्यालय परिसर में स्थित एक प्रमुख {cat_label} है, जहाँ पैदल मार्ग से आसानी से पहुँचा जा सकता है।"
    if lang == "ta":
        return f"{name} பிரெசிடென்சி பல்கலைக்கழக வளாகத்தில் உள்ள முக்கிய {cat_label} ஆகும்; நடைபாதை வழியாக எளிதாகச் செல்லலாம்."
    if lang == "te":
        return f"{name} ప్రెసిడెన్సీ యూనివర్సిటీ క్యాంపస్‌లో ఉన్న ముఖ్యమైన {cat_label}; నడక దారి ద్వారా సులభంగా చేరుకోవచ్చు."
    if lang == "ml":
        return f"{name} പ്രസിഡൻസി യൂണിവേഴ്സിറ്റി ക്യാമ്പസിലെ പ്രധാന {cat_label} ആണ്; നടപ്പാതയിലൂടെ എളുപ്പത്തിൽ എത്തിച്ചേരാം."
    return node.description or node.accessibility_info


def get_database_vocabulary_snapshot(db: Session) -> dict:
    """Return structured vocabulary metadata built strictly from database tables."""
    nodes = db.query(CampusNode).filter(CampusNode.name.isnot(None)).order_by(CampusNode.node_num.asc()).all()
    buildings = {b.id: b for b in db.query(Building).all()}
    parking = {p.id: p for p in db.query(ParkingLot).all()}
    locations = []
    for n in nodes:
        if n.is_restricted:
            continue
        locations.append({
            "id": n.id,
            "name": n.name,
            "category": n.category,
            "is_building": n.id in buildings,
            "is_parking": n.id in parking,
            "localized": {
                lang: localize_node_name(n.id, n.name, lang, for_speech=False)
                for lang in SUPPORTED_LANGUAGE_CODES
            },
        })
    return {
        "total_named_locations": len(locations),
        "languages": list(SUPPORTED_LANGUAGE_CODES),
        "locations": locations,
    }
