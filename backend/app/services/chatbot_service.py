"""Grounded Multilingual Campus Chatbot Service (RAG + Navigation Engine + Optional Backend LLM)."""

import json
import re
from typing import Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Building, CampusNode, ChatbotLog, KnowledgeEntry, UnansweredQuery
from .campus_vocabulary import localize_node_name, localize_node_summary, normalize_spoken_query
from .multilingual_service import (
    SUPPORTED_LANGUAGES,
    detect_intent,
    extract_from_to,
    find_place_ids,
)
from .navigation_service import calculate_routes, resolve_outdoor_location_id
from .translation_service import prepare_speech_text, validate_language_output

settings = get_settings()

TOPIC_TITLES: Dict[str, Dict[str, str]] = {
    "MAIN_GATE": {"en": "Main Gate & Entry Points", "kn": "ಮುಖ್ಯ ದ್ವಾರ ಮತ್ತು ಪ್ರವೇಶ ಬಿಂದುಗಳು", "hi": "मुख्य द्वार और प्रवेश बिंदु", "ta": "பிரதான வாயில் மற்றும் நுழைவுகள்", "te": "ప్రధాన ద్వారం మరియు ప్రవేశ మార్గాలు", "ml": "പ്രധാന കവാടവും പ്രവേശന പോയിന്റുകളും"},
    "ADMISSION_BLOCK": {"en": "Admission Block & Registrar's Office", "kn": "ಪ್ರವೇಶ ವಿಭಾಗ ಮತ್ತು ಕುಲಸಚಿವರ ಕಚೇರಿ", "hi": "प्रवेश भवन और कुलसचिव कार्यालय", "ta": "சேர்க்கை பிரிவு மற்றும் பதிவாளர் அலுவலகம்", "te": "ప్రవేశ విభాగం మరియు రిజిస్ట్రార్ కార్యాలయం", "ml": "അഡ്മിഷൻ ബ്ലോക്കും രജിസ്ട്രാർ ഓഫീസും"},
    "LIBRARY": {"en": "Central Library (Knowledge Resource Centre)", "kn": "ಕೇಂದ್ರೀಯ ಗ್ರಂಥಾಲಯ", "hi": "केंद्रीय पुस्तकालय", "ta": "மத்திய நூலகம்", "te": "కేంద్ర గ్రంథాలయం", "ml": "കേന്ദ്ര ലൈബ്രറി"},
    "AUDITORIUM": {"en": "Main Auditorium & O.A.T", "kn": "ಮುಖ್ಯ ಸಭಾಂಗಣ ಮತ್ತು ತೆರೆದ ರಂಗಮಂದಿರ", "hi": "मुख्य सभागार और मुक्त आकाश रंगमंच", "ta": "முதன்மை கலையரங்கம்", "te": "ప్రధాన సభామందిరం", "ml": "പ്രധാന ഓഡിറ്റോറിയം"},
    "FOOD_POINTS": {"en": "Campus Food Points", "kn": "ಕ್ಯಾಂಪಸ್ ಆಹಾರ ಕೇಂದ್ರಗಳು", "hi": "परिसर भोजन केंद्र", "ta": "வளாக உணவு மையங்கள்", "te": "క్యాంపస్ ఆహార కేంద్రాలు", "ml": "ക്യാമ്പസ് ഭക്ഷണ കേന്ദ്രങ്ങൾ"},
    "PARKING_ZONES": {"en": "Campus Parking Zones", "kn": "ಕ್ಯಾಂಪಸ್ ಪಾರ್ಕಿಂಗ್ ವಲಯಗಳು", "hi": "परिसर पार्किंग क्षेत्र", "ta": "வளாக வாகன நிறுத்துமிடங்கள்", "te": "క్యాంపస్ పార్కింగ్ ప్రాంతాలు", "ml": "ക്യാമ്പസ് പാർക്കിംഗ് മേഖലകൾ"},
    "MEDICAL_ROOM": {"en": "Medical Room (Manipal Hospitals Partnership)", "kn": "ವೈದ್ಯಕೀಯ ಕೊಠಡಿ", "hi": "चिकित्सा कक्ष", "ta": "மருத்துவ அறை", "te": "వైద్య గది", "ml": "മെഡിക്കൽ റൂം"},
    "SPORTS_FACILITIES": {"en": "Sports Courts & Grounds", "kn": "ಕ್ರೀಡಾ ಮೈದಾನಗಳು ಮತ್ತು ಸೌಲಭ್ಯಗಳು", "hi": "खेल मैदान और सुविधाएँ", "ta": "விளையாட்டு மைதானங்கள்", "te": "క్రీడా మైదానాలు మరియు సౌకర్యాలు", "ml": "കായിക മൈതാനങ്ങളും സൗകര്യങ്ങളും"},
    "FOUNTAIN_PLAZA": {"en": "Central Fountain & Plaza", "kn": "ಕೇಂದ್ರೀಯ ಫೌಂಟೇನ್ ಮತ್ತು ಪ್ಲಾಜಾ", "hi": "केंद्रीय फाउंटेन और प्लाजा", "ta": "மைய நீரூற்று மற்றும் பிளாசா", "te": "కేంద్ర ఫౌంటైన్ మరియు ప్లాజా", "ml": "കേന്ദ്ര ഫൗണ്ടനും പ്ലാസയും"},
    "HOSTEL_MESS": {"en": "Hostel Mess & Dining Hall", "kn": "ಹಾಸ್ಟೆಲ್ ಭೋಜನಶಾಲೆ", "hi": "हॉस्टल मेस और भोजनालय", "ta": "விடுதி உணவகம்", "te": "హాస్టల్ మెస్ మరియు భోజనశాల", "ml": "ഹോസ്റ്റൽ മെസ്"},
    "ATMS": {"en": "Campus ATMs", "kn": "ಕ್ಯಾಂಪಸ್ ಎಟಿಎಂಗಳು", "hi": "परिसर एटीएम", "ta": "வளாக ஏடிஎம்கள்", "te": "క్యాంపస్ ఏటీఎంలు", "ml": "ക്യാമ്പസ് എടിഎമ്മുകൾ"},
    "BUS_TRANSPORT": {"en": "University Shuttle & Bus Boarding", "kn": "ವಿಶ್ವವಿದ್ಯಾಲಯದ ಬಸ್ ಮತ್ತು ಶಟಲ್ ಸೇವೆ", "hi": "विश्वविद्यालय बस और शटल सेवा", "ta": "பல்கலைக்கழக பேருந்து சேவை", "te": "యూనివర్సిటీ బస్సు మరియు షటిల్ సేవ", "ml": "യൂണിവേഴ്സിറ്റി ബസ് സേവനം"},
    "ACADEMIC_BLOCKS": {"en": "Academic Blocks (D–U, HR, MBA, COE, DSA)", "kn": "ಶೈಕ್ಷಣಿಕ ಬ್ಲಾಕ್‌ಗಳು", "hi": "शैक्षणिक ब्लॉक", "ta": "கல்விப் பிரிவுகள்", "te": "విద్యా విభాగాలు", "ml": "അക്കാദമിക് ബ്ലോക്കുകൾ"},
    "DSA_AI_INFO": {"en": "DSA & AI/ML Routing Architecture", "kn": "ಮಾರ್ಗ ಲೆಕ್ಕಾಚಾರ ಮತ್ತು ಕೃತಕ ಬುದ್ಧಿಮತ್ತೆ ವ್ಯವಸ್ಥೆ", "hi": "मार्ग गणना और कृत्रिम बुद्धिमत्ता प्रणाली", "ta": "வழித்தடக் கணிப்பு மற்றும் செயற்கை நுண்ணறிவு அமைப்பு", "te": "మార్గ గణన మరియు కృత్రిమ మేధస్సు వ్యవస్థ", "ml": "വഴി കണക്കാക്കലും നിർമ്മിത ബുദ്ധി സംവിധാനവും"},
}

