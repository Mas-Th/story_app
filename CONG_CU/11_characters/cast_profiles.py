from pydantic import Field
from contracts_v1 import Plane, Strict


class Character(Strict):
    appearance: str = Field(min_length=1, max_length=200)
    plane: Plane | None = None


def cast(ids, profiles):
    if len(ids) != len(set(ids)):
        raise ValueError("Nhân vật bị lặp trong cùng cảnh")
    missing = set(ids) - profiles.keys()
    if missing:
        raise ValueError(f"Thiếu hồ sơ nhân vật {sorted(missing)}")
    return [profiles[key] for key in ids]
