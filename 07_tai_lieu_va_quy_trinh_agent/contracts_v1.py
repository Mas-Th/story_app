from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Id = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,48}$")]


class Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, allow_inf_nan=False
    )


class Scene(Strict):
    id: Id
    title: str = Field(min_length=1, max_length=42)
    text: str = Field(min_length=1, max_length=500)
    image: str | None = Field(
        default=None, pattern=r"^[A-Za-z0-9_-]+\.(png|jpg|jpeg|webp)$"
    )
    brief: str = Field(default="", max_length=600)
    three: bool = False
    motion: Id = "push"
    pause_ms: int = Field(default=300, ge=0, le=5000)

    @model_validator(mode="after")
    def check_visual(self):
        if self.image and self.three:
            raise ValueError("Choose image or three, not both")
        return self


class Job(Strict):
    target_seconds: int | None = Field(default=None, ge=1, le=3600)
    soundtrack: Literal["rain"] | None = None
    version: Literal[1]
    id: Id
    voice_id: str | None = Field(default=None, min_length=1, max_length=100)
    scenes: list[Scene] = Field(min_length=1, max_length=300)

    @model_validator(mode="after")
    def unique_ids(self):
        if len({s.id for s in self.scenes}) != len(self.scenes):
            raise ValueError("Duplicate scene ID")
        return self


class Motion(Strict):
    start: float = Field(alias="from", ge=1, le=2)
    to: float = Field(ge=1, le=2)
    pan: float = Field(ge=-25, le=25)

    @model_validator(mode="after")
    def inside_frame(self):
        if 2 * abs(self.pan) > (min(self.start, self.to) - 1) * 100 + 1e-6:
            raise ValueError("Pan exposes an edge")
        return self


class Shot(Strict):
    id: Id
    title: str
    caption: str
    frames: int = Field(gt=0)
    motion: Motion
    image: str | None = Field(pattern=r"^asset/[A-Za-z0-9_-]+/[A-Za-z0-9_-]+\.jpg$")
    audio: str = Field(pattern=r"^asset/[A-Za-z0-9_-]+/[A-Za-z0-9_-]+\.wav$")
    three: bool


class Timeline(Strict):
    version: Literal[1]
    scenes: list[Shot] = Field(min_length=1)


if __name__ == "__main__":
    import json
    from pathlib import Path

    for model in (Job, Timeline):
        path = (
            Path(__file__).parent / "contracts" / (model.__name__.lower() + ".v1.json")
        )
        path.write_text(json.dumps(model.model_json_schema(), indent=2) + "\n")
