from prompts import compact


def editing(context, chapter, issues):
    return (
        context
        + "\nBiên tập lại bản thảo này, giữ tình tiết đúng và sửa các lỗi sau: "
        + compact(issues)
        + "\n"
        + chapter.prose
    )
