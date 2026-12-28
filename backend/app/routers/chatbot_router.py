import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..auth import get_current_user_optional
from ..database import get_db
from ..models import KnowledgeEntry, User
from ..schemas import ChatbotAskRequest
from ..services.campus_vocabulary import get_database_vocabulary_snapshot
from ..services.chatbot_service import ask_campus_assistant
from ..services.multilingual_service import SUPPORTED_LANGUAGES
from ..services.speech_service import synthesize_speech_mp3

router = APIRouter(prefix="/api/chatbot", tags=["Chatbot & Voice Assistant"])


@router.get("/languages")
def get_languages():
    return {
        "languages": [
            {
                "code": code,
                **meta,
                "sample_prompt": {
                    "en": "Take me to D Block.",
                    "kn": "ನನ್ನನ್ನು ಡಿ ಬ್ಲಾಕ್‌ಗೆ ಕರೆದುಕೊಂಡು ಹೋಗಿ.",
                    "hi": "मुझे डी ब्लॉक तक ले चलिए।",
                    "ta": "என்னை D பிளாக்கிற்கு அழைத்துச் செல்லுங்கள்.",
                    "te": "నన్ను D బ్లాక్‌కు తీసుకెళ్లండి.",
                    "ml": "എന്നെ D ബ്ലോക്കിലേക്ക് കൊണ്ടുപോകൂ.",
                }[code],
            }
            for code, meta in SUPPORTED_LANGUAGES.items()
        ]
    }


@router.post("/ask")
def ask_chatbot(
    payload: ChatbotAskRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    effective_lang = "en" if (user and user.role in ("student", "faculty")) else payload.language
    default_source = "F" if (user and user.role != "visitor") else "MG"
    effective_source = payload.current_source or default_source
    return ask_campus_assistant(
        db=db,
        query=payload.query,
        language=effective_lang,
        current_source=effective_source,
        algo=payload.algo,
        weight_mode=payload.weight_mode,
        congestion=payload.congestion,
        weather=payload.weather,
        time_slot=payload.time_slot,
        user_id=user.id if user else None,
        role=user.role if user else "visitor",
    )


@router.get("/tts")
def text_to_speech(
    text: str = Query(..., min_length=1, max_length=900),
    lang: str = Query(default="en", pattern="^(en|kn|hi|ta|te|ml)$"),
    slow: bool = Query(default=False),
):
    audio_bytes, msg, _ = synthesize_speech_mp3(text=text, lang=lang, slow=slow)
    if not audio_bytes:
        raise HTTPException(
            status_code=503,
            detail=f"Server TTS synthesis unavailable ({msg}). Browser fallback or visual captions active.",
        )
    return Response(content=audio_bytes, media_type="audio/mpeg")


@router.get("/vocabulary")
def get_campus_vocabulary(db: Session = Depends(get_db)):
    return get_database_vocabulary_snapshot(db)


@router.get("/knowledge")
def get_public_knowledge(
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(KnowledgeEntry)
    if category and category != "all":
        q = q.filter(KnowledgeEntry.category == category)
    rows = q.order_by(KnowledgeEntry.id.asc()).all()
    return {
        "entries": [
            {
                "id": e.id,
                "topic_key": e.topic_key,
                "node_id": e.node_id,
                "category": e.category,
                "title": e.title,
                "content_en": e.content_en,
                "translations": json.loads(e.translations_json or "{}"),
                "keywords": e.keywords,
            }
            for e in rows
        ]
    }