BOT_MESSAGES: Dict[str, Dict[str, str]] = {
    "en": {
        "nav_intro": "Here is the walkable route from **{src}** to **{dst}** ({dist} meters, about {time}, {turns} turn(s)):",
        "step_prefix": "Step {i}:",
        "voice_offer": "Voice guidance is ready. Click Speak Route or turn Voice On to listen.",
        "loc_header": "**{title}** ({node_name}): {desc}",
        "loc_dist": "From your current location (**{src}**), it is **{dist} meters** away (about {time} walk). Click Show Route on Map to navigate.",
        "unknown": (
            "I don't have verified Presidency University campus information for that specific question, so I won't guess. "
            "You can ask me about academic blocks (D–U, MBA, HR), Admission Block, Library, Food Points, Medical Room, ATMs, Parking, Buses, Sports Courts, or directions between any two campus locations."
        ),
        "tour": "Opening the 360 degree Immersive Campus Tour for Presidency University!",
        "sim": "Starting Live Walk Simulation on the campus map!",
        "indoor": "Opening the 3D indoor view for **{block}** to guide you to room **{room}**.",
        "visitor_outdoor_only": (
            "Visitor navigation is restricted to outdoor campus routes only — indoor classroom, academic block, and Auditorium access is limited to logged-in students, faculty, and staff. "
            "I can guide you to the outside entrance of **{block}**."
        ),
        "loc_current_f": "You are here – **F Block – Seminar Hall 2 (F-003)**. Campus walking directions start from the outdoor entrance of **F Block**. Ask me how to reach Library, D Block, Main Gate, Auditorium, or any campus facility!",
        "loc_current_other": "Your current starting location is **{src}**. Tell me where you want to go and I will calculate the walkable route!",
        "same_place": "You are already at **{dst}**! Pick a different destination to calculate a route.",
        "greeting": "Hello! Welcome to Presidency University Campus Connect. How can I help you navigate campus blocks, facilities, parking, or food points today?",
        "thanks": "You are welcome! Feel free to ask anytime if you need walking directions or campus information.",
    },
    "kn": {
        "nav_intro": "**{src}** ನಿಂದ **{dst}** ಗೆ ನಡಿಗೆ ಮಾರ್ಗ ({dist} ಮೀಟರ್, ಸುಮಾರು {time}, {turns} ತಿರುವುಗಳು):",
        "step_prefix": "ಹಂತ {i}:",
        "voice_offer": "ಧ್ವನಿ ಮಾರ್ಗದರ್ಶನ ಸಿದ್ಧವಾಗಿದೆ. ದಿಕ್ಕುಗಳನ್ನು ಕೇಳಲು ಧ್ವನಿ ಬಟನ್ ಒತ್ತಿರಿ.",
        "loc_header": "**{title}**: {desc}",
        "loc_dist": "ನಿಮ್ಮ ಪ್ರಸ್ತುತ ಸ್ಥಳವಾದ **{src}** ನಿಂದ ಇದು **{dist} ಮೀಟರ್** ದೂರದಲ್ಲಿದೆ (ಸುಮಾರು {time} ನಡಿಗೆ).",
        "unknown": (
            "ಈ ನಿರ್ದಿಷ್ಟ ಪ್ರಶ್ನೆಗೆ ನನ್ನ ಬಳಿ ಪರಿಶೀಲಿಸಿದ ಪ್ರೆಸಿಡೆನ್ಸಿ ವಿಶ್ವವಿದ್ಯಾಲಯದ ಮಾಹಿತಿ ಇಲ್ಲ, ಆದ್ದರಿಂದ ನಾನು ಊಹಿಸುವುದಿಲ್ಲ. "
            "ನೀವು ಶೈಕ್ಷಣಿಕ ಬ್ಲಾಕ್‌ಗಳು, ಗ್ರಂಥಾಲಯ, ಆಹಾರ ಕೇಂದ್ರಗಳು, ವೈದ್ಯಕೀಯ ಕೊಠಡಿ, ಪಾರ್ಕಿಂಗ್, ಬಸ್‌ಗಳು ಅಥವಾ ಕ್ರೀಡಾ ಸೌಲಭ್ಯಗಳ ಬಗ್ಗೆ ಕೇಳಬಹುದು."
        ),
        "tour": "ಪ್ರೆಸಿಡೆನ್ಸಿ ವಿಶ್ವವಿದ್ಯಾಲಯದ 360 ಡಿಗ್ರಿ ವರ್ಚುವಲ್ ಕ್ಯಾಂಪಸ್ ಪ್ರವಾಸವನ್ನು ತೆರೆಯಲಾಗುತ್ತಿದೆ.",
        "sim": "ಕ್ಯಾಂಪಸ್ ನಕ್ಷೆಯಲ್ಲಿ ಲೈವ್ ನಡಿಗೆ ಸಿಮ್ಯುಲೇಶನ್ ಪ್ರಾರಂಭಿಸಲಾಗುತ್ತಿದೆ.",
        "indoor": "**{block}** ಒಳಾಂಗಣ 3D ನೋಟವನ್ನು ತೆರೆಯಲಾಗುತ್ತಿದೆ — ಕೊಠಡಿ **{room}**.",
        "visitor_outdoor_only": "ಸಂದರ್ಶಕರ ಮಾರ್ಗದರ್ಶನವು ಹೊರಗಿನ ಕ್ಯಾಂಪಸ್ ದಾರಿಗಳಿಗೆ ಮಾತ್ರ ಸೀಮಿತವಾಗಿದೆ; ಒಳಾಂಗಣ ಕೊಠಡಿಗಳು ಮತ್ತು ಸಭಾಂಗಣದ ಪ್ರವೇಶವು ಲಾಗಿನ್ ಆದ ವಿದ್ಯಾರ್ಥಿಗಳು ಮತ್ತು ಅಧ್ಯಾಪಕರಿಗೆ ಮಾತ್ರ ಲಭ್ಯವಿದೆ. **{block}** ಹೊರಗಿನ ಪ್ರವೇಶದ್ವಾರದ ದಾರಿ ಇಲ್ಲಿದೆ.",
        "loc_current_f": "ನೀವು ಈಗ **ಎಫ್ ಬ್ಲಾಕ್ — ಸೆಮಿನಾರ್ ಹಾಲ್ 2** ಸ್ಥಳದಲ್ಲಿ ಇದ್ದೀರಿ. ನಿಮ್ಮ ನಡಿಗೆ ದಾರಿಗಳು **ಎಫ್ ಬ್ಲಾಕ್** ಹೊರಗಿನ ಪ್ರವೇಶದ್ವಾರದಿಂದ ಪ್ರಾರಂಭವಾಗುತ್ತವೆ. ಗ್ರಂಥಾಲಯ, ಡಿ ಬ್ಲಾಕ್ ಅಥವಾ ಸಭಾಂಗಣಕ್ಕೆ ದಾರಿ ಕೇಳಿ.",
        "loc_current_other": "ನಿಮ್ಮ ಪ್ರಸ್ತುತ ಆರಂಭಿಕ ಸ್ಥಳ **{src}** ಆಗಿದೆ. ನೀವು ತಲುಪಬೇಕಾದ ಸ್ಥಳವನ್ನು ಕೇಳಿ.",
        "same_place": "ನೀವು ಈಗಾಗಲೇ **{dst}** ನಲ್ಲಿ ಇದ್ದೀರಿ. ದಯವಿಟ್ಟು ಬೇರೆ ಸ್ಥಳವನ್ನು ಆಯ್ಕೆಮಾಡಿ.",
        "greeting": "ನಮಸ್ಕಾರ! ಪ್ರೆಸಿಡೆನ್ಸಿ ವಿಶ್ವವಿದ್ಯಾಲಯ ಕ್ಯಾಂಪಸ್ ಸಹಾಯಕಕ್ಕೆ ಸ್ವಾಗತ. ಬ್ಲಾಕ್‌ಗಳು, ಗ್ರಂಥಾಲಯ, ಪಾರ್ಕಿಂಗ್ ಅಥವಾ ದಾರಿಗಳ ಬಗ್ಗೆ ಕೇಳಿ.",
        "thanks": "ಧನ್ಯವಾದಗಳು! ಕ್ಯಾಂಪಸ್ ದಿಕ್ಕುಗಳು ಅಥವಾ ಸೌಲಭ್ಯಗಳ ಮಾಹಿತಿ ಬೇಕಿದ್ದರೆ ಯಾವಾಗ ಬೇಕಾದರೂ ಕೇಳಿ.",
    },
    "hi": {
        "nav_intro": "**{src}** से **{dst}** तक पैदल मार्ग ({dist} मीटर, लगभग {time}, {turns} मोड़):",
        "step_prefix": "चरण {i}:",
        "voice_offer": "वॉइस मार्गदर्शन तैयार है। निर्देश सुनने के लिए आवाज़ सुनें बटन दबाएँ।",
        "loc_header": "**{title}**: {desc}",
        "loc_dist": "आपके वर्तमान स्थान **{src}** से यह **{dist} मीटर** दूर है (लगभग {time} पैदल)।",
        "unknown": (
            "मेरे पास इस विशेष प्रश्न के लिए सत्यापित प्रेसीडेंसी विश्वविद्यालय जानकारी उपलब्ध नहीं है, इसलिए मैं अनुमान नहीं लगाऊँगा। "
            "आप मुझसे शैक्षणिक ब्लॉक, केंद्रीय पुस्तकालय, भोजन केंद्र, चिकित्सा कक्ष, पार्किंग, बस या खेल सुविधाओं और रास्तों के बारे में पूछ सकते हैं।"
        ),
        "tour": "प्रेसीडेंसी विश्वविद्यालय का 360 डिग्री वर्चुअल कैंपस टूर खोला जा रहा है।",
        "sim": "परिसर मानचित्र पर लाइव पैदल सिमुलेशन शुरू किया जा रहा है।",
        "indoor": "**{block}** का 3D इनडोर दृश्य खोला जा रहा है — कमरा **{room}**।",
        "visitor_outdoor_only": "आगंतुक मार्गदर्शन केवल बाहरी परिसर मार्गों तक सीमित है; कक्षाओं, शैक्षणिक ब्लॉक और सभागार का आंतरिक प्रवेश केवल लॉग-इन छात्रों और संकाय के लिए उपलब्ध है। **{block}** के बाहरी प्रवेश द्वार का मार्ग यहाँ दिया गया है।",
        "loc_current_f": "आप इस समय **एफ ब्लॉक — सेमिनार हॉल 2** पर हैं। आपके पैदल मार्ग **एफ ब्लॉक** के बाहरी प्रवेश द्वार से शुरू होते हैं। पुस्तकालय, डी ब्लॉक या मुख्य द्वार के लिए रास्ता पूछें।",
        "loc_current_other": "आपका वर्तमान प्रारंभिक स्थान **{src}** है। किसी भी गंतव्य तक पैदल मार्ग जानने के लिए पूछें।",
        "same_place": "आप पहले से ही **{dst}** पर हैं। मार्ग देखने के लिए कोई अन्य गंतव्य चुनें।",
        "greeting": "नमस्ते! प्रेसीडेंसी विश्वविद्यालय कैंपस सहायक में आपका स्वागत है। आप किसी भी ब्लॉक, पुस्तकालय, पार्किंग या रास्ते के बारे में पूछ सकते हैं।",
        "thanks": "आपका स्वागत है! परिसर में दिशा-निर्देश या अन्य जानकारी के लिए कभी भी पूछें।",
    },
    "ta": {
        "nav_intro": "**{src}** முதல் **{dst}** வரை நடைபாதை வழி ({dist} மீட்டர், சுமார் {time}, {turns} திருப்பங்கள்):",
        "step_prefix": "படி {i}:",
        "voice_offer": "குரல் வழிகாட்டல் தயாராக உள்ளது. கேட்க குரல் பொத்தானை அழுத்தவும்.",
        "loc_header": "**{title}**: {desc}",
        "loc_dist": "உங்கள் தற்போதைய இடமான **{src}** இலிருந்து இது **{dist} மீட்டர்** தொலைவில் உள்ளது (சுமார் {time} நடை).",
        "unknown": (
            "இந்தக் கேள்விக்கான சரிபார்க்கப்பட்ட பல்கலைக்கழகத் தகவல் என்னிடம் இல்லை; எனவே தவறான தகவலைக் கூற மாட்டேன். "
            "கல்விப் பிரிவுகள், நூலகம், உணவு மையங்கள், மருத்துவ அறை, பார்க்கிங், பேருந்து மற்றும் விளையாட்டு வசதிகள் பற்றி கேளுங்கள்."
        ),
        "tour": "பிரெசிடென்சி பல்கலைக்கழக 360 டிகிரி மெய்நிகர் வளாக சுற்றுலா திறக்கப்படுகிறது.",
        "sim": "வளாக வரைபடத்தில் நேரடி நடை உருவகப்படுத்துதல் தொடங்கப்படுகிறது.",
        "indoor": "**{block}** உள் 3D காட்சி திறக்கப்படுகிறது — அறை **{room}**.",
        "visitor_outdoor_only": "பார்வையாளர் வழிகாட்டல் வெளிப்புற வளாகப் பாதைகளுக்கு மட்டுமே; வகுப்பறைகள் மற்றும் அரங்கத்தின் உட்புற அணுகல் உள்நுழைந்த மாணவர்கள் மற்றும் ஆசிரியர்களுக்கு மட்டுமே. **{block}** வெளிப்புற நுழைவாயிலுக்கான வழி இங்கே உள்ளது.",
        "loc_current_f": "நீங்கள் இப்போது **எஃப் பிளாக் — செமினார் ஹால் 2** இடத்தில் உள்ளீர்கள். உங்கள் நடைபாதை வழிகள் **எஃப் பிளாக்** வெளிப்புற நுழைவாயிலில் இருந்து தொடங்கும். நூலகம் அல்லது டி பிளாக் வழி கேட்கவும்.",
        "loc_current_other": "உங்கள் தற்போதைய தொடக்க இடம் **{src}** ஆகும். எந்த இடத்திற்கும் வழி கேட்கலாம்.",
        "same_place": "நீங்கள் ஏற்கனவே **{dst}** இல் உள்ளீர்கள். வேறு இடத்தைத் தேர்ந்தெடுக்கவும்.",
        "greeting": "வணக்கம்! பிரெசிடென்சி பல்கலைக்கழக வளாக உதவியாளருக்கு வரவேற்கிறோம். கல்விப் பிரிவுகள், நூலகம், பார்க்கிங் அல்லது வழிகள் பற்றி கேளுங்கள்.",
        "thanks": "நன்றி! வளாக வழிகாட்டல் அல்லது வசதிகள் குறித்து எப்போது வேண்டுமானாலும் கேட்கலாம்.",
    },
    "te": {
        "nav_intro": "**{src}** నుండి **{dst}** కు నడక మార్గం ({dist} మీటర్లు, సుమారు {time}, {turns} మలుపులు):",
        "step_prefix": "దశ {i}:",
        "voice_offer": "వాయిస్ మార్గదర్శనం సిద్ధంగా ఉంది. వినడానికి వాయిస్ బటన్ నొక్కండి.",
        "loc_header": "**{title}**: {desc}",
        "loc_dist": "మీ ప్రస్తుత స్థానం **{src}** నుండి ఇది **{dist} మీటర్లు** దూరంలో ఉంది (సుమారు {time} నడక).",
        "unknown": (
            "ఈ నిర్దిష్ట ప్రశ్నకు ధృవీకరించబడిన యూనివర్సిటీ సమాచారం నా వద్ద లేదు, కాబట్టి నేను ఊహించి చెప్పను. "
            "మీరు అకడమిక్ బ్లాక్‌లు, గ్రంథాలయం, ఆహార కేంద్రాలు, వైద్య గది, పార్కింగ్, బస్సులు లేదా క్రీడా సౌకర్యాల గురించి అడగవచ్చు."
        ),
        "tour": "ప్రెసిడెన్సీ యూనివర్సిటీ 360 డిగ్రీల వర్చువల్ క్యాంపస్ టూర్ తెరవబడుతోంది.",
        "sim": "క్యాంపస్ మ్యాప్‌పై లైవ్ వాక్ సిమ్యులేషన్ ప్రారంభించబడుతోంది.",
        "indoor": "**{block}** ఇండోర్ 3D వీక్షణ తెరవబడుతోంది — గది **{room}**.",
        "visitor_outdoor_only": "సందర్శకుల మార్గదర్శనం బయటి క్యాంపస్ దారులకు మాత్రమే పరిమితం; తరగతి గదులు మరియు ఆడిటోరియం లోపలి ప్రవేశం లాగిన్ అయిన విద్యార్థులు మరియు అధ్యాపకులకు మాత్రమే అందుబాటులో ఉంటుంది. **{block}** బయటి ప్రవేశ ద్వారం మార్గం ఇక్కడ ఉంది.",
        "loc_current_f": "మీరు ప్రస్తుతం **ఎఫ్ బ్లాక్ — సెమినార్ హాల్ 2** వద్ద ఉన్నారు. మీ నడక దారులు **ఎఫ్ బ్లాక్** బయటి ప్రవేశ ద్వారం నుండి ప్రారంభమవుతాయి. గ్రంథాలయం లేదా డి బ్లాక్ దారి అడగండి.",
        "loc_current_other": "మీ ప్రస్తుత ప్రారంభ స్థానం **{src}**. ఏదైనా గమ్యస్థానానికి దారి అడగండి.",
        "same_place": "మీరు ఇప్పటికే **{dst}** వద్ద ఉన్నారు. మరొక గమ్యస్థానాన్ని ఎంచుకోండి.",
        "greeting": "నమస్కారం! ప్రెసిడెన్సీ యూనివర్సిటీ క్యాంపస్ సహాయకునికి స్వాగతం. బ్లాక్‌లు, గ్రంథాలయం, పార్కింగ్ లేదా దారుల గురించి అడగండి.",
        "thanks": "ధన్యవాదాలు! క్యాంపస్ దిశలు లేదా సౌకర్యాల సమాచారం కోసం ఎప్పుడైనా అడగవచ్చు.",
    },
    "ml": {
        "nav_intro": "**{src}** മുതൽ **{dst}** വരെയുള്ള നടത്ത വഴി ({dist} മീറ്റർ, ഏകദേശം {time}, {turns} തിരിവുകൾ):",
        "step_prefix": "ഘട്ടം {i}:",
        "voice_offer": "വോയ്‌സ് നിർദ്ദേശങ്ങൾ തയ്യാറാണ്. കേൾക്കാൻ ശബ്ദം കേൾക്കുക ബട്ടൺ അമർത്തുക.",
        "loc_header": "**{title}**: {desc}",
        "loc_dist": "നിങ്ങളുടെ നിലവിലെ സ്ഥലമായ **{src}** എന്നതിൽ നിന്ന് ഇത് **{dist} മീറ്റർ** അകലെയാണ് (ഏകദേശം {time} നടത്തം).",
        "unknown": (
            "ഈ ചോദ്യത്തിന് പരിശോധിച്ച ക്യാമ്പസ് വിവരങ്ങൾ എന്റെ പക്കലില്ല, അതിനാൽ ഞാൻ ഊഹിച്ചു പറയുന്നില്ല. "
            "അക്കാദമിക് ബ്ലോക്കുകൾ, ലൈബ്രറി, ഭക്ഷണ കേന്ദ്രങ്ങൾ, മെഡിക്കൽ റൂം, പാർക്കിംഗ്, ബസുകൾ, കായിക സൗകര്യങ്ങൾ എന്നിവയെക്കുറിച്ച് ചോദിക്കാം."
        ),
        "tour": "പ്രസിഡൻസി യൂണിവേഴ്സിറ്റി 360 ഡിഗ്രി വെർച്വൽ ക്യാമ്പസ് ടൂർ തുറക്കുന്നു.",
        "sim": "ക്യാമ്പസ് മാപ്പിൽ ലൈവ് വാക്ക് സിമുലേഷൻ ആരംഭിക്കുന്നു.",
        "indoor": "**{block}** ഇൻഡോർ 3D കാഴ്ച തുറക്കുന്നു — മുറി **{room}**.",
        "visitor_outdoor_only": "സന്ദർശകർക്കുള്ള വഴികാട്ടി പുറത്തെ ക്യാമ്പസ് പാതകളിൽ മാത്രം പരിമിതപ്പെടുത്തിയിരിക്കുന്നു; ക്ലാസ് മുറികളിലും ഓഡിറ്റോറിയത്തിനകത്തുമുള്ള പ്രവേശനം ലോഗിൻ ചെയ്ത വിദ്യാർത്ഥികൾക്കും അധ്യാപകർക്കും മാത്രമാണ്. **{block}** പുറം കവാടത്തിലേക്കുള്ള വഴി ഇതാ.",
        "loc_current_f": "നിങ്ങൾ ഇപ്പോൾ **എഫ് ബ്ലോക്ക് — സെമിനാർ ഹാൾ 2** എന്ന സ്ഥലത്താണ്. നിങ്ങളുടെ നടത്ത വഴികൾ **എഫ് ബ്ലോക്ക്** പുറം കവാടത്തിൽ നിന്നാണ് ആരംഭിക്കുന്നത്. ലൈബ്രറിയിലേക്കോ ഡി ബ്ലോക്കിലേക്കോ വഴി ചോദിക്കാം.",
        "loc_current_other": "നിങ്ങളുടെ നിലവിലെ തുടക്ക സ്ഥലം **{src}** ആണ്. പോകേണ്ട സ്ഥലത്തെക്കുറിച്ച് ചോദിക്കാം.",
        "same_place": "നിങ്ങൾ ഇതിനകം **{dst}** എന്ന സ്ഥലത്താണ്. മറ്റൊരു ലക്ഷ്യസ്ഥാനം തിരഞ്ഞെടുക്കുക.",
        "greeting": "നമസ്കാരം! പ്രസിഡൻസി യൂണിവേഴ്സിറ്റി ക്യാമ്പസ് അസിസ്റ്റന്റിലേക്ക് സ്വാഗതം. ബ്ലോക്കുകൾ, ലൈബ്രറി, പാർക്കിംഗ്, വഴികൾ എന്നിവയെക്കുറിച്ച് ചോദിക്കാം.",
        "thanks": "നന്ദി! ക്യാമ്പസ് വഴികളോ സൗകര്യങ്ങളോ അറിയാൻ എപ്പോൾ വേണമെങ്കിലും ചോദിക്കാം.",
    },
}


