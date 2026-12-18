from world import Record, Field


class Person(Record):
    name: str = Field(max_length=45)
    role_and_goal: str = Field(max_length=200)
    relationship: str = Field(max_length=120)
