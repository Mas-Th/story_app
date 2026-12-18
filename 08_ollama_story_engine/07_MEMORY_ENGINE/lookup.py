"""Read a past boundary without exposing later facts or future plot beats."""

import json
from prompts import compact
from memory import sha
from writer import Chapter


def lookup(m, until=None, query=None):
    states, threads, events = {}, {}, []
    parent = "root"
    count = 0
    for n, prev, ticket, digest, data in m.db.execute(
        "SELECT n,parent,request,hash,data FROM ledger WHERE n<=? ORDER BY n",
        (until or 9999,),
    ):
        count += 1
        if count != n or parent != prev or sha(compact([prev, ticket, data])) != digest:
            raise ValueError(f"Chuỗi sai ở chương {n}")
        item = json.loads(data)
        c = m.read(f"{n:04}-final", digest, Chapter)
        if not c or sha(c.model_dump_json()) != item["text_sha"]:
            raise ValueError("Sai nội dung")
        parent = digest
        states.update(item["changes"])
        threads.update(item["opened"])
        for k in item["closed"]:
            threads.pop(k)
        events.append(item | dict(hash=digest, parent=prev))
    if until and count < until:
        raise ValueError("Chưa chốt đến chương yêu cầu")
    result = dict(head=parent, states=states, threads=threads, events=events)
    if query:
        needle = '"' + query.replace('"', '""') + '"'
        rows = m.db.execute(
            "SELECT rowid,snippet(passages,0,'[',']','…',24) FROM passages WHERE passages MATCH ? AND rowid<=? ORDER BY rowid DESC LIMIT 20",
            (needle, count),
        )
        result["matches"] = [dict(chapter=n, excerpt=line) for n, line in rows]
        result.pop("events")
    return result