def _kb_title_in_lang(entry: KnowledgeEntry, lang: str) -> str:
    if lang == "en":
        return entry.title
    tmap = TOPIC_TITLES.get(entry.topic_key)
    if tmap and lang in tmap:
        return tmap[lang]
    return entry.title


def _kb_text_in_lang(entry: KnowledgeEntry, db: Session, lang: str) -> str:
    if lang == "en":
        return entry.content_en
    try:
        tr = json.loads(entry.translations_json or "{}")
        if lang in tr and tr[lang].strip():
            return tr[lang].strip()
    except Exception:
        pass
    # Safe localized node fallback when an admin-added KB entry lacks translation in `lang`
    if entry.node_id:
        node = db.query(CampusNode).filter(CampusNode.id == entry.node_id).first()
        bld = db.query(Building).filter(Building.id == entry.node_id).first()
        if node:
            return localize_node_summary(node, bld, lang)
    return entry.content_en


INDIC_KB_TOPIC_KEYWORDS: Dict[str, tuple[str, ...]] = {
    "MAIN_GATE": ("ಮುಖ್ಯ ದ್ವಾರ", "ಮೇನ್ ಗೇಟ್", "मुख्य द्वार", "मेन गेट", "பிரதான வாயில்", "மெயின் கேட்", "ప్రధాన ద్వారం", "మెయిన్ గేట్", "പ്രധാന കവാടം", "മെയിൻ ഗേറ്റ്"),
    "ADMISSION_BLOCK": ("ಪ್ರವೇಶ", "ಅಡ್ಮಿಷನ್", "प्रवेश", "एडमिशन", "சேர்க்கை", "அட்மிஷன்", "ప్రవేశ", "అడ్మిషన్", "അഡ്മിഷൻ"),
    "LIBRARY": ("ಗ್ರಂಥಾಲಯ", "ಲೈಬ್ರರಿ", "ಪುಸ್ತಕ", "पुस्तकालय", "लाइब्रेरी", "किताब", "நூலகம்", "லைப்ரரி", "గ్రంథాలయం", "లైబ్రరీ", "ലൈബ്രറി", "ഗ്രന്ഥശാല"),
    "AUDITORIUM": ("ಸಭಾಂಗಣ", "ಆಡಿಟೋರಿಯಂ", "सभागार", "ऑडिटोरियम", "கலையரங்கம்", "ஆடிட்டோரியம்", "సభామందిరం", "ఆడిటోరియం", "ഓഡിറ്റോറിയം"),
    "FOOD_POINTS": ("ಆಹಾರ", "ಫುಡ್", "ಕ್ಯಾಂಟೀನ್", "भोजन", "फूड", "कैंटीन", "खाना", "உணவு", "உணவகம்", "கேண்டீன்", "ஃபுட்", "ఆహార", "ఫుడ్", "క్యాంటీన్", "ഭക്ഷണ", "ഫുഡ്", "കാന്റീൻ"),
    "PARKING_ZONES": ("ಪಾರ್ಕಿಂಗ್", "ವಾಹನ ನಿಲುಗಡೆ", "पार्किंग", "बाइक", "कार", "பார்க்கிங்", "வாகன", "పార్కింగ్", "వాహన", "പാർക്കിംഗ്", "വാഹന"),
    "MEDICAL_ROOM": ("ವೈದ್ಯಕೀಯ", "ಮೆಡಿಕಲ್", "ಆಸ್ಪತ್ರೆ", "चिकित्सा", "मेडिकल", "अस्पताल", "डॉक्टर", "மருத்துவ", "ஆம்புலன்ஸ்", "వైద్య", "మెడికల్", "ആശുപത്രി", "മെഡിക്കൽ"),
    "SPORTS_FACILITIES": ("ಕ್ರೀಡಾ", "ಫುಟ್ಬಾಲ್", "ಬ್ಯಾಸ್ಕೆಟ್", "ಕ್ರಿಕೆಟ್", "ವಾಲಿಬಾಲ್", "खेल", "फुटबॉल", "बास्केटबॉल", "क्रिकेट", "விளையாட்டு", "கால்பந்து", "கிரிக்கெட்", "క్రీడా", "ఫుట్‌బాల్", "క్రికెట్", "കായിക", "ഫുട്ബോൾ", "ക്രിക്കറ്റ്"),
    "FOUNTAIN_PLAZA": ("ಫೌಂಟೇನ್", "ಕಾರಂಜಿ", "ಪ್ಲಾಜಾ", "फाउंटेन", "फव्वारा", "प्लाजा", "நீரூற்று", "ஃபவுண்டைன்", "ఫౌంటైన్", "ప్లాజా", "ഫൗണ്ടൻ", "പ്ലാസ"),
    "HOSTEL_MESS": ("ಹಾಸ್ಟೆಲ್", "ಮೆಸ್", "ಭೋಜನ", "हॉस्टल", "मेस", "விடுதி", "மெஸ்", "హాస్టల్", "మెస్", "ഹോസ്റ്റൽ", "മെസ്"),
    "ATMS": ("ಎಟಿಎಂ", "ಬ್ಯಾಂಕ್", "एटीएम", "बैंक", "ஏடிஎம்", "வங்கி", "ఏటీఎం", "బ్యాంక్", "എടിഎം", "ബാങ്ക്"),
    "BUS_TRANSPORT": ("ಬಸ್", "ಶಟಲ್", "बस", "शटल", "பேருந்து", "பஸ்", "బస్సు", "షటిల్", "ബസ്", "ഷട്ടിൽ"),
    "ACADEMIC_BLOCKS": ("ಶೈಕ್ಷಣಿಕ", "ಬ್ಲಾಕ್", "शैक्षणिक", "ब्लॉक", "கல்விப்", "பிளாக்", "విద్యా", "బ్లాక్", "അക്കാദമിക്", "ബ്ലോക്ക്"),
    "DSA_AI_INFO": ("ಡೈಕ್ಸ್ಟ್ರಾ", "ಅಲ್ಗಾರಿದಮ್", "एल्गोरिदम", "அல்காரிதம்", "అల్గారిథమ్", "അൽഗോരിതം"),
}


