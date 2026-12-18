from pydantic import BaseModel, ConfigDict, Field


class Record(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, str_min_length=1
    )


class Series(Record):
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{0,31}$")
    title: str = Field(max_length=80)
    idea: str = Field(max_length=1200)
    style: str = Field(max_length=400)
    chapters: int = Field(ge=1, le=9999)
    words: int = Field(default=180, ge=80, le=400)
    model: str = Field(default="qwen3:8b", pattern=r"^[a-zA-Z0-9_.:-]+$")


class World(Record):
    place_time: str = Field(max_length=220)
    constraints: str = Field(max_length=280)
