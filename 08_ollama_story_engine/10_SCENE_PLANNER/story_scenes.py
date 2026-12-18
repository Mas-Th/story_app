from contracts_v1 import Scene
import textwrap


def scenes(chapter, voices=None, number=None):
    if voices:
        return voiced(chapter, voices, number)
    result = []
    for part in chapter.scenes:
        for line in textwrap.wrap(
            part.text, width=480, break_long_words=False, break_on_hyphens=False
        ):
            result.append(
                Scene(
                    id=f"{len(result) + 1:03}",
                    title=chapter.title,
                    text=line,
                    brief=part.visual,
                    motion="push",
                )
            )
    return result


def voiced(chapter, voices, number):
    result = []
    speakers = iter(voices["dialogue"].get(str(number), []))
    for part in chapter.scenes:
        for line in part.text.splitlines():
            line = line.strip()
            if not line:
                continue
            role = next(speakers, None) if line.startswith("—") else "kể"
            if role not in voices["cast"]:
                raise ValueError(f"Kiểm tra vai trong voices.json chương {number}: {line[:48]}")
            preset = voices["cast"][role]
            for text in textwrap.wrap(line.removeprefix("—").strip(), width=480,
                                      break_long_words=False, break_on_hyphens=False):
                result.append(Scene(id=f"{len(result)+1:03}", title=chapter.title,
                                    text=text, brief=part.visual, voice_id=preset["voice_id"],
                                    speed=preset["speed"]))
    if list(speakers):
        raise ValueError(f"Thừa vai trong voices.json chương {number}")
    return result
