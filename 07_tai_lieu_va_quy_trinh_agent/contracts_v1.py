from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Id = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,48}$")]


class Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, allow_inf_nan=False
    )


class Plane(Strict):
    image: str = Field(pattern=r"^[A-Za-z0-9_-]+\.png$")
    depth: float = Field(gt=0, le=1)


class Focus(Strict):
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)
    start: float = Field(ge=1, le=2)
    end: float = Field(ge=1, le=2)


class Direction(Strict):
    focus: Focus | None = None
    embers: bool = False
    cue: Literal["bell", "arrow", "drum", "silence"] | None = None
    heading: str | None = Field(default=None, min_length=1, max_length=42)
    mode: Literal["2d", "2.5d"]
    art: Literal["landscape", "coast"] = "landscape"
    layers: list[Plane] = Field(default_factory=list, max_length=6)
    travel: float = Field(default=3, ge=-6, le=6)
    grade: Literal["neutral", "warm", "cool"] = "neutral"
    titles: Literal["classic", "subtitle", "clean"] = "subtitle"
    voice_gain: float = Field(default=1, ge=0, le=1)

    @model_validator(mode="after")
    def ordered(self):
        depths = [x.depth for x in self.layers]
        if depths != sorted(set(depths)):
            raise ValueError("Xếp lớp từ xa tới gần, không trùng độ sâu")
        return self


class Scene(Strict):
    voice_id: str | None = Field(default=None, min_length=1, max_length=100, exclude_if=lambda v: v is None)
    speed: float = Field(default=1, ge=0.6, le=2, exclude_if=lambda v: v == 1)
    direction: Direction | None = Field(default=None, exclude_if=lambda v: v is None)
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
        if self.direction:
            if self.three:
                raise ValueError("Không kết hợp direction với three")
            if self.image and self.direction.mode == "2.5d" and not (self.direction.layers or self.direction.embers):
                raise ValueError("Ảnh 2.5D cần ít nhất một lớp PNG trong suốt")
        if self.image and self.three:
            raise ValueError("Choose image or three, not both")
        return self


class Job(Strict):
    target_seconds: int | None = Field(default=None, ge=1, le=3600)
    soundtrack: Literal["rain", "silk"] | None = None
    version: Literal[1]
    id: Id
    voice_id: str | None = Field(default=None, min_length=1, max_length=100)
    scenes: list[Scene] = Field(min_length=1, max_length=300)

    @model_validator(mode="after")
    def unique_ids(self):
        if self.soundtrack == "silk" and (self.id == "nguyet-lau" or not self.target_seconds or not 15 <= self.target_seconds <= 300):
            raise ValueError("Nhạc silk cần phim thường dài 15–300 giây")
        if self.id == "nguyet-lau" and any(s.direction for s in self.scenes):
            raise ValueError("Phim có lịch dựng riêng, hãy dùng id mới")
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


class RenderPlane(Plane):
    image: str = Field(pattern=r"^asset/[A-Za-z0-9_-]+/[A-Za-z0-9_-]+\.png$")


class RenderDirection(Direction):
    layers: list[RenderPlane] = Field(default_factory=list, max_length=6)


class Shot(Strict):
    speech_frames: int | None = Field(default=None, ge=1, exclude_if=lambda v: v is None)
    direction: RenderDirection | None = Field(default=None, exclude_if=lambda v: v is None)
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
