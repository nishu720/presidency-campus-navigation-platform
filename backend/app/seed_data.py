"""Single source of truth campus graph, buildings, parking, KB & environment-safe seeding."""

import json
import logging
import math
from typing import Dict, List, Tuple

from sqlalchemy import or_
from sqlalchemy.orm import Session

from .auth import hash_password
from .config import get_settings

logger = logging.getLogger(__name__)
from .models import (
    Announcement,
    Building,
    CampusEdge,
    CampusNode,
    FavoriteLocation,
    KnowledgeEntry,
    NavigationHistory,
    ParkingLot,
    User,
)
from .services.kb_translations import KB_TRANSLATIONS

CAMPUS_CONFIG = {
    "scale3D": 0.1,
    "metersPerPixel": 1.2,
    "mapWidth": 755,
    "mapHeight": 1065,
    "tourUrl": "https://www.immersivetourz.com/presidencyuniversity/index.html",
    "gpsBounds": {"latN": 13.1748, "latS": 13.1688, "lonW": 77.5335, "lonE": 77.5388},
    "universityName": "Presidency University, Bengaluru",
    "address": "Itgalpur, Rajanukunte, Yelahanka, Bengaluru, Karnataka 560119",
    "helpline": "+91 9022092222",
}

# Exact 107 reference coordinates from official guide map + VP (Visitor Parking) and OAT (Open Air Theatre)
RAW_NODES: Dict[str, Tuple[str | None, float, float, str]] = {
    # Gates, 3 Entry Points on Main Road, Parking, Bus Points
    "MG": ("Main Gate", 420, 275, "gate_entry"),
    "EX": ("Entry / Exit", 386, 232, "gate_entry"),
    "G2": ("Gate 2", 545, 300, "gate_entry"),
    "TR1": (None, 395, 212, "junction"),
    "TR2": (None, 470, 209, "junction"),
    "TE": (None, 548, 205, "junction"),
    "TRE": ("East Entry Point (Main Road)", 742, 198, "gate_entry"),
    "MR1": (None, 408, 160, "junction"),
    "MR2": (None, 398, 105, "junction"),
    "MR3": ("North Entry Point (Main Road)", 432, 87, "gate_entry"),
    "TW1": (None, 200, 268, "junction"),
    "TW2": ("West Entry Point (Main Road)", 60, 270, "gate_entry"),
    "MSP": ("Main Student Parking", 352, 128, "parking"),
    "VP": ("Visitor Parking", 475, 248, "parking"),
    "BP2": ("Bus Point 2", 582, 262, "transport"),
    "S2W": ("Student 2-Wheeler Parking", 346, 326, "parking"),
    "P4W": ("4-Wheeler Parking", 600, 372, "parking"),
    "F2W": ("Faculty 2-Wheeler Parking", 560, 458, "parking"),
    "F4W": ("Faculty 4-Wheeler Parking", 560, 526, "parking"),

    # Main Avenue & Central Lawn
    "AJ": (None, 415, 322, "junction"),
    "N1": (None, 410, 370, "junction"),
    "FBj": (None, 396, 440, "junction"),
    "FB": ("Football Court", 324, 415, "sports"),
    "BB": ("Bus Boarding", 388, 520, "transport"),
    "E0": (None, 526, 340, "junction"),
    "E1": (None, 512, 420, "junction"),
    "E2": (None, 490, 520, "junction"),
    "E3": (None, 472, 600, "junction"),
    "HM": ("Hostel Mess", 505, 585, "food"),

    # Fountain Circle
    "FRN": (None, 352, 599, "junction"),
    "FR1": (None, 374, 608, "junction"),
    "FRE": (None, 383, 630, "junction"),
    "FR3": (None, 374, 652, "junction"),
    "FT": ("Fountain", 352, 661, "facility"),
    "FR5": (None, 330, 652, "junction"),
    "FRW": (None, 321, 630, "junction"),
    "FR7": (None, 330, 608, "junction"),

    # Sports Zone
    "VBj": (None, 306, 586, "junction"),
    "CN": ("Cricket Nets", 232, 598, "sports"),
    "BBC": ("Basketball Court", 165, 585, "sports"),
    "VBL": ("Volleyball Nets", 230, 515, "sports"),

    # West & Academic Spine
    "JW": (None, 290, 662, "junction"),
    "FOOD1": ("Food Point (D Block Road)", 243, 662, "food"),
    "W0": (None, 190, 660, "junction"),
    "WL0": (None, 102, 656, "junction"),
    "WL1": (None, 100, 730, "junction"),
    "WL2": (None, 100, 820, "junction"),
    "WL3": (None, 105, 900, "junction"),
    "WL4": (None, 130, 962, "junction"),
    "WL5": (None, 175, 992, "junction"),
    "WL6": (None, 270, 998, "junction"),
    "SA": (None, 290, 712, "junction"),
    "SB": (None, 290, 758, "junction"),
    "SC": (None, 290, 800, "junction"),
    "SD": (None, 290, 845, "junction"),
    "SE": (None, 290, 890, "junction"),
    "SF": (None, 290, 932, "junction"),
    "SG": (None, 288, 975, "junction"),
    "WA": (None, 206, 684, "junction"),
    "ATM": ("ATM (D Block)", 216, 676, "facility"),
    "ADM": ("Admission Block", 232, 682, "admin"),
    "REG": ("Registrar's Office", 278, 684, "admin"),
    "D": ("D Block", 188, 688, "academic"),
    "E": ("E Block", 188, 742, "academic"),
    "F": ("F Block", 188, 795, "academic"),
    "L": ("L Block", 188, 848, "academic"),
    "H": ("H Block", 283, 748, "academic"),
    "J": ("J Block", 214, 790, "academic"),
    "K": ("K Block", 268, 812, "academic"),
    "N": ("N Block", 240, 862, "academic"),
    "P": ("P Block", 288, 874, "academic"),
    "Q": ("Q Block", 284, 914, "academic"),
    "R": ("R Block", 284, 946, "academic"),
    "S": ("S Block", 208, 908, "academic"),
    "U": ("U Block", 236, 970, "academic"),
    "FOOD2": ("Food Point (J Block)", 232, 802, "food"),
    "FOOD3": ("Food Point (S Block)", 214, 932, "food"),

    # Central Plaza & East Zone
    "HR": ("HR Block", 334, 688, "admin"),
    "PZ": ("Plaza", 375, 695, "facility"),
    "FEE": ("Fee Counter", 398, 700, "admin"),
    "LIB": ("Library", 418, 700, "facility"),
    "ATM2": ("ATM (Fee Counter)", 436, 700, "facility"),
    "MED": ("Medical Room", 457, 700, "medical"),
    "DLn": (None, 448, 722, "junction"),
    "DL": (None, 440, 742, "junction"),
    "DSA": ("DSA / DSA Lawn", 414, 748, "admin"),
    "FOOD4": ("Food Point (COE / DSA)", 404, 742, "food"),
    "COE": ("COE", 396, 732, "admin"),
    "RJ": (None, 470, 690, "junction"),
    "MBA": ("MBA / SOM Block", 490, 742, "academic"),
    "AUD": ("Auditorium", 552, 682, "facility"),
    "OAT": ("O.A.T (Open Air Theatre)", 558, 636, "sports"),
    "FOOD5": ("Food Point (Auditorium)", 597, 692, "food"),

    # Perimeter Junctions
    "FW1": (None, 348, 376, "junction"),
    "FW2": (None, 350, 446, "junction"),
    "FW3": (None, 336, 526, "junction"),
    "ER1": (None, 600, 320, "junction"),
    "ER2": (None, 660, 345, "junction"),
    "ER3": (None, 662, 450, "junction"),
    "ER4": (None, 660, 610, "junction"),
    "HXa": (None, 530, 618, "junction"),
    "HX": (None, 600, 585, "junction"),
    "HX2": (None, 665, 532, "junction"),
    "EL1": (None, 560, 672, "junction"),
    "EL2": (None, 632, 690, "junction"),
    "EL3": (None, 636, 750, "junction"),
    "EL4": (None, 634, 810, "junction"),
    "EL5": (None, 520, 796, "junction"),
    "EL6": (None, 380, 775, "junction"),
}

