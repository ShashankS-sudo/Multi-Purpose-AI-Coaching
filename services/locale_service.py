"""Indian States/UTs to Regional Language Mapping and Sarvam AI Language Metadata."""
from __future__ import annotations

from typing import Any

SUPPORTED_LANGUAGES: dict[str, dict[str, str]] = {
    "en-IN": {
        "code": "en-IN",
        "short": "en",
        "name": "English",
        "native_name": "English",
        "sarvam_speaker": "anushka",
        "edge_tts_voice": "en-IN-NeerjaNeural",
        "script": "Latin",
    },
    "hi-IN": {
        "code": "hi-IN",
        "short": "hi",
        "name": "Hindi",
        "native_name": "हिन्दी",
        "sarvam_speaker": "anushka",
        "edge_tts_voice": "hi-IN-SwaraNeural",
        "script": "Devanagari",
    },
    "kn-IN": {
        "code": "kn-IN",
        "short": "kn",
        "name": "Kannada",
        "native_name": "ಕನ್ನಡ",
        "sarvam_speaker": "anushka",
        "edge_tts_voice": "kn-IN-SapnaNeural",
        "script": "Kannada",
    },
    "ta-IN": {
        "code": "ta-IN",
        "short": "ta",
        "name": "Tamil",
        "native_name": "தமிழ்",
        "sarvam_speaker": "anushka",
        "edge_tts_voice": "ta-IN-PallaviNeural",
        "script": "Tamil",
    },
    "te-IN": {
        "code": "te-IN",
        "short": "te",
        "name": "Telugu",
        "native_name": "తెలుగు",
        "sarvam_speaker": "anushka",
        "edge_tts_voice": "te-IN-ShrutiNeural",
        "script": "Telugu",
    },
    "ml-IN": {
        "code": "ml-IN",
        "short": "ml",
        "name": "Malayalam",
        "native_name": "മലയാളം",
        "sarvam_speaker": "anushka",
        "edge_tts_voice": "ml-IN-SobhanaNeural",
        "script": "Malayalam",
    },
    "mr-IN": {
        "code": "mr-IN",
        "short": "mr",
        "name": "Marathi",
        "native_name": "मराठी",
        "sarvam_speaker": "anushka",
        "edge_tts_voice": "mr-IN-AarohiNeural",
        "script": "Devanagari",
    },
    "bn-IN": {
        "code": "bn-IN",
        "short": "bn",
        "name": "Bengali",
        "native_name": "বাংলা",
        "sarvam_speaker": "anushka",
        "edge_tts_voice": "bn-IN-TanishaaNeural",
        "script": "Bengali",
    },
    "gu-IN": {
        "code": "gu-IN",
        "short": "gu",
        "name": "Gujarati",
        "native_name": "ગુજરાતી",
        "sarvam_speaker": "anushka",
        "edge_tts_voice": "gu-IN-DhwaniNeural",
        "script": "Gujarati",
    },
    "pa-IN": {
        "code": "pa-IN",
        "short": "pa",
        "name": "Punjabi",
        "native_name": "ਪੰਜਾਬੀ",
        "sarvam_speaker": "anushka",
        "edge_tts_voice": "pa-IN-OjasNeural",
        "script": "Gurmukhi",
    },
    "od-IN": {
        "code": "od-IN",
        "short": "od",
        "name": "Odia",
        "native_name": "ଓଡ଼ିଆ",
        "sarvam_speaker": "anushka",
        "edge_tts_voice": "en-IN-NeerjaNeural",
        "script": "Odia",
    },
}

_SHORT_TO_BCP47 = {info["short"]: code for code, info in SUPPORTED_LANGUAGES.items()}
_SHORT_TO_BCP47.update({"or": "od-IN", "or-IN": "od-IN", "en": "en-IN", "en-US": "en-IN", "en-GB": "en-IN"})