def _retrieve_kb_entries(db: Session, query: str, matched_ids: List[str]) -> List[KnowledgeEntry]:
    entries = db.query(KnowledgeEntry).all()
    q_low = query.lower()
    stopwords = {"campus", "university", "presidency", "block", "blocks", "zone", "zones", "points", "point", "room", "open", "main"}
    scored: List[tuple[int, KnowledgeEntry]] = []
    for e in entries:
        score = 0
        if e.node_id and e.node_id in matched_ids:
            score += 10
        kws = [k.strip().lower() for k in (e.keywords or "").split(",") if k.strip()]
        for kw in kws:
            if re.search(rf"\b{re.escape(kw)}\b", q_low):
                score += 5
        # Match native-script topic keywords so non-English facility questions retrieve KB facts cleanly
        for indic_kw in INDIC_KB_TOPIC_KEYWORDS.get(e.topic_key, ()):
            if indic_kw in q_low:
                score += 6
        if e.title:
            title_tokens = [
                re.sub(r"[^a-z0-9]", "", tok)
                for tok in e.title.lower().split()
            ]
            for tok in title_tokens:
                if len(tok) > 4 and tok not in stopwords and re.search(rf"\b{re.escape(tok)}\b", q_low):
                    score += 3
        if score >= 5:
            scored.append((score, e))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [e for _, e in scored[:3]]


