from typing import Literal
from contracts_v1 import Id, Strict
from pydantic import Field


class Camera(Strict):
    motion: Id | None = None
    travel: float | None = Field(default=None, ge=-6, le=6)
    grade: Literal["neutral", "warm", "cool"] = "neutral"
    titles: Literal["classic", "subtitle", "clean"] = "subtitle"


def framing(camera, index, original):
    settings = camera.model_dump(exclude={"motion"})
    if camera.travel is None:
        settings["travel"] = 4 if index % 2 == 0 else -4
    return camera.motion or original, settings
