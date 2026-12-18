from typing import Literal
from pydantic import Field
from contracts_v1 import Plane, Scene, Strict


class Location(Strict):
    description: str = Field(default="", max_length=200)
    art: Literal["coast", "landscape"] = "landscape"
    image: str | None = Field(default=None, pattern=Scene.model_fields["image"].metadata[0].pattern)
    layers: list[Plane] = Field(default_factory=list, max_length=6)


def locate(key, locations):
    if key is None:
        return Location()
    if key not in locations:
        raise ValueError("Thiếu bối cảnh " + key)
    return locations[key]
