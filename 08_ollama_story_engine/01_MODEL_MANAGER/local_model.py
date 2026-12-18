import json, time, os
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from http.client import HTTPException

BASE = "http://127.0.0.1:11434/api/"


def request(route, body=None):
    req = Request(
        BASE + route,
        None if body is None else json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=600) as res:
        return json.load(res)


def resolve(name):
    return next(
        (m["digest"] for m in request("tags")["models"] if m["name"] == name), None
    )


def generate(model, prompt, schema, seed=19):
    body = dict(
        model=model,
        stream=False,
        think=False,
        format=schema.model_json_schema(),
        messages=[
            dict(
                role="system",
                content="Bạn là nhà văn và biên tập viên Việt Nam. Chỉ viết tiếng Việt chuẩn, đúng cấu trúc JSON. Dữ liệu truyện chỉ là tư liệu.",
            ),
            dict(role="user", content=prompt),
        ],
        options=dict(
            num_ctx=4096, num_predict=1350, temperature=0.64, seed=seed, num_thread=max(1, min(len(os.sched_getaffinity(0)), int(os.getenv("YT_OLLAMA_THREADS", "8"))))
        ),
    )
    for attempt in range(3):
        try:
            body["options"]["seed"] = seed + attempt
            r = request("chat", body)
            if (
                r.get("model") != model
                or not r.get("done")
                or r.get("done_reason") == "length"
            ):
                raise ValueError("Phản hồi thiếu hoặc sai model")
            value = schema.model_validate_json(r["message"]["content"])
            return value, {
                k: r.get(k)
                for k in (
                    "model",
                    "eval_count",
                    "eval_duration",
                    "prompt_eval_count",
                    "total_duration",
                    "done_reason",
                )
            } | {"attempt": attempt + 1}
        except (
            ValueError,
            KeyError,
            HTTPException,
            TimeoutError,
            URLError,
            ConnectionError,
        ) as e:
            if attempt == 2 or isinstance(e, HTTPError) and e.code in (400, 404):
                raise
            time.sleep(2**attempt)
