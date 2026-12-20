import os
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = BACKEND_DIR / "test_voice_multilingual.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"

from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.translation_service import INDIC_SCRIPT_RANGES, prepare_speech_text, validate_language_output  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()


def _assert_no_cross_script(text: str, target_lang: str) -> None:
    for ch in text:
        code = ord(ch)
        for lang_code, (lo, hi) in INDIC_SCRIPT_RANGES.items():
            if lo <= code <= hi:
                assert lang_code == target_lang, f"Cross-script leak: found {lang_code} char {ch!r} inside {target_lang} output: {text!r}"


def test_supported_locales_and_db_vocabulary(client):
    langs = client.get("/api/chatbot/languages")
    assert langs.status_code == 200
    items = {x["code"]: x for x in langs.json()["languages"]}
    assert set(items.keys()) == {"en", "kn", "hi", "ta", "te", "ml"}
    expected_locales = {
        "en": "en-IN",
        "kn": "kn-IN",
        "hi": "hi-IN",
        "ta": "ta-IN",
        "te": "te-IN",
        "ml": "ml-IN",
    }
    for code, loc in expected_locales.items():
        assert items[code]["bcp47"] == loc
        assert items[code]["sample_prompt"]

    vocab = client.get("/api/chatbot/vocabulary")
    assert vocab.status_code == 200
    vdata = vocab.json()
    ids = {loc["id"] for loc in vdata["locations"]}
    for required in ("MG", "L", "D", "HR", "FT", "FB", "BBC", "LIB", "MED", "S2W", "BB", "ADM", "AUD"):
        assert required in ids


def test_clean_seeded_kb_translations_have_zero_cross_script_leak(client):
    res = client.get("/api/chatbot/knowledge")
    assert res.status_code == 200
    entries = res.json()["entries"]
    assert len(entries) >= 14
    for entry in entries:
        for lang_code in ("kn", "hi", "ta", "te", "ml"):
            txt = entry["translations"].get(lang_code, "")
            assert txt.strip(), f"Missing {lang_code} translation on {entry['topic_key']}"
            _assert_no_cross_script(txt, lang_code)


def test_greetings_across_all_6_languages(client):
    greetings = {
        "en": "Hello",
        "kn": "ನಮಸ್ಕಾರ",
        "hi": "नमस्ते",
        "ta": "வணக்கம்",
        "te": "నమస్కారం",
        "ml": "നമസ്കാരം",
    }
    for lang, q in greetings.items():
        r = client.post("/api/chatbot/ask", json={"query": q, "language": lang, "current_source": "L"})
        assert r.status_code == 200
        d = r.json()
        assert d["intent"] == "greeting"
        assert d["was_answered"] is True
        assert d["translation_validation"]["valid"] is True
        _assert_no_cross_script(d["reply"], lang)
        _assert_no_cross_script(d["speech_text"], lang)


def test_prompt_scenarios_strict_language_isolation(client):
    scenarios = [
        ("kn", "How can I reach D Block?", "navigation", "D"),
        ("hi", "Where is the library?", "location_lookup", "LIB"),
        ("ta", "Take me to Main Gate", "navigation", "MG"),
        ("te", "Where is Medical Room?", "location_lookup", "MED"),
        ("ml", "Take me to D Block", "navigation", "D"),
        ("en", "How can I reach L Block from Main Gate?", "navigation", "L"),
    ]
    for lang, query, expected_intent, expected_node in scenarios:
        r = client.post("/api/chatbot/ask", json={"query": query, "language": lang, "current_source": "L"})
        assert r.status_code == 200
        d = r.json()
        assert d["was_answered"] is True
        assert d["language"] == lang
        assert d["intent"] == expected_intent
        assert d["translation_validation"]["valid"] is True
        assert d["action"] and d["action"]["destination_id"] == expected_node

        # Verify pure target script in BOTH chat reply and TTS speech output
        _assert_no_cross_script(d["reply"], lang)
        _assert_no_cross_script(d["speech_text"], lang)

        # Verify speech_text has no raw markdown, dots, tilde, or parenthetical ID codes
        assert "**" not in d["speech_text"]
        assert "·" not in d["speech_text"]
        assert "~" not in d["speech_text"]
        assert "(LIB)" not in d["speech_text"] and "(MG)" not in d["speech_text"]

        # For Indic responses with navigation, confirm localized direction steps use no cross-script chars
        if d["navigation"] and d["navigation"]["routes"]:
            for step in d["navigation"]["routes"][0]["directions"]:
                _assert_no_cross_script(step["localized_text"], lang)
                _assert_no_cross_script(step.get("speech_text", ""), lang)


def test_campus_asr_normalization_and_phonetics(client):
    noisy_queries = [
        ("Take me to deblock from el block", "L", "D"),
        ("How can I reach medical center from hell block?", "L", "MED"),
        ("Navigate to hr plaza from fountain circle", "FT", "HR"),
        ("Take me to central librari from admission block", "ADM", "LIB"),
    ]
    for q, exp_src, exp_dst in noisy_queries:
        r = client.post("/api/chatbot/ask", json={"query": q, "language": "en", "current_source": "L"})
        assert r.status_code == 200
        d = r.json()
        assert d["was_answered"] is True
        assert d["intent"] == "navigation"
        assert d["navigation"]["source_id"] == exp_src
        assert d["navigation"]["destination_id"] == exp_dst


