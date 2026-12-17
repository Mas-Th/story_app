from pydantic import BaseModel, Field, field_validator


class TTSGenerateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)
    voice_id: str | None = Field(default=None, min_length=1, max_length=100)

    @field_validator("text")
    @classmethod
    def reject_blank(cls, text: str) -> str:
        if not text.strip():
            raise ValueError("Text cannot be blank")
        return text


class Voice(BaseModel):
    voice_id: str
    label: str


class VoiceListResponse(BaseModel):
    engine: str
    voices: list[Voice]