def _try_llm_polish(
    query: str,
    lang: str,
    facts_context: str,
    fallback_answer: str,
) -> str:
    """Optional backend-only LLM polish strictly constrained by retrieved facts."""
    lang_name = SUPPORTED_LANGUAGES.get(lang, SUPPORTED_LANGUAGES["en"])["name"]
    system_prompt = (
        "You are the Presidency University Campus Connect 3D Assistant. "
        f"Respond strictly in {lang_name}. Use ONLY the verified campus facts and calculated route details below. "
        "NEVER invent campus buildings, coordinates, distances, or facilities. Keep the answer helpful, clear, and concise."
    )
    user_prompt = f"Verified Facts & Route:\n{facts_context}\n\nUser Question: {query}"

    if settings.GEMINI_API_KEY:
        try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
            )
            resp = httpx.post(
                url,
                json={
                    "system_instruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": {"temperature": 0.2, "maxOutputTokens": 420},
                },
                timeout=8.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                txt = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                    .strip()
                )
                if txt:
                    return txt
        except Exception:
            pass

    if settings.OPENAI_API_KEY:
        try:
            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={
                    "model": settings.OPENAI_MODEL,
                    "temperature": 0.2,
                    "max_tokens": 420,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                timeout=8.0,
            )
            if resp.status_code == 200:
                txt = resp.json()["choices"][0]["message"]["content"].strip()
                if txt:
                    return txt
        except Exception:
            pass

    return fallback_answer