AVENUE_PAIRS = {("MG", "AJ"), ("AJ", "N1"), ("N1", "FBj"), ("FBj", "BB"), ("BB", "FRN")}

ROAD_GROUPS: Dict[str, List[str]] = {
    "Main Avenue": ["MG-AJ", "AJ-N1", "N1-FBj", "FBj-BB", "BB-FRN"],
    "Entry Road": ["MG-EX", "MG-G2", "VP-TR2", "VP-MG"],
    "Outer Ring Road": [
        "EX-TR1", "TR1-TR2", "TR2-TE", "TE-G2", "TE-TRE",
        "TR1-MR1", "MR1-MR2", "MR2-MR3", "EX-TW1", "TW1-TW2",
    ],
    "Football Court Road": ["S2W-FW1", "FW1-FW2", "FW2-FW3", "FW3-VBj"],
    "East Perimeter Road": ["G2-ER1", "ER1-ER2", "ER2-ER3", "ER3-HX2", "HX2-ER4", "ER4-EL2"],
    "Hostel Road": ["E3-HXa", "HXa-HX", "HX-HX2"],
    "Fountain Circle": ["FRN-FR1", "FR1-FRE", "FRE-FR3", "FR3-FT", "FT-FR5", "FR5-FRW", "FRW-FR7", "FR7-FRN"],
    "Lawn East Road": ["G2-E0", "E0-E1", "E1-E2", "E2-E3", "E3-FRE"],
    "Academic Spine Road": ["FRW-JW", "JW-SA", "SA-SB", "SB-SC", "SC-SD", "SD-SE", "SE-SF", "SF-SG"],
    "North Block Road": ["JW-FOOD1", "FOOD1-W0", "W0-WL0"],
    "West Loop Road": ["WL0-WL1", "WL1-WL2", "WL2-WL3", "WL3-WL4", "WL4-WL5", "WL5-WL6", "WL6-SG"],
    "East Loop Road": ["FRE-RJ", "RJ-EL1", "EL1-EL2", "EL2-EL3", "EL3-EL4", "EL4-EL5", "EL5-EL6", "RJ-MBA"],
}

RAW_EDGES: List[Tuple[str, str, str]] = [
    ("MG", "EX", "r"), ("EX", "TR1", "r"), ("TR1", "TR2", "r"), ("TR2", "TE", "r"),
    ("TE", "G2", "r"), ("TE", "TRE", "r"), ("TR1", "MR1", "r"), ("MR1", "MR2", "r"),
    ("MR2", "MR3", "r"), ("MR2", "MSP", "f"), ("EX", "TW1", "r"), ("TW1", "TW2", "r"),
    ("G2", "BP2", "f"), ("MG", "G2", "r"), ("VP", "TR2", "f"), ("VP", "MG", "f"),
    ("MG", "AJ", "r"), ("AJ", "N1", "r"), ("N1", "FBj", "r"), ("FBj", "BB", "r"),
    ("BB", "FRN", "r"), ("AJ", "S2W", "f"), ("FB", "FW2", "f"),
    ("G2", "E0", "r"), ("E0", "E1", "r"), ("E1", "E2", "r"), ("E2", "E3", "r"),
    ("E3", "FRE", "r"), ("G2", "ER1", "r"), ("ER1", "ER2", "r"), ("ER2", "ER3", "r"),
    ("ER3", "HX2", "r"), ("HX2", "ER4", "r"), ("ER4", "EL2", "r"), ("E3", "HXa", "r"),
    ("HXa", "HX", "r"), ("HX", "HX2", "r"), ("S2W", "FW1", "r"), ("FW1", "FW2", "r"),
    ("FW2", "FW3", "r"), ("FW3", "VBj", "r"), ("E0", "P4W", "f"), ("E1", "F2W", "f"),
    ("E2", "F4W", "f"), ("E2", "HM", "f"), ("HM", "E3", "f"),
    ("FRN", "FR1", "f"), ("FR1", "FRE", "f"), ("FRE", "FR3", "f"), ("FR3", "FT", "f"),
    ("FT", "FR5", "f"), ("FR5", "FRW", "f"), ("FRW", "FR7", "f"), ("FR7", "FRN", "f"),
    ("FRE", "RJ", "r"), ("FRW", "JW", "r"), ("FT", "PZ", "f"), ("FR7", "VBj", "f"),
    ("VBj", "JW", "f"), ("VBj", "CN", "f"), ("CN", "BBC", "f"), ("CN", "VBL", "f"),
    ("JW", "FOOD1", "r"), ("FOOD1", "W0", "r"), ("W0", "WL0", "r"), ("WL0", "WL1", "r"),
    ("WL1", "WL2", "r"), ("WL2", "WL3", "r"), ("WL3", "WL4", "r"), ("WL4", "WL5", "r"),
    ("WL5", "WL6", "r"), ("WL6", "SG", "r"),
    ("W0", "D", "f"), ("FOOD1", "WA", "f"), ("WA", "D", "f"), ("WA", "ATM", "f"),
    ("WA", "ADM", "f"), ("ADM", "REG", "f"), ("REG", "SA", "f"),
    ("JW", "SA", "r"), ("SA", "SB", "r"), ("SB", "SC", "r"), ("SC", "SD", "r"),
    ("SD", "SE", "r"), ("SE", "SF", "r"), ("SF", "SG", "r"),
    ("SB", "H", "f"), ("D", "E", "f"), ("E", "F", "f"), ("F", "L", "f"),
    ("F", "J", "f"), ("J", "FOOD2", "f"), ("FOOD2", "K", "f"), ("K", "SD", "f"),
    ("L", "N", "f"), ("N", "SD", "f"), ("P", "SE", "f"), ("Q", "SE", "f"),
    ("Q", "SF", "f"), ("R", "SF", "f"), ("L", "S", "f"), ("S", "FOOD3", "f"),
    ("FOOD3", "U", "f"), ("U", "SG", "f"),
    ("PZ", "HR", "f"), ("PZ", "FEE", "f"), ("FEE", "LIB", "f"), ("LIB", "ATM2", "f"),
    ("ATM2", "MED", "f"), ("MED", "RJ", "f"), ("MED", "DLn", "f"), ("DLn", "DL", "f"),
    ("DL", "DSA", "f"), ("DSA", "FOOD4", "f"), ("FOOD4", "COE", "f"), ("DL", "MBA", "f"),
    ("RJ", "MBA", "r"), ("RJ", "EL1", "r"), ("EL1", "EL2", "r"), ("EL2", "EL3", "r"),
    ("EL3", "EL4", "r"), ("EL4", "EL5", "r"), ("EL5", "EL6", "r"),
    ("AUD", "RJ", "f"), ("AUD", "EL1", "f"), ("FOOD5", "EL1", "f"), ("FOOD5", "EL2", "f"),
    ("OAT", "EL1", "f"), ("OAT", "HXa", "f"),
]

