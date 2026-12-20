"""Backend Text-to-Speech Service with Speech Normalization & In-Memory Audio Caching."""

import io
import re
from collections import OrderedDict
from threading import Lock
from typing import Dict, Optional, Tuple

from .translation_service import prepare_speech_text

SUPPORTED_TTS_LANGS: Dict[str, str] = {
    "en": "en",
    "kn": "kn",
    "hi": "hi",
    "ta": "ta",
    "te": "te",
    "ml": "ml",
}

_TTS_CACHE_MAX = 128
_tts_cache: "OrderedDict[Tuple[str, str, bool], bytes]" = OrderedDict()
_cache_lock = Lock()


def synthesize_speech_mp3(
    text: str,
    lang: str = "en",
    slow: bool = False,
) -> Tuple[Optional[bytes], str, str]:
    """
    Normalize `text` for natural pronunciation in `lang`, check the bounded cache,
    and synthesize MP3 audio via gTTS when online.
    Returns (audio_bytes | None, status_message, normalized_speech_text).
    """
    raw = re.sub(r"<[^>]+>", " ", (text or ""))
    normalized = prepare_speech_text(raw, lang)[:900].strip()
    if not normalized:
        return None, "empty text", ""

    gtts_lang = SUPPORTED_TTS_LANGS.get(lang, "en")
    cache_key = (gtts_lang, normalized, bool(slow))

    with _cache_lock:
        cached = _tts_cache.get(cache_key)
        if cached is not None:
            _tts_cache.move_to_end(cache_key)
            return cached, "cached", normalized

    try:
        from gtts import gTTS

        buf = io.BytesIO()
        tts = gTTS(text=normalized, lang=gtts_lang, slow=slow)
        tts.write_to_fp(buf)
        buf.seek(0)
        audio = buf.read()

        with _cache_lock:
            _tts_cache[cache_key] = audio
            if len(_tts_cache) > _TTS_CACHE_MAX:
                _tts_cache.popitem(last=False)
        return audio, "ok", normalized
    except Exception as exc:
        return None, str(exc), normalized