def ask_campus_assistant(
    db: Session,
    query: str,
    language: str = "en",
    current_source: str = "F",
    algo: str = "dijkstra",
    weight_mode: str = "distance",
    congestion: float = 0.0,
    weather: str = "clear",
    time_slot: str = "offpeak",
    user_id: Optional[int] = None,
    role: str = "visitor",
) -> dict:
    lang = "en" if role in ("student", "faculty") else (language if language in SUPPORTED_LANGUAGES else "en")
    msg_t = BOT_MESSAGES.get(lang, BOT_MESSAGES["en"])
    clean_query = normalize_spoken_query(query)

    nodes = db.query(CampusNode).all()
    valid_nodes = {n.id: (n.name or "") for n in nodes if n.name}
    current_source = resolve_outdoor_location_id(current_source, valid_nodes)
    if current_source not in valid_nodes:
        current_source = "F" if "F" in valid_nodes else ("L" if "L" in valid_nodes else "MG")

    # Check indoor room request first e.g. "take me to D-305 by lift"
    rm = re.search(r"\b([a-z]{1,3})\s*[-\s]\s*(\d{3})\b", clean_query, re.I)
    if rm:
        blk = rm.group(1).upper()
        room_id = f"{blk}-{rm.group(2)}"
        bld = db.query(Building).filter(Building.id == blk).first()
        if bld:
            block_local = localize_node_name(blk, bld.name, lang, for_speech=False)
            block_speech = localize_node_name(blk, bld.name, lang, for_speech=True)

            # Visitors stay strictly outdoors: compute route to the building exterior instead of opening indoor mode
            if role == "visitor":
                nav_result = None
                ext_extra = ""
                ext_speech = ""
                if current_source != blk and blk in valid_nodes:
                    nav_result = calculate_routes(
                        db=db,
                        source_id=current_source,
                        destination_id=blk,
                        algo=algo,
                        weight_mode=weight_mode,
                        congestion=congestion,
                        weather=weather,
                        time_slot=time_slot,
                        language=lang,
                        user_id=user_id,
                        role=role,
                        record_history=True,
                    )
                    if nav_result.get("found"):
                        best = nav_result["routes"][0]
                        src_local = localize_node_name(current_source, nav_result["source_name"], lang, for_speech=False)
                        src_speech = localize_node_name(current_source, nav_result["source_name"], lang, for_speech=True)
                        ext_extra = "\n\n" + msg_t["nav_intro"].format(
                            src=src_local, dst=block_local, dist=best["distance_m"],
                            time=best["formatted_time"], turns=best["turns_count"],
                        )
                        ext_speech = " " + msg_t["nav_intro"].format(
                            src=src_speech, dst=block_speech, dist=best["distance_m"],
                            time=best["formatted_time"], turns=best["turns_count"],
                        )
                reply = msg_t["visitor_outdoor_only"].format(block=block_local) + ext_extra
                speech_raw = msg_t["visitor_outdoor_only"].format(block=block_speech) + ext_speech
                validated = validate_language_output(reply, lang, reply)
                speech_clean = prepare_speech_text(speech_raw, lang)
                db.add(
                    ChatbotLog(
                        user_id=user_id, role=role, language=lang, query_text=query,
                        detected_intent="navigation", matched_node_ids=blk,
                        was_answered=True, response_preview=validated["text"][:240],
                    )
                )
                db.commit()
                return {
                    "reply": validated["text"],
                    "speech_text": speech_clean,
                    "intent": "navigation",
                    "language": lang,
                    "was_answered": True,
                    "translation_validation": {"valid": validated["valid"], "fallback_used": validated["fallback_used"], "issues": validated["issues"]},
                    "action": (
                        {"type": "navigate", "source_id": current_source, "destination_id": blk}
                        if nav_result and nav_result.get("found")
                        else None
                    ),
                    "navigation": nav_result,
                    "kb_sources": [],
                }

            mode = "lift" if re.search(r"\blift|elevator\b", clean_query, re.I) else (
                "stairs" if re.search(r"\bstair", clean_query, re.I) else "auto"
            )
            reply = msg_t["indoor"].format(block=block_local, room=room_id, mode=mode)
            speech_raw = msg_t["indoor"].format(block=block_speech, room=room_id, mode=mode)
            validated = validate_language_output(reply, lang, reply)
            speech_clean = prepare_speech_text(speech_raw, lang)
            db.add(
                ChatbotLog(
                    user_id=user_id, role=role, language=lang, query_text=query,
                    detected_intent="indoor_room", matched_node_ids=blk,
                    was_answered=True, response_preview=validated["text"][:240],
                )
            )
            db.commit()
            return {
                "reply": validated["text"],
                "speech_text": speech_clean,
                "intent": "indoor_room",
                "language": lang,
                "was_answered": True,
                "translation_validation": {"valid": validated["valid"], "fallback_used": validated["fallback_used"], "issues": validated["issues"]},
                "action": {"type": "open_indoor", "building_id": blk, "room_id": room_id, "mode": mode},
                "navigation": None,
                "kb_sources": [],
            }

    intent = detect_intent(clean_query, valid_nodes)
    matched_ids = find_place_ids(clean_query, valid_nodes)

    if intent in ("greeting", "thanks"):
        reply = msg_t[intent]
        validated = validate_language_output(reply, lang, reply)
        speech_clean = prepare_speech_text(validated["text"], lang)
        db.add(
            ChatbotLog(
                user_id=user_id, role=role, language=lang, query_text=query,
                detected_intent=intent, matched_node_ids="",
                was_answered=True, response_preview=validated["text"][:240],
            )
        )
        db.commit()
        return {
            "reply": validated["text"],
            "speech_text": speech_clean,
            "intent": intent,
            "language": lang,
            "was_answered": True,
            "translation_validation": {"valid": validated["valid"], "fallback_used": validated["fallback_used"], "issues": validated["issues"]},
            "action": None,
            "navigation": None,
            "kb_sources": [],
        }

    if intent == "virtual_tour":
        reply = msg_t["tour"]
        db.add(
            ChatbotLog(
                user_id=user_id, role=role, language=lang, query_text=query,
                detected_intent=intent, matched_node_ids="",
                was_answered=True, response_preview=reply[:240],
            )
        )
        db.commit()
        return {
            "reply": reply,
            "speech_text": reply,
            "intent": intent,
            "language": lang,
            "was_answered": True,
            "action": {"type": "open_tour"},
            "navigation": None,
            "kb_sources": [],
        }

    if intent == "simulate_walk":
        reply = msg_t["sim"]
        db.add(
            ChatbotLog(
                user_id=user_id, role=role, language=lang, query_text=query,
                detected_intent=intent, matched_node_ids="",
                was_answered=True, response_preview=reply[:240],
            )
        )
        db.commit()
        return {
            "reply": reply,
            "speech_text": reply,
            "intent": intent,
            "language": lang,
            "was_answered": True,
            "action": {"type": "simulate_walk"},
            "navigation": None,
            "kb_sources": [],
        }

    # Current/live starting location queries ("Where am I?", "What is my starting location?", Indic equivalents)
    if (
        re.search(
            r"\b(?:where\s+am\s+i|my\s+current\s+location|current\s+location|starting\s+location|start\s+location|where\s+i\s+am)\b|"
            r"(?:ನಾನು\s*ಎಲ್ಲಿದ್ದೇನೆ|ಪ್ರಸ್ತುತ\s*ಸ್ಥಳ|मैं\s*कहाँ\s*हूँ|वर्तमान\s*स्थान|நான்\s*எங்கே|தற்போதைய\s*இடம்|నేను\s*ఎక్కడ|ప్రస్తుత\s*స్థానం|ഞാൻ\s*എവിടെ|നിലവിലെ\s*സ്ഥലം)",
            clean_query,
            re.I,
        )
        and not matched_ids
    ):
        if current_source == "F":
            raw_loc = msg_t["loc_current_f"]
        else:
            src_local = localize_node_name(current_source, valid_nodes.get(current_source, current_source), lang, for_speech=False)
            raw_loc = msg_t["loc_current_other"].format(src=src_local)
        validated = validate_language_output(raw_loc, lang, raw_loc)
        speech_clean = prepare_speech_text(validated["text"], lang)
        db.add(
            ChatbotLog(
                user_id=user_id, role=role, language=lang, query_text=query,
                detected_intent="current_location", matched_node_ids=current_source,
                was_answered=True, response_preview=validated["text"][:240],
            )
        )
        db.commit()
        return {
            "reply": validated["text"],
            "speech_text": speech_clean,
            "intent": "current_location",
            "language": lang,
            "was_answered": True,
            "translation_validation": {"valid": validated["valid"], "fallback_used": validated["fallback_used"], "issues": validated["issues"]},
            "action": None,
            "navigation": None,
            "kb_sources": [],
        }

    kb_entries = _retrieve_kb_entries(db, clean_query, matched_ids)

    # Navigation intent OR two places extracted OR single place mentioned with directional wording
    src_id, dst_id = extract_from_to(clean_query, valid_nodes, current_source)
    if (intent == "navigation" or (src_id and dst_id and len(matched_ids) >= 2)) and dst_id:
        if src_id == dst_id:
            dst_local = localize_node_name(dst_id, valid_nodes.get(dst_id, dst_id), lang, for_speech=False)
            dst_speech = localize_node_name(dst_id, valid_nodes.get(dst_id, dst_id), lang, for_speech=True)
            reply = msg_t["same_place"].format(dst=dst_local)
            validated = validate_language_output(reply, lang, reply)
            speech_clean = prepare_speech_text(msg_t["same_place"].format(dst=dst_speech), lang)
            db.add(
                ChatbotLog(
                    user_id=user_id, role=role, language=lang, query_text=query,
                    detected_intent="navigation", matched_node_ids=dst_id,
                    was_answered=True, response_preview=validated["text"][:240],
                )
            )
            db.commit()
            return {
                "reply": validated["text"],
                "speech_text": speech_clean,
                "intent": "navigation",
                "language": lang,
                "was_answered": True,
                "translation_validation": {"valid": validated["valid"], "fallback_used": validated["fallback_used"], "issues": validated["issues"]},
                "action": None,
                "navigation": None,
                "kb_sources": [e.topic_key for e in kb_entries],
            }

        nav_result = calculate_routes(
            db=db,
            source_id=src_id,
            destination_id=dst_id,
            algo=algo,
            weight_mode=weight_mode,
            congestion=congestion,
            weather=weather,
            time_slot=time_slot,
            language=lang,
            user_id=user_id,
            role=role,
            record_history=True,
        )

        if not nav_result["found"]:
            reply = nav_result["message"]
            validated = validate_language_output(reply, lang, reply)
            speech_clean = prepare_speech_text(validated["text"], lang)
            db.add(
                ChatbotLog(
                    user_id=user_id, role=role, language=lang, query_text=query,
                    detected_intent="navigation", matched_node_ids=f"{src_id},{dst_id}",
                    was_answered=True, response_preview=validated["text"][:240],
                )
            )
            db.commit()
            return {
                "reply": validated["text"],
                "speech_text": speech_clean,
                "intent": "navigation",
                "language": lang,
                "was_answered": True,
                "translation_validation": {"valid": validated["valid"], "fallback_used": validated["fallback_used"], "issues": validated["issues"]},
                "action": None,
                "navigation": nav_result,
                "kb_sources": [e.topic_key for e in kb_entries],
            }

        best = nav_result["routes"][0]
        src_local = localize_node_name(src_id, nav_result["source_name"], lang, for_speech=False)
        dst_local = localize_node_name(dst_id, nav_result["destination_name"], lang, for_speech=False)
        src_speech = localize_node_name(src_id, nav_result["source_name"], lang, for_speech=True)
        dst_speech = localize_node_name(dst_id, nav_result["destination_name"], lang, for_speech=True)

        intro = msg_t["nav_intro"].format(
            src=src_local,
            dst=dst_local,
            dist=best["distance_m"],
            time=best["formatted_time"],
            turns=best["turns_count"],
        )
        intro_speech = msg_t["nav_intro"].format(
            src=src_speech,
            dst=dst_speech,
            dist=best["distance_m"],
            time=best["formatted_time"],
            turns=best["turns_count"],
        )
        steps_lines = [
            f"{msg_t['step_prefix'].format(i=idx + 1)} {step['localized_text']}"
            for idx, step in enumerate(best["directions"])
        ]
        speech_steps_lines = [
            f"{msg_t['step_prefix'].format(i=idx + 1)} {step.get('speech_text') or step['localized_text']}"
            for idx, step in enumerate(best["directions"])
        ]
        kb_extra = ""
        if kb_entries:
            kb_extra = "\n\n" + _kb_text_in_lang(kb_entries[0], db, lang)

        fallback_reply = "\n".join([intro, *steps_lines, "", msg_t["voice_offer"]]) + kb_extra
        candidate = _try_llm_polish(clean_query, lang, fallback_reply, fallback_reply)
        validated = validate_language_output(candidate, lang, fallback_reply)

        speech_raw = "\n".join([intro_speech, *speech_steps_lines])
        speech_validated = validate_language_output(speech_raw, lang, speech_raw)
        speech_clean = prepare_speech_text(speech_validated["text"], lang)

        db.add(
            ChatbotLog(
                user_id=user_id, role=role, language=lang, query_text=query,
                detected_intent="navigation", matched_node_ids=f"{src_id},{dst_id}",
                was_answered=True, response_preview=validated["text"][:240],
            )
        )
        db.commit()
        return {
            "reply": validated["text"],
            "speech_text": speech_clean,
            "intent": "navigation",
            "language": lang,
            "was_answered": True,
            "translation_validation": {"valid": validated["valid"], "fallback_used": validated["fallback_used"], "issues": validated["issues"]},
            "action": {"type": "navigate", "source_id": src_id, "destination_id": dst_id},
            "navigation": nav_result,
            "kb_sources": [e.topic_key for e in kb_entries],
        }

    # Location lookup / facility FAQ / DSA info
    if kb_entries or matched_ids:
        parts: List[str] = []
        speech_parts: List[str] = []
        nav_result = None
        target_id = matched_ids[0] if matched_ids else (kb_entries[0].node_id if kb_entries else None)

        if kb_entries:
            for entry in kb_entries[:2]:
                txt = _kb_text_in_lang(entry, db, lang)
                title_local = _kb_title_in_lang(entry, lang)
                node_label = localize_node_name(
                    entry.node_id or "",
                    valid_nodes.get(entry.node_id or "", "Campus"),
                    lang,
                    for_speech=False,
                )
                parts.append(msg_t["loc_header"].format(title=title_local, node_name=node_label, desc=txt))
                speech_parts.append(f"{title_local}. {txt}")
        elif target_id:
            node = db.query(CampusNode).filter(CampusNode.id == target_id).first()
            bld = db.query(Building).filter(Building.id == target_id).first()
            if node:
                title_local = localize_node_name(node.id, node.name, lang, for_speech=False)
                title_speech = localize_node_name(node.id, node.name, lang, for_speech=True)
                summary_local = localize_node_summary(node, bld, lang)
                parts.append(msg_t["loc_header"].format(title=title_local, node_name=title_local, desc=summary_local))
                speech_parts.append(f"{title_speech}. {summary_local}")

        if target_id and target_id != current_source and target_id in valid_nodes:
            try:
                nav_result = calculate_routes(
                    db=db,
                    source_id=current_source,
                    destination_id=target_id,
                    algo=algo,
                    weight_mode=weight_mode,
                    congestion=congestion,
                    weather=weather,
                    time_slot=time_slot,
                    language=lang,
                    user_id=user_id,
                    role=role,
                    record_history=False,
                )
                if nav_result["found"]:
                    best = nav_result["routes"][0]
                    src_local = localize_node_name(current_source, nav_result["source_name"], lang, for_speech=False)
                    src_speech = localize_node_name(current_source, nav_result["source_name"], lang, for_speech=True)
                    parts.append(
                        msg_t["loc_dist"].format(
                            src=src_local,
                            dist=best["distance_m"],
                            time=best["formatted_time"],
                        )
                    )
                    speech_parts.append(
                        msg_t["loc_dist"].format(
                            src=src_speech,
                            dist=best["distance_m"],
                            time=best["formatted_time"],
                        )
                    )
            except Exception:
                pass

        fallback_reply = "\n\n".join(parts)
        candidate = _try_llm_polish(clean_query, lang, fallback_reply, fallback_reply)
        validated = validate_language_output(candidate, lang, fallback_reply)

        speech_raw = " ".join(speech_parts)
        speech_validated = validate_language_output(speech_raw, lang, speech_raw)
        speech_clean = prepare_speech_text(speech_validated["text"], lang)

        db.add(
            ChatbotLog(
                user_id=user_id, role=role, language=lang, query_text=query,
                detected_intent=intent, matched_node_ids=",".join(matched_ids),
                was_answered=True, response_preview=validated["text"][:240],
            )
        )
        db.commit()
        return {
            "reply": validated["text"],
            "speech_text": speech_clean,
            "intent": intent,
            "language": lang,
            "was_answered": True,
            "translation_validation": {"valid": validated["valid"], "fallback_used": validated["fallback_used"], "issues": validated["issues"]},
            "action": (
                {"type": "navigate", "source_id": current_source, "destination_id": target_id}
                if nav_result and nav_result.get("found")
                else None
            ),
            "navigation": nav_result,
            "kb_sources": [e.topic_key for e in kb_entries],
        }

    # Unknown / out-of-scope: do NOT invent information, record for Admin review
    reply = msg_t["unknown"]
    validated = validate_language_output(reply, lang, reply)
    speech_clean = prepare_speech_text(validated["text"], lang)
    db.add(
        ChatbotLog(
            user_id=user_id, role=role, language=lang, query_text=query,
            detected_intent="unknown", matched_node_ids="",
            was_answered=False, response_preview=validated["text"][:240],
        )
    )
    db.add(UnansweredQuery(language=lang, query_text=query, resolved=False))
    db.commit()
    return {
        "reply": validated["text"],
        "speech_text": speech_clean,
        "intent": "unknown",
        "language": lang,
        "was_answered": False,
        "translation_validation": {"valid": validated["valid"], "fallback_used": validated["fallback_used"], "issues": validated["issues"]},
        "action": None,
        "navigation": None,
        "kb_sources": [],
    }
