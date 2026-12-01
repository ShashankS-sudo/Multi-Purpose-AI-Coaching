"""Pydantic schema contract for backend/config.yaml."""
from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


class _StrictBase(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())


class SandboxSettings(_StrictBase):
    provider: Literal["onlinecompiler_io", "judge0"] = "onlinecompiler_io"
    base_url: str
    sync_endpoint: str = "/api/run-code-sync/"
    api_key_env: str = "ONLINECOMPILER_API_KEY"
    default_time_limit_s: int = Field(5, ge=1, le=30)
    default_memory_limit_mb: int = Field(512, ge=64, le=2048)
    request_timeout_s: int = Field(25, ge=5, le=60)
    compilers: dict[str, str]


class LLMPreset(_StrictBase):
    provider: Literal["openai_compatible", "ollama"] = "openai_compatible"
    base_url: str
    api_key_env: Optional[str] = None
    model_name: str
    temperature: float = Field(0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(1024, ge=64, le=8192)
    context_window: int = Field(8192, ge=1024)
    timeout_s: int = Field(60, ge=5, le=300)


class SpeechSettings(_StrictBase):
    tts_provider: Literal["edge_tts", "sarvam", "auto"] = "auto"
    default_voice: str = "indian_female"
    default_rate: str = "-10%"
    voices: dict[str, str]
    stt_default_language: str = "en-IN"


class SarvamSettings(_StrictBase):
    base_url: str = "https://api.sarvam.ai"
    api_key_env: str = "SARVAM_API_KEY"
    tts_model: str = "bulbul:v2"
    stt_model: str = "saaras:v2.5"
    translate_model: str = "mayura:v1"
    chat_model: str = "sarvam-m"
    default_speaker: str = "anushka"
    timeout_s: int = Field(30, ge=5, le=120)


class TutorEngineSettings(_StrictBase):
    enabled: bool = True
    base_url: str = "http://127.0.0.1:8001"
    api_key_env: str = "TUTOR_ENGINE_API_KEY"
    ai_provider: Literal["auto", "ollama", "gemini"] = "auto"
    timeout_s: int = Field(180, ge=5, le=600)


class ProfileSettings(_StrictBase):
    llm: str


class EngineSettings(_StrictBase):
    active_profile: str = "dev_local"
    sandbox: SandboxSettings
    llms: dict[str, LLMPreset]
    speech: SpeechSettings
    sarvam: SarvamSettings = Field(default_factory=SarvamSettings)
    tutor_engine: TutorEngineSettings = Field(default_factory=TutorEngineSettings)
    profiles: dict[str, ProfileSettings]

    @model_validator(mode="after")
    def _validate_references(self) -> "EngineSettings":
        if self.active_profile not in self.profiles:
            raise ValueError(f"active_profile '{self.active_profile}' not found in profiles")
        for prof_name, prof in self.profiles.items():
            if prof.llm not in self.llms:
                raise ValueError(f"Profile '{prof_name}' references missing LLM '{prof.llm}'")
        for lang in ("python", "java", "cpp", "c"):
            if lang not in self.sandbox.compilers:
                raise ValueError(f"sandbox.compilers must define '{lang}'")
        if self.speech.default_voice not in self.speech.voices:
            raise ValueError(f"speech.default_voice '{self.speech.default_voice}' not in voices")
        return self

    @property
    def active_llm(self) -> LLMPreset:
        return self.llms[self.profiles[self.active_profile].llm]
