"""Language Isolation, Translation Validation & Speech Normalization Service."""

import re
from typing import Dict, List, Optional, Tuple

from .campus_vocabulary import BLOCK_LETTER_PHONETICS, BLOCK_WORD_LOCAL

# Unicode script ranges for strict target-language verification across the 6 languages
INDIC_SCRIPT_RANGES: Dict[str, Tuple[int, int]] = {
    "kn": (0x0C80, 0x0CFF),
    "hi": (0x0900, 0x097F),
    "ta": (0x0B80, 0x0BFF),
    "te": (0x0C00, 0x0C7F),
    "ml": (0x0D00, 0x0D7F),
}

# Official technical/campus terms explicitly permitted in non-English text display
ALLOWED_LATIN_TOKENS = {
    "d", "e", "f", "h", "j", "k", "l", "n", "p", "q", "r", "s", "u",
    "block", "main", "gate", "hr", "mba", "som", "coe", "dsa", "atm", "atm2",
    "o.a.t", "oat", "lib", "med", "adm", "reg", "fee", "aud", "fountain",
    "plaza", "library", "dijkstra", "random", "forest", "ai", "ml", "3d", "2d",
    "360", "gps", "min", "sec", "m", "am", "pm", "s2w", "f2w", "f4w", "p4w",
    "msp", "vp", "bp2", "bb", "fb", "bbc", "vbl", "cn", "hm", "ieee", "springer",
}

# Phrasing phrases used to catch leaked untranslated English prose inside Indic output
LEAKED_ENGLISH_PHRASES = (
    "here is the walkable route",
    "you can ask me about",
    "from your current point",
    "click 'show route",
    "located along",
    "situated at the",
    "storey block with",
    "Step-free paved",
)

SPEECH_WORD_MAP: Dict[str, Dict[str, str]] = {
    "en": {
        "approx": "about",
        "to": "to",
        "m_unit": "meters",
        "min_unit": "minutes",
        "sec_unit": "seconds",
    },
    "kn": {
        "approx": "ಸುಮಾರು",
        "to": "ಗೆ",
        "m_unit": "ಮೀಟರ್",
        "min_unit": "ನಿಮಿಷ",
        "sec_unit": "ಸೆಕೆಂಡು",
    },
    "hi": {
        "approx": "लगभग",
        "to": "से",
        "m_unit": "मीटर",
        "min_unit": "मिनट",
        "sec_unit": "सेकंड",
    },
    "ta": {
        "approx": "சுமார்",
        "to": "நோக்கி",
        "m_unit": "மீட்டர்",
        "min_unit": "நிமிடம்",
        "sec_unit": "விநாடி",
    },
    "te": {
        "approx": "సుమారు",
        "to": "కు",
        "m_unit": "మీటర్లు",
        "min_unit": "నిమిషాలు",
        "sec_unit": "సెకన్లు",
    },
    "ml": {
        "approx": "ഏകദേശം",
        "to": "ലേക്ക്",
        "m_unit": "മീറ്റർ",
        "min_unit": "മിനിറ്റ്",
        "sec_unit": "സെക്കൻഡ്",
    },
}