INDIA_STATES_AND_UTS: dict[str, dict[str, Any]] = {
    "Andhra Pradesh": {"default_language": "te-IN", "languages": ["te-IN", "hi-IN", "en-IN"]},
    "Arunachal Pradesh": {"default_language": "hi-IN", "languages": ["hi-IN", "en-IN"]},
    "Assam": {"default_language": "bn-IN", "languages": ["bn-IN", "hi-IN", "en-IN"]},
    "Bihar": {"default_language": "hi-IN", "languages": ["hi-IN", "en-IN"]},
    "Chhattisgarh": {"default_language": "hi-IN", "languages": ["hi-IN", "en-IN"]},
    "Goa": {"default_language": "mr-IN", "languages": ["mr-IN", "kn-IN", "hi-IN", "en-IN"]},
    "Gujarat": {"default_language": "gu-IN", "languages": ["gu-IN", "hi-IN", "en-IN"]},
    "Haryana": {"default_language": "hi-IN", "languages": ["hi-IN", "pa-IN", "en-IN"]},
    "Himachal Pradesh": {"default_language": "hi-IN", "languages": ["hi-IN", "pa-IN", "en-IN"]},
    "Jharkhand": {"default_language": "hi-IN", "languages": ["hi-IN", "bn-IN", "en-IN"]},
    "Karnataka": {"default_language": "kn-IN", "languages": ["kn-IN", "hi-IN", "ta-IN", "te-IN", "en-IN"]},
    "Kerala": {"default_language": "ml-IN", "languages": ["ml-IN", "ta-IN", "hi-IN", "en-IN"]},
    "Madhya Pradesh": {"default_language": "hi-IN", "languages": ["hi-IN", "mr-IN", "en-IN"]},
    "Maharashtra": {"default_language": "mr-IN", "languages": ["mr-IN", "hi-IN", "gu-IN", "en-IN"]},
    "Manipur": {"default_language": "hi-IN", "languages": ["hi-IN", "bn-IN", "en-IN"]},
    "Meghalaya": {"default_language": "en-IN", "languages": ["en-IN", "hi-IN", "bn-IN"]},
    "Mizoram": {"default_language": "en-IN", "languages": ["en-IN", "hi-IN"]},
    "Nagaland": {"default_language": "en-IN", "languages": ["en-IN", "hi-IN"]},
    "Odisha": {"default_language": "od-IN", "languages": ["od-IN", "hi-IN", "bn-IN", "en-IN"]},
    "Punjab": {"default_language": "pa-IN", "languages": ["pa-IN", "hi-IN", "en-IN"]},
    "Rajasthan": {"default_language": "hi-IN", "languages": ["hi-IN", "gu-IN", "en-IN"]},
    "Sikkim": {"default_language": "hi-IN", "languages": ["hi-IN", "bn-IN", "en-IN"]},
    "Tamil Nadu": {"default_language": "ta-IN", "languages": ["ta-IN", "te-IN", "kn-IN", "en-IN"]},
    "Telangana": {"default_language": "te-IN", "languages": ["te-IN", "hi-IN", "kn-IN", "en-IN"]},
    "Tripura": {"default_language": "bn-IN", "languages": ["bn-IN", "hi-IN", "en-IN"]},
    "Uttar Pradesh": {"default_language": "hi-IN", "languages": ["hi-IN", "en-IN"]},
    "Uttarakhand": {"default_language": "hi-IN", "languages": ["hi-IN", "en-IN"]},
    "West Bengal": {"default_language": "bn-IN", "languages": ["bn-IN", "hi-IN", "en-IN"]},
    "Andaman and Nicobar Islands": {"default_language": "hi-IN", "languages": ["hi-IN", "bn-IN", "ta-IN", "en-IN"]},
    "Chandigarh": {"default_language": "pa-IN", "languages": ["pa-IN", "hi-IN", "en-IN"]},
    "Dadra and Nagar Haveli and Daman and Diu": {"default_language": "gu-IN", "languages": ["gu-IN", "mr-IN", "hi-IN", "en-IN"]},
    "Delhi (NCT)": {"default_language": "hi-IN", "languages": ["hi-IN", "pa-IN", "en-IN"]},
    "Jammu and Kashmir": {"default_language": "hi-IN", "languages": ["hi-IN", "pa-IN", "en-IN"]},
    "Ladakh": {"default_language": "hi-IN", "languages": ["hi-IN", "en-IN"]},
    "Lakshadweep": {"default_language": "ml-IN", "languages": ["ml-IN", "en-IN"]},
    "Puducherry": {"default_language": "ta-IN", "languages": ["ta-IN", "ml-IN", "te-IN", "en-IN"]},
}