RAW_BUILDINGS: List[Tuple[str, float, float, float, float, int]] = [
    ("D", 127, 667, 51, 43, 6),
    ("E", 127, 717, 51, 48, 6),
    ("F", 127, 771, 51, 49, 6),
    ("L", 127, 828, 46, 40, 5),
    ("ADM", 218, 688, 28, 42, 4),
    ("REG", 248, 688, 28, 42, 4),
    ("H", 235, 733, 43, 29, 5),
    ("J", 221, 765, 29, 27, 5),
    ("K", 252, 785, 33, 21, 5),
    ("N", 217, 824, 45, 31, 5),
    ("P", 253, 868, 32, 24, 4),
    ("Q", 220, 903, 58, 22, 5),
    ("S", 164, 898, 40, 47, 5),
    ("R", 241, 934, 37, 24, 5),
    ("U", 208, 977, 57, 16, 4),
    ("HR", 311, 705, 47, 63, 5),
    ("COE", 362, 728, 30, 27, 4),
    ("DSA", 396, 753, 32, 17, 3),
    ("FEE", 366, 705, 74, 22, 3),
    ("MBA", 438, 750, 102, 30, 4),
    ("AUD", 520, 690, 62, 48, 3),
    ("HM", 510, 560, 35, 40, 3),
]

RAW_PARKING_LOTS: List[Tuple[str, float, float, float, float, str, float, str]] = [
    ("S2W", 320, 294, 52, 52, "bike", 0.62, "Student 2-Wheeler Zone"),
    ("F2W", 525, 440, 75, 45, "bike", 0.55, "Faculty 2-Wheeler Zone"),
    ("MSP", 300, 100, 95, 45, "bike", 0.50, "Main Student Parking"),
    ("P4W", 555, 345, 85, 55, "car", 0.60, "4-Wheeler Car Parking"),
    ("F4W", 525, 500, 75, 50, "car", 0.55, "Faculty 4-Wheeler Parking"),
    ("VP", 442, 222, 64, 38, "car", 0.42, "Visitor Parking Bay"),
]