SPEECH_ACRONYM_MAP: Dict[str, Dict[str, str]] = {
    "HR": {"kn": "ಎಚ್ ಆರ್", "hi": "एच आर", "ta": "எச் ஆர்", "te": "హెచ్ ఆర్", "ml": "എച്ച് ആർ"},
    "MBA": {"kn": "ಎಂ ಬಿ ಎ", "hi": "एम बी ए", "ta": "எம் பி ஏ", "te": "ఎం బి ఏ", "ml": "എം ബി എ"},
    "SOM": {"kn": "ಎಸ್ ಒ ಎಂ", "hi": "एस ओ एम", "ta": "எஸ் ஓ எம்", "te": "ఎస్ ఓ ఎం", "ml": "എസ് ഒ എം"},
    "COE": {"kn": "ಸಿ ಒ ಇ", "hi": "सी ओ ई", "ta": "சி ஓ இ", "te": "సి ఓ ఇ", "ml": "സി ഒ ഇ"},
    "DSA": {"kn": "ಡಿ ಎಸ್ ಎ", "hi": "डी एस ए", "ta": "டி எஸ் ஏ", "te": "డి ఎస్ ఎ", "ml": "ഡി എസ് എ"},
    "ATM2": {"kn": "ಎಟಿಎಂ ಎರಡು", "hi": "एटीएम दो", "ta": "ஏடிஎம் இரண்டு", "te": "ఏటీఎం రెండు", "ml": "എടിഎം രണ്ട്"},
    "ATM": {"kn": "ಎಟಿಎಂ", "hi": "एटीएम", "ta": "ஏடிஎம்", "te": "ఏటీఎం", "ml": "എടിഎം"},
    "O.A.T": {"kn": "ತೆರೆದ ರಂಗಮಂದಿರ", "hi": "ओपन एयर थिएटर", "ta": "திறந்தவெளி அரங்கம்", "te": "ఓపెన్ ఎయిర్ థియేటర్", "ml": "ഓപ്പൺ എയർ തിയേറ്റർ"},
    "360°": {"en": "360 degree", "kn": "360 ಡಿಗ್ರಿ", "hi": "360 डिग्री", "ta": "360 டிகிரி", "te": "360 డిగ్రీ", "ml": "360 ഡിഗ്രി"},
    "3D": {"en": "3 D", "kn": "ತ್ರೀ ಡಿ", "hi": "थ्री डी", "ta": "திரீ டி", "te": "త్రీ డి", "ml": "ത്രീ ഡി"},
    "2D": {"en": "2 D", "kn": "ಟು ಡಿ", "hi": "टू डी", "ta": "டூ டி", "te": "టూ డి", "ml": "ടൂ ഡി"},
}


def _script_counts(text: str) -> Dict[str, int]:
    counts: Dict[str, int] = {k: 0 for k in INDIC_SCRIPT_RANGES}
    counts["latin"] = 0
    for ch in text:
        code = ord(ch)
        if (65 <= code <= 90) or (97 <= code <= 122):
            counts["latin"] += 1
            continue
        for lang_code, (lo, hi) in INDIC_SCRIPT_RANGES.items():
            if lo <= code <= hi:
                counts[lang_code] += 1
                break
    return counts


def validate_language_output(
    text: str,
    target_lang: str,
    fallback_text: str,
) -> dict:
    """
    Validate translation completeness, target Unicode script presence,
    absence of unintended cross-script language mixing, and absence of untranslated English prose.
    Falls back cleanly to verified `fallback_text` if validation fails.
    """
    candidate = (text or "").strip()
    issues: List[str] = []

    if not candidate:
        return {
            "valid": False,
            "text": fallback_text,
            "fallback_used": True,
            "target_lang": target_lang,
            "issues": ["empty_response"],
        }

    counts = _script_counts(candidate)

    # Check cross-script contamination across Indic languages
    other_scripts = [
        sc for sc, n in counts.items()
        if sc in INDIC_SCRIPT_RANGES and sc != target_lang and n > 0
    ]
    if other_scripts:
        issues.append(f"cross_script_mixing:{','.join(other_scripts)}")

    if target_lang == "en":
        if counts["latin"] < 4:
            issues.append("insufficient_english_text")
    else:
        target_chars = counts.get(target_lang, 0)
        if target_chars < 6:
            issues.append(f"missing_target_script:{target_lang}")

        # Catch leaked multi-word English sentences inside Indian language outputs
        low = candidate.lower()
        if any(phrase in low for phrase in LEAKED_ENGLISH_PHRASES):
            issues.append("leaked_english_clause")

        # Count non-whitelisted Latin words (>2 letters)
        latin_words = [
            w for w in re.findall(r"[A-Za-z]+", low)
            if len(w) > 2 and w not in ALLOWED_LATIN_TOKENS
        ]
        if len(latin_words) > 4:
            issues.append(f"untranslated_english_words:{','.join(latin_words[:5])}")

    # Check sentence punctuation termination cleanly
    if candidate[-1] not in ".!?।:":
        candidate = candidate + ("।" if target_lang == "hi" else ".")

    if issues:
        # Validate fallback too so it never leaks mixed text
        safe_fb = (fallback_text or candidate).strip()
        if safe_fb and safe_fb[-1] not in ".!?।:":
            safe_fb = safe_fb + ("।" if target_lang == "hi" else ".")
        return {
            "valid": False,
            "text": safe_fb,
            "fallback_used": True,
            "target_lang": target_lang,
            "issues": issues,
        }

    return {
        "valid": True,
        "text": candidate,
        "fallback_used": False,
        "target_lang": target_lang,
        "issues": [],
    }


