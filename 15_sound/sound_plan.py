from typing import Literal
from pydantic import Field
from contracts_v1 import Strict


class Sound(Strict):
    bed: Literal["inherit", "rain", "silk", "off"] = "inherit"
    voice_gain: float = Field(default=1, ge=0, le=1)

    def soundtrack(self, source):
        return source.soundtrack if self.bed == "inherit" else (None if self.bed == "off" else self.bed)
