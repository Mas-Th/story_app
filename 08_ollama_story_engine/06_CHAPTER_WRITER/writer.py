from world import Record, Field


class Passage(Record):
    text: str = Field(max_length=1400)
    visual: str = Field(max_length=260)


class Chapter(Record):
    title: str = Field(max_length=42)
    scenes: list[Passage] = Field(min_length=2, max_length=6)
    summary: str = Field(max_length=300)
    unresolved: str = Field(max_length=160)

    @property
    def prose(self):
        return "\n\n".join(x.text for x in self.scenes)