def prepare_speech_text(text: str, lang: str = "en") -> str:
    """
    Normalize text for smooth, natural Text-to-Speech pronunciation in the chosen language:
    - Strip markdown, emojis, parenthetical technical IDs e.g. (MG)/(LIB)/(S2W)
    - Convert symbols (~, ->, /, ·) and abbreviations (m, min, sec) into spoken words
    - Render campus block names & acronyms phonetically in Indian scripts so TTS voices
      do not stumble or switch accents mid-sentence.
    """
    s = (text or "").strip()
    if not s:
        return ""

    sw = SPEECH_WORD_MAP.get(lang, SPEECH_WORD_MAP["en"])

    # Remove markdown & emojis/decorative symbols
    s = s.replace("**", "").replace("*", "").replace("`", "")
    s = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]+", " ", s)
    s = s.replace("1 turn(s)", "1 turn").replace("turn(s)", "turns")
    s = re.sub(r"^(?:Step|ಹಂತ|चरण|படி|దశ|ഘട്ടം)\s*\d+\s*:\s*", lambda m: m.group(0).replace(":", ", "), s, flags=re.M)

    # Remove parenthetical short uppercase/alphanumeric node codes e.g. (MG), (LIB), (S2W), (O.A.T)
    s = re.sub(r"\(([A-Z0-9.]{1,6})\)", "", s)

    # Replace route arrows & tilde approximations with natural speech pauses/words
    s = s.replace("→", f" {sw['to']} ").replace("->", f" {sw['to']} ")
    s = s.replace("·", ", ")
    s = re.sub(r"~\s*(\d)", rf"{sw['approx']} \1", s)

    # Convert standalone short metric units ONLY (avoid double-suffixing full words like ಮೀಟರ್ / మీటర్లు / മീറ്റർ)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*(?:ಮೀ|मी|மீ|మీ|മീ)(?=[\s.,)!?]|$)", rf"\1 {sw['m_unit']}", s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*m(?=[\s.,)!?]|$)", rf"\1 {sw['m_unit']}", s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*min(?=[\s.,)!?]|$)", rf"\1 {sw['min_unit']}", s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*sec(?=[\s.,)!?]|$)", rf"\1 {sw['sec_unit']}", s)

    # For Indic languages, replace English letter block tokens & acronyms with target-script phonetics
    if lang != "en":
        blk_word = BLOCK_WORD_LOCAL.get(lang, "Block")
        for letter, pmap in BLOCK_LETTER_PHONETICS.items():
            target_letter = pmap.get(lang, letter)
            s = re.sub(rf"\b{letter}\s+Block\b", f"{target_letter} {blk_word}", s, flags=re.I)
            s = re.sub(rf"\b{letter}\s*-(\d{{3}})\b", rf"{target_letter} \1", s, flags=re.I)

        for acr, amap in SPEECH_ACRONYM_MAP.items():
            if lang in amap:
                s = re.sub(rf"\b{re.escape(acr)}\b", amap[lang], s)

        # Normalize slash in Entry/Exit or A/B inside speech
        s = s.replace("/", ", ")
    else:
        for acr, amap in SPEECH_ACRONYM_MAP.items():
            if "en" in amap:
                s = re.sub(rf"\b{re.escape(acr)}\b", amap["en"], s)
        s = s.replace("/", " or ")

    # Normalize colons & newlines into natural conversational pauses without comma-dot clusters
    s = re.sub(r":\s*\n+", ". ", s)
    s = re.sub(r"\n+", ". ", s)
    s = re.sub(r":\s*", ", ", s)
    s = re.sub(r"[,;]\s*\.", ".", s)
    s = re.sub(r"\.\s*[,;]", ".", s)
    s = re.sub(r"\s*,\s*,+", ", ", s)
    s = re.sub(r"\.\s*\.+", ".", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s
