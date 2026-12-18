from contracts_v1 import Scene
import textwrap


def scenes(chapter):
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