LEARNING_MODES = ("direct_english", "regional_bridge")


def normalize_language_code(lang: str | None) -> tuple[str, str]:
    """Return `(short_code, bcp47_code)` for any supported language input."""
    raw = (lang or "en-IN").strip()
    if raw in SUPPORTED_LANGUAGES:
        return SUPPORTED_LANGUAGES[raw]["short"], raw
    low = raw.lower()
    for code, info in SUPPORTED_LANGUAGES.items():
        if low == code.lower() or low == info["short"].lower() or low == info["name"].lower():
            return info["short"], code
    if raw in _SHORT_TO_BCP47:
        bcp = _SHORT_TO_BCP47[raw]
        return SUPPORTED_LANGUAGES[bcp]["short"], bcp
    if low in _SHORT_TO_BCP47:
        bcp = _SHORT_TO_BCP47[low]
        return SUPPORTED_LANGUAGES[bcp]["short"], bcp
    return "en", "en-IN"


def get_language_info(lang: str | None) -> dict[str, str]:
    _, bcp = normalize_language_code(lang)
    return SUPPORTED_LANGUAGES[bcp]


def get_state_language_recommendation(state: str | None) -> dict[str, Any]:
    if not state:
        return {
            "state": None,
            "default_language": "hi-IN",
            "default_language_info": SUPPORTED_LANGUAGES["hi-IN"],
            "suggested_languages": [SUPPORTED_LANGUAGES["hi-IN"], SUPPORTED_LANGUAGES["kn-IN"], SUPPORTED_LANGUAGES["en-IN"]],
        }
    clean = state.strip()
    matched_key = next((k for k in INDIA_STATES_AND_UTS if k.lower() == clean.lower()), None)
    if not matched_key:
        return {
            "state": clean,
            "default_language": "hi-IN",
            "default_language_info": SUPPORTED_LANGUAGES["hi-IN"],
            "suggested_languages": [SUPPORTED_LANGUAGES["hi-IN"], SUPPORTED_LANGUAGES["en-IN"]],
        }
    entry = INDIA_STATES_AND_UTS[matched_key]
    def_code = entry["default_language"]
    return {
        "state": matched_key,
        "default_language": def_code,
        "default_language_info": SUPPORTED_LANGUAGES[def_code],
        "suggested_languages": [SUPPORTED_LANGUAGES[c] for c in entry["languages"] if c in SUPPORTED_LANGUAGES],
    }


def list_states_and_languages() -> dict[str, Any]:
    return {
        "states": [
            {
                "name": name,
                "default_language": meta["default_language"],
                "languages": meta["languages"],
            }
            for name, meta in INDIA_STATES_AND_UTS.items()
        ],
        "languages": list(SUPPORTED_LANGUAGES.values()),
        "learning_modes": [
            {
                "id": "direct_english",
                "title": "Learn English Directly",
                "description": "Practice English directly with Indian-accented voice, simple A1-B1 tips, and English feedback.",
            },
            {
                "id": "regional_bridge",
                "title": "Learn English Using My Regional Language",
                "description": "Understand meanings, instructions, speaking tips, and role-play help in your chosen Indian language via Sarvam AI.",
            },
        ],
    }
