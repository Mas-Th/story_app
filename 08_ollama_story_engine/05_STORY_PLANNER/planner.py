from world import Record, World, Field
from cast import Person


class Plan(Record):
    world: World
    characters: list[Person] = Field(min_length=1, max_length=4)
    opening: str = Field(max_length=220)
    turning_point: str = Field(max_length=240)
    ending: str = Field(max_length=260)