def test_translation_validator_rejects_language_mixing():
    safe_hi = "केंद्रीय पुस्तकालय सेंट्रल प्लाजा में स्थित है।"
    mixed_hi_with_kn = "केंद्रीय पुस्तकालय ಪಕ್ಕದಲ್ಲಿ स्थित है।"
    res_mixed = validate_language_output(mixed_hi_with_kn, "hi", safe_hi)
    assert res_mixed["valid"] is False
    assert res_mixed["fallback_used"] is True
    assert res_mixed["text"] == safe_hi

    leaked_en_in_kn = "From your current point this building is situated along the main road."
    safe_kn = "ನಿಮ್ಮ ಪ್ರಸ್ತುತ ಸ್ಥಳದಿಂದ ಇದು ಮುಖ್ಯ ರಸ್ತೆಯಲ್ಲಿದೆ."
    res_en_leak = validate_language_output(leaked_en_in_kn, "kn", safe_kn)
    assert res_en_leak["valid"] is False
    assert res_en_leak["fallback_used"] is True
    assert res_en_leak["text"] == safe_kn

    # Verify speech normalizer formats units and Indic block phonetics cleanly
    kn_speech = prepare_speech_text("**D Block** ನಿಂದ **L Block** ಗೆ 148 m · ~2.1 min.", "kn")
    assert "**" not in kn_speech
    assert "·" not in kn_speech
    assert "ಮೀಟರ್" in kn_speech
    assert "ಡಿ ಬ್ಲಾಕ್" in kn_speech


def test_node_without_kb_entry_still_stays_in_target_language(client):
    # "East Entry Point" has no KnowledgeEntry row; must use localize_node_summary (never English fallback)
    for lang in ("kn", "hi", "ta", "te", "ml"):
        for q in ("Where is E Block?", "Where is East Entry Point?"):
            r = client.post("/api/chatbot/ask", json={"query": q, "language": lang, "current_source": "L"})
            assert r.status_code == 200
            d = r.json()
            assert d["was_answered"] is True
            assert d["translation_validation"]["valid"] is True
            _assert_no_cross_script(d["reply"], lang)
            _assert_no_cross_script(d["speech_text"], lang)
            assert "storey block" not in d["reply"].lower()
            assert "on the presidency university campus" not in d["reply"].lower()


def test_tts_endpoint_handles_all_6_languages_or_graceful_503(client):
    samples = {
        "en": "Walk straight along Main Avenue towards Fountain.",
        "kn": "ಡಿ ಬ್ಲಾಕ್ ಕಡೆಗೆ ನೇರವಾಗಿ ಮುಂದುವರಿಯಿರಿ.",
        "hi": "डी ब्लॉक की ओर सीधे आगे बढ़ें।",
        "ta": "டி பிளாக் நோக்கி நேராகச் செல்லுங்கள்.",
        "te": "డి బ్లాక్ వైపు నేరుగా వెళ్ళండి.",
        "ml": "ഡി ബ്ലോക്ക് ഭാഗത്തേക്ക് നേരെ നടക്കുക.",
    }
    for lang, txt in samples.items():
        t0 = time.perf_counter()
        r = client.get("/api/chatbot/tts", params={"lang": lang, "text": txt})
        dt = time.perf_counter() - t0
        assert r.status_code in (200, 503), f"Unexpected status for {lang}: {r.status_code}"
        if r.status_code == 200:
            assert r.headers["content-type"].startswith("audio/mpeg")
            assert len(r.content) > 500
            # Verify cached second call is fast
            t1 = time.perf_counter()
            r2 = client.get("/api/chatbot/tts", params={"lang": lang, "text": txt})
            dt2 = time.perf_counter() - t1
            assert r2.status_code == 200 and len(r2.content) == len(r.content)
            assert dt2 <= dt + 0.05


def test_indic_standalone_facility_queries_all_languages(client):
    cases = [
        ("hi", "पार्किंग कहाँ है?", "PARKING_ZONES"),
        ("ml", "ഫുഡ് പോയിന്റ് എവിടെയാണ്?", "FOOD_POINTS"),
        ("kn", "ಪಾರ್ಕಿಂಗ್ ಎಲ್ಲಿದೆ?", "PARKING_ZONES"),
        ("kn", "ಫುಡ್ ಪಾಯಿಂಟ್ ಎಲ್ಲಿ ಇದೆ?", "FOOD_POINTS"),
        ("ta", "பார்க்கிங் எங்கே?", "PARKING_ZONES"),
        ("te", "పార్కింగ్ ఎక్కడ ఉంది?", "PARKING_ZONES"),
        ("te", "ఫుడ్ పాయింట్ ఎక్కడ ఉంది?", "FOOD_POINTS"),
    ]
    for lang, q, exp_kb in cases:
        r = client.post("/api/chatbot/ask", json={"query": q, "language": lang, "current_source": "L"})
        assert r.status_code == 200
        d = r.json()
        assert d["was_answered"] is True, f"Query failed to answer: {lang} / {q}"
        assert exp_kb in d["kb_sources"], f"Expected {exp_kb} in {d['kb_sources']} for {lang} / {q}"
        assert d["translation_validation"]["valid"] is True
        _assert_no_cross_script(d["reply"], lang)
        _assert_no_cross_script(d["speech_text"], lang)