KNOWLEDGE_SEED = [
    {
        "topic_key": "MAIN_GATE",
        "node_id": "MG",
        "category": "gate_entry",
        "title": "Main Gate & Entry Points",
        "content_en": (
            "Presidency University has the curved Main Gate (MG) at the head of Main Avenue, Gate 2 (G2) near Bus Point 2, "
            "Entry/Exit (EX) linking to the Outer Ring Road, and three outer main-road entry points: West Entry (TW2), North Entry (MR3), and East Entry (TRE)."
        ),
        "keywords": "main gate, entrance, entry, exit, gate 2, entry points, frisking",
        "translations": {
            "kn": "ಪ್ರೆಸಿಡೆನ್ಸಿ ವಿಶ್ವವಿದ್ಯಾಲಯದ ಮುಖ್ಯ ದ್ವಾರ (Main Gate) ಮೇನ್ ಅವೆನ್ಯೂ ಆರಂಭದಲ್ಲಿದೆ. ಗೇಟ್ 2, ಎಂಟ್ರಿ/ಎಕ್ಸಿಟ್ ಮತ್ತು ಪಶ್ಚಿಮ, ಉತ್ತರ, ಪೂರ್ವ ಮುಖ್ಯ ರಸ್ತೆ ಪ್ರವೇಶ ಬಿಂದುಗಳಿವೆ.",
            "hi": "प्रेसीडेंसी विश्वविद्यालय का मुख्य द्वार (Main Gate) मेन एवेन्यू के आरंभ में स्थित है। इसके अतिरिक्त गेट 2, एंट्री/एग्जिट और पश्चिम, उत्तर व पूर्व मुख्य मार्ग प्रवेश बिंदु हैं।",
            "ta": "பிரெசிடென்சி பல்கலைக்கழகத்தின் மெயின் கேட் (Main Gate) மெயின் அவென்யூவின் தொடக்கத்தில் உள்ளது. கேட் 2, நுழைவு/வெளியேறும் வழி மற்றும் மேற்கு, வடக்கு, கிழக்கு சாலை நுழைவுகளும் உள்ளன.",
            "te": "ప్రెసిడెన్సీ యూనివర్సిటీ మెయిన్ గేట్ (Main Gate) మెయిన్ అవెన్యూ ప్రారంభంలో ఉంది. గేట్ 2, ఎంట్రీ/ఎగ్జిట్ మరియు పశ్చిమ, ఉత్తర, తూర్పు ప్రధాన రహదారి ప్రవేశ మార్గాలు కూడా ఉన్నాయి.",
            "ml": "പ്രസിഡൻസി യൂണിവേഴ്സിറ്റിയുടെ മെയിൻ ഗേറ്റ് (Main Gate) മെയിൻ അവന്യൂവിന്റെ തുടക്കത്തിലാണ്. ഗേറ്റ് 2, എൻട്രി/എക്സിറ്റ്, കൂടാതെ പടിഞ്ഞാറ്, വടക്ക്, കിഴക്ക് പ്രധാന റോഡ് പ്രവേശന കവാടങ്ങളും ഉണ്ട്."
        },
    },
    {
        "topic_key": "ADMISSION_BLOCK",
        "node_id": "ADM",
        "category": "admin",
        "title": "Admission Block & Registrar's Office",
        "content_en": (
            "The Admission Block (ADM) and Registrar's Office (REG) are located just past the Fountain along Academic Spine Road beside D Block. "
            "They handle new admissions, document verification, academic records, and visitor enquiries. Helpline: +91 9022092222."
        ),
        "keywords": "admission, admissions, registrar, verification, helpline, enquiry",
        "translations": {
            "kn": "ಪ್ರವೇಶ ವಿಭಾಗ (Admission Block) ಮತ್ತು ರಿಜಿಸ್ಟ್ರಾರ್ ಕಚೇರಿ ಫೌಂಟೇನ್ ದಾಟಿ ಅಕಾಡೆಮಿಕ್ ಸ್ಪೈನ್ ರಸ್ತೆಯಲ್ಲಿ ಡಿ ಬ್ಲಾಕ್ ಪಕ್ಕದಲ್ಲಿವೆ. ಸಹಾಯವಾಣಿ: +91 9022092222.",
            "hi": "एडमिशन ब्लॉक और रजिस्ट्रार कार्यालय फाउंटेन के आगे एकेडमिक स्पाइन रोड पर डी ब्लॉक के पास स्थित हैं। हेल्पलाइन: +91 9022092222.",
            "ta": "அட்மிஷன் பிளாக் மற்றும் பதிவாளர் அலுவலகம் ஃபவுண்டைன் தாண்டி அகாடமிக் ஸ்பைன் சாலையில் D பிளாக் அருகில் உள்ளன. உதவி எண்: +91 9022092222.",
            "te": "అడ్మిషన్ బ్లాక్ మరియు రిజిస్ట్రార్ కార్యాలయం ఫౌంటైన్ దాటి అకడమిక్ స్పైన్ రోడ్‌లో D బ్లాక్ పక్కన ఉన్నాయి. హెల్ప్‌లైన్: +91 9022092222.",
            "ml": "അഡ്മിഷൻ ബ്ലോക്കും രജിസ്ട്രാർ ഓഫീസും ഫൗണ്ടന് അപ്പുറം അക്കാദമിക് സ്പൈൻ റോഡിൽ D ബ്ലോക്കിന് സമീപമാണ്. ഹെൽപ്‌ലൈൻ: +91 9022092222."
        },
    },
    {
        "topic_key": "LIBRARY",
        "node_id": "LIB",
        "category": "facility",
        "title": "Central Library (Knowledge Resource Centre)",
        "content_en": (
            "The Central Library (LIB) is situated at the Central Plaza right next to the Fee Counter and HR Block. "
            "It houses 40,500+ books, IEEE/Springer e-journals, quiet reading halls, and digital research workstations."
        ),
        "keywords": "library, krc, books, reading hall, study, journal",
        "translations": {
            "kn": "ಕೇಂದ್ರೀಯ ಗ್ರಂಥಾಲಯ (Library) ಸೆಂಟ್ರಲ್ ಪ್ಲಾಜಾದಲ್ಲಿ ಫೀ ಕೌಂಟರ್ ಮತ್ತು ಎಚ್‌ಆರ್ ಬ್ಲಾಕ್ ಪಕ್ಕದಲ್ಲಿದೆ. ಇಲ್ಲಿ 40,500+ ಪುಸ್ತಕಗಳು ಮತ್ತು ಡಿಜಿಟಲ್ ಅಧ್ಯಯನ ಕೇಂದ್ರಗಳಿವೆ.",
            "hi": "केंद्रीय पुस्तकालय (Library) सेंट्रल प्लाजा में फीस काउंटर और एचआर ब्लॉक के पास स्थित है। यहाँ 40,500+ पुस्तकें, ई-जर्नल और शांत रीडिंग हॉल हैं।",
            "ta": "மத்திய நூலகம் (Library) சென்ட்ரல் பிளாசாவில் கட்டண கவுண்டர் மற்றும் HR பிளாக் அருகே உள்ளது. இதில் 40,500+ புத்தகங்கள் மற்றும் அமைதியான வாசிப்பு அறைகள் உள்ளன.",
            "te": "సెంట్రల్ లైబ్రరీ (Library) సెంట్రల్ ప్లాజాలో ఫీజు కౌంటర్ మరియు HR బ్లాక్ పక్కన ఉంది. ఇక్కడ 40,500+ పుస్తకాలు మరియు డిజిటల్ వర్క్‌స్టేషన్లు ఉన్నాయి.",
            "ml": "സെൻട്രൽ ലൈബ്രറി (Library) സെൻട്രൽ പ്ലാസയിൽ ഫീസ് കൗണ്ടറിനും HR ബ്ലോക്കിനും സമീപമാണ്. 40,500-ലധികം പുസ്തകങ്ങളും റീഡിംഗ് ഹാളുകളും ഇവിടെയുണ്ട്."
        },
    },
    {
        "topic_key": "AUDITORIUM",
        "node_id": "AUD",
        "category": "facility",
        "title": "Main Auditorium & O.A.T",
        "content_en": (
            "The Main Auditorium (AUD) is a 650-seat air-conditioned venue on East Loop Road used for convocations, seminars, hackathons, and fests. "
            "Just north of it lies the Open Air Theatre (O.A.T) and Food Point 5."
        ),
        "keywords": "auditorium, audi, oat, open air theatre, convocation, seminar, events",
        "translations": {
            "kn": "ಮುಖ್ಯ ಸಭಾಂಗಣ (Auditorium) ಈಸ್ಟ್ ಲೂಪ್ ರಸ್ತೆಯಲ್ಲಿದೆ (650 ಆಸನಗಳು). ಇದರ ಉತ್ತರದಲ್ಲಿ ಓಪನ್ ಏರ್ ಥಿಯೇಟರ್ (O.A.T) ಮತ್ತು ಫುಡ್ ಪಾಯಿಂಟ್ 5 ಇವೆ.",
            "hi": "मुख्य सभागार (Auditorium) ईस्ट लूप रोड पर स्थित 650 सीटों वाला वातानुकूलित हॉल है। इसके उत्तर में ओपन एयर थिएटर (O.A.T) और फूड पॉइंट 5 हैं।",
            "ta": "முதன்மை ஆடிட்டோரியம் (Auditorium) ஈஸ்ட் லூப் சாலையில் 650 இருக்கைகளுடன் உள்ளது. அதன் வடக்கே O.A.T மற்றும் ஃபுட் பாயிண்ட் 5 உள்ளன.",
            "te": "మెయిన్ ఆడిటోరియం (Auditorium) ఈస్ట్ లూప్ రోడ్‌లో 650 సీట్ల సామర్థ్యంతో ఉంది. దీని ఉత్తరాన O.A.T మరియు ఫుడ్ పాయింట్ 5 ఉన్నాయి.",
            "ml": "മെയിൻ ഓഡിറ്റോറിയം (Auditorium) ഈസ്റ്റ് ലൂപ്പ് റോഡിലുള്ള 650 സീറ്റുകളുള്ള ഹാളാണ്. ഇതിന് വടക്കായി O.A.T, ഫുഡ് പോയിന്റ് 5 എന്നിവയുണ്ട്."
        },
    },
    {
        "topic_key": "FOOD_POINTS",
        "node_id": "FOOD1",
        "category": "food",
        "title": "Campus Food Points (5 Locations)",
        "content_en": (
            "Presidency University has 5 Food Points across campus: Food Point 1 (D Block Road), Food Point 2 (J Block), "
            "Food Point 3 (S Block), Food Point 4 (COE / DSA Lawn), and Food Point 5 (Auditorium). "
            "They serve South Indian, North Indian, Chinese, beverages, coffee, and quick snacks."
        ),
        "keywords": "food, canteen, cafeteria, snacks, eat, coffee, lunch, hungry, restaurant",
        "translations": {
            "kn": "ಕ್ಯಾಂಪಸ್‌ನಲ್ಲಿ 5 ಫುಡ್ ಪಾಯಿಂಟ್‌ಗಳಿವೆ: ಡಿ ಬ್ಲಾಕ್ ರಸ್ತೆ, ಜೆ ಬ್ಲಾಕ್, ಎಸ್ ಬ್ಲಾಕ್, ಸಿಒಇ/ಡಿಎಸ್‌ಎ ಲಾನ್ ಮತ್ತು ಆಡಿಟೋರಿಯಂ ಬಳಿ.",
            "hi": "कैंपस में 5 फूड पॉइंट हैं: डी ब्लॉक रोड, जे ब्लॉक, एस ब्लॉक, सीओई/डीएसए लॉन और ऑडिटोरियम के पास।",
            "ta": "வளாகத்தில் 5 உணவு மையங்கள் (Food Points) உள்ளன: D பிளாக் சாலை, J பிளாக், S பிளாக், COE/DSA லான் மற்றும் ஆடிட்டோரியம் அருகில்.",
            "te": "క్యాంపస్‌లో 5 ఫుడ్ పాయింట్లు ఉన్నాయి: D బ్లాక్ రోడ్, J బ్లాక్, S బ్లాక్, COE/DSA లాన్ మరియు ఆడిటోరియం వద్ద.",
            "ml": "ക്യാമ്പസിൽ 5 ഫുഡ് പോയിന്റുകൾ ഉണ്ട്: D ബ്ലോക്ക് റോഡ്, J ബ്ലോക്ക്, S ബ്ലോക്ക്, COE/DSA ലോൺ, ഓഡിറ്റോറിയം എന്നിവിടങ്ങളിൽ."
        },
    },
    {
        "topic_key": "PARKING_ZONES",
        "node_id": "S2W",
        "category": "parking",
        "title": "Campus Parking Zones",
        "content_en": (
            "Six designated parking zones serve the campus: Main Student Parking (MSP) near North Entry Road, "
            "Visitor Parking (VP) between Main Gate and Gate 2, Student 2-Wheeler Parking (S2W) just west of Main Gate, "
            "4-Wheeler Parking (P4W) east of Gate 2, Faculty 2-Wheeler Parking (F2W), and Faculty 4-Wheeler Parking (F4W) along Lawn East Road."
        ),
        "keywords": "parking, bike, 2 wheeler, 4 wheeler, car, visitor parking, student parking, faculty parking",
        "translations": {
            "kn": "ಕ್ಯಾಂಪಸ್‌ನಲ್ಲಿ 6 ಪಾರ್ಕಿಂಗ್ ವಲಯಗಳಿವೆ: ಮೇನ್ ಸ್ಟೂಡೆಂಟ್ ಪಾರ್ಕಿಂಗ್ (MSP), ವಿಸಿಟರ್ ಪಾರ್ಕಿಂಗ್ (VP), ವಿದ್ಯಾರ್ಥಿ ದ್ವಿಚಕ್ರ ಪಾರ್ಕಿಂಗ್ (S2W), 4-ಚಕ್ರ ಪಾರ್ಕಿಂಗ್ (P4W), ಮತ್ತು ಅಧ್ಯಾಪಕರ ಪಾರ್ಕಿಂಗ್ (F2W, F4W).",
            "hi": "कैंपस में 6 पार्किंग क्षेत्र हैं: मेन स्टूडेंट पार्किंग (MSP), विजिटर पार्किंग (VP), स्टूडेंट 2-व्हीलर (S2W), 4-व्हीलर (P4W), और फैकल्टी पार्किंग (F2W, F4W)।",
            "ta": "வளாகத்தில் 6 வாகன நிறுத்துமிடங்கள் உள்ளன: MSP, பார்வையாளர் பார்க்கிங் (VP), மாணவர் இருசக்கர (S2W), 4-சக்கர (P4W) மற்றும் ஆசிரியர் பார்க்கிங் (F2W, F4W).",
            "te": "క్యాంపస్‌లో 6 పార్కింగ్ జోన్‌లు ఉన్నాయి: MSP, విజిటర్ పార్కింగ్ (VP), విద్యార్థి 2-వీలర్ (S2W), 4-వీలర్ (P4W), మరియు ఫ్యాకల్టీ పార్కింగ్ (F2W, F4W).",
            "ml": "ക്യാമ്പസിൽ 6 പാർക്കിംഗ് മേഖലകളുണ്ട്: MSP, വിസിറ്റർ പാർക്കിംഗ് (VP), സ്റ്റുഡന്റ് 2-വീലർ (S2W), 4-വീലർ (P4W), ഫാക്കൽറ്റി പാർക്കിംഗ് (F2W, F4W)."
        },
    },
    {
        "topic_key": "MEDICAL_ROOM",
        "node_id": "MED",
        "category": "medical",
        "title": "Medical Room (Manipal Hospitals Partnership)",
        "content_en": (
            "The Medical Room (MED) is located at the Central Plaza right beside ATM2 and the Library. "
            "Partnered with Manipal Hospitals, it provides an on-campus doctor, nursing staff, inpatient beds, and 24/7 ambulance support."
        ),
        "keywords": "medical, doctor, clinic, hospital, ambulance, emergency, first aid, sick, health",
        "translations": {
            "kn": "ವೈದ್ಯಕೀಯ ಕೊಠಡಿ (Medical Room) ಸೆಂಟ್ರಲ್ ಪ್ಲಾಜಾದಲ್ಲಿ ಎಟಿಎಂ2 ಮತ್ತು ಗ್ರಂಥಾಲಯದ ಪಕ್ಕದಲ್ಲಿದೆ. ಮಣಿಪಾಲ್ ಆಸ್ಪತ್ರೆ ಸಹಯೋಗದೊಂದಿಗೆ ವೈದ್ಯರು ಮತ್ತು 24/7 ಆಂಬ್ಯುಲೆನ್ಸ್ ಸೇವೆ ಲಭ್ಯವಿದೆ.",
            "hi": "मेडिकल रूम सेंट्रल प्लाजा में ATM2 और लाइब्रेरी के पास स्थित है। मणिपाल हॉस्पिटल्स के सहयोग से यहाँ डॉक्टर, नर्स और 24/7 एम्बुलेंस सेवा उपलब्ध है।",
            "ta": "மருத்துவ அறை (Medical Room) சென்ட்ரல் பிளாசாவில் ATM2 மற்றும் நூலகத்திற்கு அருகில் உள்ளது. மணிப்பால் மருத்துவமனை கூட்டணியுடன் மருத்துவர் மற்றும் 24/7 ஆம்புலன்ஸ் வசதி உள்ளது.",
            "te": "మెడికల్ రూమ్ (Medical Room) సెంట్రల్ ప్లాజాలో ATM2 మరియు లైబ్రరీ పక్కన ఉంది. మణిపాల్ హాస్పిటల్స్ భాగస్వామ్యంతో డాక్టర్ మరియు 24/7 అంబులెన్స్ సేవ అందుబాటులో ఉంది.",
            "ml": "മെഡിക്കൽ റൂം സെൻട്രൽ പ്ലാസയിൽ ATM2-നും ലൈബ്രറിക്കും സമീപമാണ്. മണിപ്പാൽ ഹോസ്പിറ്റലുമായി ചേർന്ന് ഡോക്ടറും 24/7 ആംബുലൻസ് സൗകര്യവും ലഭ്യമാണ്."
        },
    },
    {
        "topic_key": "SPORTS_FACILITIES",
        "node_id": "FB",
        "category": "sports",
        "title": "Sports Courts & Grounds",
        "content_en": (
            "Campus sports facilities include the Football Court (FB) west of Main Avenue, plus the western Sports Complex containing "
            "Volleyball Nets (VBL), Basketball Court (BBC), and Cricket Nets (CN), reachable via Football Court Road or Fountain Circle."
        ),
        "keywords": "sports, football, basketball, volleyball, cricket, ground, court, gym, play",
        "translations": {
            "kn": "ಕ್ರೀಡಾ ಸೌಲಭ್ಯಗಳಲ್ಲಿ ಫುಟ್‌ಬಾಲ್ ಕೋರ್ಟ್ (FB), ವಾಲಿಬಾಲ್ ನೆಟ್ಸ್ (VBL), ಬ್ಯಾಸ್ಕೆಟ್‌ಬಾಲ್ ಕೋರ್ಟ್ (BBC) ಮತ್ತು ಕ್ರಿಕೆಟ್ ನೆಟ್ಸ್ (CN) ಸೇರಿವೆ.",
            "hi": "कैंपस खेल सुविधाओं में फुटबॉल कोर्ट (FB), वॉलीबॉल नेट (VBL), बास्केटबॉल कोर्ट (BBC) और क्रिकेट नेट (CN) शामिल हैं।",
            "ta": "வளாக விளையாட்டு வசதிகளில் கால்பந்து மைதானம் (FB), கைப்பந்து (VBL), கூடைப்பந்து (BBC) மற்றும் கிரிக்கெட் வலைகள் (CN) உள்ளன.",
            "te": "క్యాంపస్ క్రీడా సౌకర్యాలలో ఫుట్‌బాల్ కోర్ట్ (FB), వాలీబాల్ నెట్స్ (VBL), బాస్కెట్‌బాల్ కోర్ట్ (BBC) మరియు క్రికెట్ నెట్స్ (CN) ఉన్నాయి.",
            "ml": "ക്യാമ്പസ് കായിക സൗകര്യങ്ങളിൽ ഫുട്ബോൾ കോർട്ട് (FB), വോളിബോൾ (VBL), ബാസ്കറ്റ്ബോൾ (BBC), ക്രിക്കറ്റ് നെറ്റ്സ് (CN) എന്നിവ ഉൾപ്പെടുന്നു."
        },
    },
    {
        "topic_key": "FOUNTAIN_PLAZA",
        "node_id": "FT",
        "category": "facility",
        "title": "Central Fountain & Plaza",
        "content_en": (
            "The Fountain (FT) sits at the heart of the campus where Main Avenue meets Fountain Circle, leading directly south into the Plaza (PZ), "
            "HR Block, Fee Counter, Library, Medical Room, and Academic Spine Road."
        ),
        "keywords": "fountain, plaza, center, heart, lawn, circle",
        "translations": {
            "kn": "ಫೌಂಟೇನ್ (Fountain) ಮೇನ್ ಅವೆನ್ಯೂ ಮತ್ತು ಫೌಂಟೇನ್ ಸರ್ಕಲ್ ಸೇರುವ ಕ್ಯಾಂಪಸ್ ಮಧ್ಯಭಾಗದಲ್ಲಿದೆ. ಇದರ ದಕ್ಷಿಣಕ್ಕೆ ಪ್ಲಾಜಾ ಮತ್ತು ಎಚ್‌ಆರ್ ಬ್ಲಾಕ್ ಇವೆ.",
            "hi": "फाउंटेन (Fountain) कैंपस के केंद्र में स्थित है जहाँ मेन एवेन्यू और फाउंटेन सर्कल मिलते हैं। इसके दक्षिण में प्लाजा और एचआर ब्लॉक हैं।",
            "ta": "ஃபவுண்டைன் (Fountain) மெயின் அவென்யூவும் ஃபவுண்டைன் சர்க்கிளும் இணையும் மையப்பகுதியில் உள்ளது. அதன் தெற்கே பிளாசா மற்றும் HR பிளாக் உள்ளன.",
            "te": "ఫౌంటైన్ (Fountain) మెయిన్ అవెన్యూ మరియు ఫౌంటైన్ సర్కిల్ కలిసే క్యాంపస్ కేంద్రంలో ఉంది. దీని దక్షిణాన ప్లాజా మరియు HR బ్లాక్ ఉన్నాయి.",
            "ml": "ഫൗണ്ടൻ (Fountain) മെയിൻ അവന്യൂവും ഫൗണ്ടൻ സർക്കിളും സംഗമിക്കുന്ന ക്യാമ്പസ് മധ്യഭാഗത്താണ്. ഇതിന് തെക്കായി പ്ലാസയും HR ബ്ലോക്കും സ്ഥിതി ചെയ്യുന്നു."
        },
    },
    {
        "topic_key": "HOSTEL_MESS",
        "node_id": "HM",
        "category": "food",
        "title": "Hostel Mess & Dining Hall",
        "content_en": (
            "The Hostel Mess (HM) is located along Lawn East Road near Hostel Road and Faculty 4-Wheeler Parking. "
            "Regular dining hours: Breakfast (7:00–9:00 AM), Lunch (11:30 AM–2:00 PM), High Tea (5:00–6:30 PM), and Dinner (7:30–9:00 PM)."
        ),
        "keywords": "hostel, mess, dining, breakfast, dinner, lunch",
        "translations": {
            "kn": "ಹಾಸ್ಟೆಲ್ ಮೆಸ್ (Hostel Mess) ಲಾನ್ ಈಸ್ಟ್ ರಸ್ತೆಯಲ್ಲಿದೆ. ಉಪಾಹಾರ (7–9 AM), ಮಧ್ಯಾಹ್ನದ ಊಟ (11:30–2 PM), ಹೈ ಟೀ (5–6:30 PM) ಮತ್ತು ರಾತ್ರಿ ಊಟ (7:30–9 PM).",
            "hi": "हॉस्टल मेस (Hostel Mess) लॉन ईस्ट रोड पर स्थित है। समय: नाश्ता (7–9 AM), लंच (11:30–2 PM), चाय (5–6:30 PM) और डिनर (7:30–9 PM)।",
            "ta": "விடுதி மெஸ் (Hostel Mess) லான் ஈஸ்ட் சாலையில் உள்ளது. காலை உணவு (7–9 AM), மதியம் (11:30–2 PM), தேநீர் (5–6:30 PM), இரவு (7:30–9 PM).",
            "te": "హాస్టల్ మెస్ (Hostel Mess) లాన్ ఈస్ట్ రోడ్‌లో ఉంది. అల్పాహారం (7–9 AM), మధ్యాహ్న భోజనం (11:30–2 PM), టీ (5–6:30 PM), రాత్రి భోజనం (7:30–9 PM).",
            "ml": "ഹോസ്റ്റൽ മെസ് (Hostel Mess) ലോൺ ഈസ്റ്റ് റോഡിലാണ്. പ്രഭാതഭക്ഷണം (7–9 AM), ഉച്ചഭക്ഷണം (11:30–2 PM), ചായ (5–6:30 PM), അത്താഴം (7:30–9 PM)."
        },
    },
    {
        "topic_key": "ATMS",
        "node_id": "ATM",
        "category": "facility",
        "title": "Campus ATMs",
        "content_en": (
            "Two Federal Bank ATMs operate on campus: ATM 1 near D Block Road / Admission Block (ATM) and ATM 2 beside the Fee Counter & Library (ATM2)."
        ),
        "keywords": "atm, bank, cash, federal bank, money, withdraw",
        "translations": {
            "kn": "ಕ್ಯಾಂಪಸ್‌ನಲ್ಲಿ ಎರಡು ಫೆಡರಲ್ ಬ್ಯಾಂಕ್ ಎಟಿಎಂಗಳಿವೆ: ಒಂದು ಡಿ ಬ್ಲಾಕ್ ಬಳಿ (ATM) ಮತ್ತು ಇನ್ನೊಂದು ಫೀ ಕೌಂಟರ್ ಪಕ್ಕದಲ್ಲಿ (ATM2).",
            "hi": "कैंपस में दो फेडरल बैंक एटीएम हैं: एक डी ब्लॉक के पास (ATM) और दूसरा फीस काउंटर के बगल में (ATM2)।",
            "ta": "வளாகத்தில் இரண்டு ஃபெடரல் வங்கி ஏடிஎம்கள் உள்ளன: ஒன்று D பிளாக் அருகே (ATM), மற்றொன்று கட்டண கவுண்டர் அருகே (ATM2).",
            "te": "క్యాంపస్‌లో రెండు ఫెడరల్ బ్యాంక్ ATMలు ఉన్నాయి: ఒకటి D బ్లాక్ దగ్గర (ATM), మరొకటి ఫీజు కౌంటర్ పక్కన (ATM2).",
            "ml": "ക്യാമ്പസിൽ രണ്ട് ഫെഡറൽ ബാങ്ക് എടിഎമ്മുകൾ ഉണ്ട്: ഒന്ന് D ബ്ലോക്കിന് സമീപവും (ATM) മറ്റൊന്ന് ഫീസ് കൗണ്ടറിന് സമീപവും (ATM2)."
        },
    },
    {
        "topic_key": "BUS_TRANSPORT",
        "node_id": "BB",
        "category": "transport",
        "title": "University Shuttle & Bus Boarding",
        "content_en": (
            "University buses and shuttles operate from two designated points: Bus Boarding (BB) along Main Avenue near the Football Court, "
            "and Bus Point 2 (BP2) just inside Gate 2."
        ),
        "keywords": "bus, shuttle, transport, bus boarding, bus point 2, pickup, drop off",
        "translations": {
            "kn": "ವಿಶ್ವವಿದ್ಯಾಲಯದ ಬಸ್‌ಗಳು ಮೇನ್ ಅವೆನ್ಯೂದಲ್ಲಿರುವ ಬಸ್ ಬೋರ್ಡಿಂಗ್ (BB) ಮತ್ತು ಗೇಟ್ 2 ಬಳಿಯ ಬಸ್ ಪಾಯಿಂಟ್ 2 (BP2) ನಿಂದ ಹೊರಡುತ್ತವೆ.",
            "hi": "विश्वविद्यालय की बसें मेन एवेन्यू पर बस बोर्डिंग (BB) और गेट 2 के पास बस पॉइंट 2 (BP2) से चलती हैं।",
            "ta": "பல்கலைக்கழக பேருந்துகள் மெயின் அவென்யூவில் உள்ள பஸ் போர்டிங் (BB) மற்றும் கேட் 2 அருகிலுள்ள பஸ் பாயிண்ட் 2 (BP2) ஆகிய இடங்களில் இருந்து இயக்கப்படுகின்றன.",
            "te": "యూనివర్సిటీ బస్సులు మెయిన్ అవెన్యూలోని బస్ బోర్డింగ్ (BB) మరియు గేట్ 2 దగ్గర ఉన్న బస్ పాయింట్ 2 (BP2) నుండి నడుస్తాయి.",
            "ml": "യൂണിവേഴ്സിറ്റി ബസുകൾ മെയിൻ അവന്യൂവിലെ ബസ് ബോർഡിംഗ് (BB), ഗേറ്റ് 2-ന് സമീപമുള്ള ബസ് പോയിന്റ് 2 (BP2) എന്നിവിടങ്ങളിൽ നിന്ന് പുറപ്പെടുന്നു."
        },
    },
    {
        "topic_key": "ACADEMIC_BLOCKS",
        "node_id": "D",
        "category": "academic",
        "title": "Academic Blocks (D–U, HR, MBA, COE, DSA)",
        "content_en": (
            "The western Academic Spine houses Blocks D, E, F, L (west wing) and H, J, K, N, P, Q, R, S, U (central/south wing), "
            "all reachable via Academic Spine Road and West Loop Road. Central/East blocks include HR Block, Fee Counter (FEE), COE, DSA, and MBA / School of Management (MBA)."
        ),
        "keywords": "d block, e block, f block, l block, h block, j block, k block, n block, p block, q block, r block, s block, u block, mba, som, hr, coe, dsa, classes, department",
        "translations": {
            "kn": "ಪಶ್ಚಿಮ ಅಕಾಡೆಮಿಕ್ ಸ್ಪೈನ್‌ನಲ್ಲಿ D, E, F, L, H, J, K, N, P, Q, R, S, U ಬ್ಲಾಕ್‌ಗಳಿವೆ. ಮಧ್ಯ ಮತ್ತು ಪೂರ್ವ ಭಾಗದಲ್ಲಿ HR, FEE, COE, DSA ಮತ್ತು MBA/SOM ಬ್ಲಾಕ್‌ಗಳಿವೆ.",
            "hi": "पश्चिमी एकेडमिक स्पाइन में D, E, F, L, H, J, K, N, P, Q, R, S, U ब्लॉक हैं। मध्य और पूर्व में HR, FEE, COE, DSA और MBA/SOM ब्लॉक स्थित हैं।",
            "ta": "மேற்கு அகாடமிக் ஸ்பைனில் D, E, F, L, H, J, K, N, P, Q, R, S, U பிளாக்குகள் உள்ளன. மைய/கிழக்கில் HR, FEE, COE, DSA மற்றும் MBA/SOM பிளாக்குகள் உள்ளன.",
            "te": "పశ్చిమ అకడమిక్ స్పైన్‌లో D, E, F, L, H, J, K, N, P, Q, R, S, U బ్లాక్‌లు ఉన్నాయి. మధ్య/తూర్పులో HR, FEE, COE, DSA మరియు MBA/SOM బ్లాక్‌లు ఉన్నాయి.",
            "ml": "പടിഞ്ഞാറൻ അക്കാദമിക് സ്പൈനിൽ D, E, F, L, H, J, K, N, P, Q, R, S, U ബ്ലോക്കുകളുണ്ട്. മധ്യ-കിഴക്ക് ഭാഗങ്ങളിൽ HR, FEE, COE, DSA, MBA/SOM ബ്ലോക്കുകൾ സ്ഥിതി ചെയ്യുന്നു."
        },
    },
    {
        "topic_key": "DSA_AI_INFO",
        "node_id": None,
        "category": "system",
        "title": "DSA & AI/ML Routing Architecture",
        "content_en": (
            "Campus Connect 3D uses a centralized Weighted Adjacency List graph with a custom Binary Min-Heap to run Dijkstra's Algorithm and A* "
            "with an admissible Euclidean heuristic. In Fastest (AI Time) mode, a scikit-learn Random Forest Regressor trained and evaluated on campus "
            "walking telemetry predicts edge traversal seconds from distance, crowd congestion, pathway type, weather, and rush-hour slot."
        ),
        "keywords": "dijkstra, a*, astar, algorithm, minheap, adjacency list, machine learning, random forest, ai",
        "translations": {
            "kn": "ಈ ವ್ಯವಸ್ಥೆಯು ಬೈನರಿ ಮಿನ್-ಹೀಪ್ ಆಧಾರಿತ Dijkstra ಮತ್ತು A* ಅಲ್ಗಾರಿದಮ್‌ಗಳು ಹಾಗೂ Random Forest AI ನಡಿಗೆ ಸಮಯ ಮುನ್ಸೂಚಕವನ್ನು ಬಳಸುತ್ತದೆ.",
            "hi": "यह प्रणाली बाइनरी मिन-हीप आधारित Dijkstra और A* एल्गोरिदम तथा Random Forest AI वॉकिंग-टाइम मॉडल का उपयोग करती है।",
            "ta": "இந்த அமைப்பு பைனரி மின்-ஹீப் அடிப்படையிலான Dijkstra, A* மற்றும் Random Forest AI நடை நேரக் கணிப்பியைப் பயன்படுத்துகிறது.",
            "te": "ఈ సిస్టమ్ బైనరీ మిన్-హీప్ ఆధారిత Dijkstra మరియు A* అల్గారిథమ్‌లను మరియు Random Forest AI నడక సమయ అంచనా మోడల్‌ను ఉపయోగిస్తుంది.",
            "ml": "ഈ സംവിധാനം ബൈനറി മിൻ-ഹീപ്പ് അധിഷ്ഠിത Dijkstra, A* അൽഗോരിതങ്ങളും Random Forest AI നടത്ത സമയ പ്രവചനവും ഉപയോഗിക്കുന്നു."
        },
    },
]


