"""
Preset voice options for podcast generation.
"""

from pydantic import BaseModel


class VoiceOption(BaseModel):
    voice_id: str
    name: str
    description: str


PRESET_VOICES: list[VoiceOption] = [
    VoiceOption(
        voice_id="JBFqnCBsd6RMkjVDRZzb",
        name="George",
        description="Warm, narrative — good general default",
    ),
    VoiceOption(
        voice_id="21m00Tcm4TlvDq8ikWAM",
        name="Rachel",
        description="Calm, clear, conversational",
    ),
    VoiceOption(
        voice_id="pNInz6obpgDQGcFmaJgB",
        name="Adam",
        description="Deep, confident, documentary-style",
    ),
]

DEFAULT_VOICE_ID = PRESET_VOICES[0].voice_id

_VALID_VOICE_IDS = {v.voice_id for v in PRESET_VOICES}


def is_valid_voice_id(voice_id: str) -> bool:
    return voice_id in _VALID_VOICE_IDS