def _px_to_latlon(x_px: float, y_px: float) -> Tuple[float, float]:
    b = CAMPUS_CONFIG["gpsBounds"]
    u = x_px / CAMPUS_CONFIG["mapWidth"]
    v = y_px / CAMPUS_CONFIG["mapHeight"]
    lat = round(b["latN"] - v * (b["latN"] - b["latS"]), 6)
    lon = round(b["lonW"] + u * (b["lonE"] - b["lonW"]), 6)
    return lat, lon


def _resolve_road_name(a: str, b: str, kind: str) -> str:
    for road_name, pairs in ROAD_GROUPS.items():
        if f"{a}-{b}" in pairs or f"{b}-{a}" in pairs:
            return road_name
    return "Campus Footpath" if kind == "f" else "Campus Road"


def seed_database(db: Session) -> None:
    if db.query(CampusNode).count() == 0:
        building_map = {b[0]: b for b in RAW_BUILDINGS}
        for idx, (nid, (name, x_px, y_px, cat)) in enumerate(RAW_NODES.items(), start=1):
            lat, lon = _px_to_latlon(x_px, y_px)
            desc = ""
            if nid in building_map:
                floors = building_map[nid][5]
                lift_txt = "with lift & stairs" if floors >= 4 else "with stairs"
                desc = f"{name or nid} ({floors}-storey block {lift_txt})."
            elif name:
                desc = f"{name} on the Presidency University campus."

            db.add(
                CampusNode(
                    id=nid,
                    node_num=idx,
                    name=name,
                    category=cat,
                    x_px=float(x_px),
                    y_px=float(y_px),
                    lat=lat,
                    lon=lon,
                    description=desc,
                    accessibility_info="Step-free paved access" if cat != "sports" else "Accessible via paved sports perimeter path",
                    is_accessible=True,
                    is_restricted=False,
                )
            )
        db.flush()

        for bid, bx, by, bw, bh, floors in RAW_BUILDINGS:
            nm = RAW_NODES[bid][0] or f"{bid} Block"
            db.add(
                Building(
                    id=bid,
                    name=nm,
                    x_px=float(bx),
                    y_px=float(by),
                    width_px=float(bw),
                    height_px=float(bh),
                    floors=int(floors),
                    has_lift=floors >= 4,
                    has_ramp=True,
                    description=f"{nm} — {floors} floors, {'elevator + staircase access' if floors >= 4 else 'staircase access'}.",
                )
            )

        for pid, px, py, pw, ph, vkind, fill_ratio, cap_label in RAW_PARKING_LOTS:
            db.add(
                ParkingLot(
                    id=pid,
                    x_px=float(px),
                    y_px=float(py),
                    width_px=float(pw),
                    height_px=float(ph),
                    vehicle_kind=vkind,
                    fill_ratio=float(fill_ratio),
                    capacity_label=cap_label,
                )
            )

        for idx, (a, b, kind) in enumerate(RAW_EDGES, start=1):
            ax, ay = RAW_NODES[a][1], RAW_NODES[a][2]
            bx, by = RAW_NODES[b][1], RAW_NODES[b][2]
            dist_m = max(1, int(round(math.hypot(ax - bx, ay - by) * CAMPUS_CONFIG["metersPerPixel"])))
            is_ave = (a, b) in AVENUE_PAIRS or (b, a) in AVENUE_PAIRS
            ptype = "ave" if is_ave else kind
            db.add(
                CampusEdge(
                    edge_code=f"E{idx:03d}",
                    source_id=a,
                    target_id=b,
                    distance_m=dist_m,
                    pathway_type=ptype,
                    road_name=_resolve_road_name(a, b, kind),
                    is_one_way=False,
                    is_accessible=True,
                    is_closed=False,
                    maintenance_status="open",
                    restriction_note="",
                )
            )
        db.flush()

    settings = get_settings()

    if settings.is_production:
        # Production safety: never seed hardcoded weak demo credentials on startup.
        admin_count = db.query(User).filter(User.role == "admin").count()
        if admin_count == 0:
            adm_uname = (settings.INITIAL_ADMIN_USERNAME or "").strip().lower()
            adm_email = (settings.INITIAL_ADMIN_EMAIL or "").strip().lower()
            adm_pwd = settings.INITIAL_ADMIN_PASSWORD or ""
            if adm_uname and adm_email and len(adm_pwd.strip()) >= 12:
                exists = db.query(User).filter(or_(User.username == adm_uname, User.email == adm_email)).first()
                if not exists:
                    db.add(
                        User(
                            username=adm_uname,
                            email=adm_email,
                            full_name=(settings.INITIAL_ADMIN_FULL_NAME or "Campus Operations Admin").strip(),
                            role="admin",
                            password_hash=hash_password(adm_pwd),
                            department="Campus Infrastructure & IT",
                            reg_no="ADM-PU-001",
                            is_active=True,
                        )
                    )
                    db.flush()
                    logger.info("Bootstrapped initial production administrator account from environment variables.")
            else:
                logger.info(
                    "Production startup: zero admin accounts found. Set INITIAL_ADMIN_USERNAME, "
                    "INITIAL_ADMIN_EMAIL, and INITIAL_ADMIN_PASSWORD (>=12 chars) or import existing DB."
                )
    elif db.query(User).count() == 0:
        student = User(
            username="student",
            email="student@presidencyuniversity.in",
            full_name="Aarav Sharma",
            role="student",
            password_hash=hash_password("Student@123"),
            department="School of Computer Science & Engineering",
            reg_no="20241CSE0142",
            is_active=True,
        )
        faculty = User(
            username="faculty",
            email="faculty@presidencyuniversity.in",
            full_name="Dr. Priya Nair",
            role="faculty",
            password_hash=hash_password("Faculty@123"),
            department="Department of Computer Science & AI",
            reg_no="FAC-PU-089",
            is_active=True,
        )
        admin = User(
            username="admin",
            email="admin@presidencyuniversity.in",
            full_name="Campus Operations Admin",
            role="admin",
            password_hash=hash_password("Admin@123"),
            department="Campus Infrastructure & IT",
            reg_no="ADM-PU-001",
            is_active=True,
        )
        db.add_all([student, faculty, admin])
        db.flush()

        # Seed initial realistic favorites & history for local development/testing only
        db.add_all([
            FavoriteLocation(user_id=student.id, node_id="D", label="CSE Classes (D Block)"),
            FavoriteLocation(user_id=student.id, node_id="LIB", label="Central Library"),
            FavoriteLocation(user_id=student.id, node_id="FOOD1", label="D Block Food Point"),
            FavoriteLocation(user_id=faculty.id, node_id="HR", label="HR & Admin Plaza"),
            FavoriteLocation(user_id=faculty.id, node_id="F2W", label="Faculty 2W Parking"),
            FavoriteLocation(user_id=faculty.id, node_id="MBA", label="School of Management"),
        ])
        db.add_all([
            NavigationHistory(
                user_id=student.id, role="student", source_id="S2W", destination_id="D",
                algorithm="astar", weight_mode="distance", distance_m=472, duration_sec=350.0
            ),
            NavigationHistory(
                user_id=student.id, role="student", source_id="D", destination_id="LIB",
                algorithm="dijkstra", weight_mode="time", distance_m=284, duration_sec=218.0
            ),
            NavigationHistory(
                user_id=faculty.id, role="faculty", source_id="F4W", destination_id="AUD",
                algorithm="dijkstra", weight_mode="distance", distance_m=256, duration_sec=192.0
            ),
        ])

    if db.query(KnowledgeEntry).count() == 0:
        for item in KNOWLEDGE_SEED:
            tr_data = KB_TRANSLATIONS.get(item["topic_key"], item["translations"])
            db.add(
                KnowledgeEntry(
                    topic_key=item["topic_key"],
                    node_id=item["node_id"],
                    category=item["category"],
                    title=item["title"],
                    content_en=item["content_en"],
                    translations_json=json.dumps(tr_data, ensure_ascii=False),
                    keywords=item["keywords"],
                    is_faq=True,
                )
            )
    else:
        for item in KNOWLEDGE_SEED:
            existing_kb = db.query(KnowledgeEntry).filter(KnowledgeEntry.topic_key == item["topic_key"]).first()
            if existing_kb and (not existing_kb.translations_json or existing_kb.translations_json.strip() in ("", "{}")):
                tr_data = KB_TRANSLATIONS.get(item["topic_key"], item["translations"])
                existing_kb.translations_json = json.dumps(tr_data, ensure_ascii=False)

    if db.query(Announcement).count() == 0:
        db.add_all([
            Announcement(
                title="Annual Tech Symposium at Main Auditorium",
                body="All B.Tech, BCA & MCA students and faculty are invited to the Tech Symposium in Main Auditorium (AUD) at 10:00 AM.",
                target_role="all",
                priority="important",
            ),
            Announcement(
                title="Central Library Extended Hours During Exams",
                body="Knowledge Resource Centre (LIB) remains open until 8:30 PM on weekdays. Carry your university ID card.",
                target_role="student",
                priority="normal",
            ),
            Announcement(
                title="Faculty Research Review Meeting at HR Block",
                body="Department coordinators meet at HR Block Conference Room at 2:30 PM. Faculty parking available at F2W and F4W.",
                target_role="faculty",
                priority="normal",
            ),
        ])

    db.commit()
