"""Long-term, per-series ledger. A chapter is visible only after editorial sign-off."""

import re, unicodedata
from pydantic import Field, TypeAdapter
from world import Record
from writer import Chapter
from prompts import compact
from memory import sha


class Beat(Record):
    beat: str = Field(max_length=800)
    need: list[str] = []
    avoid: list[str] = []
    requires: dict[str, str] = {}
    set: dict[str, str] = {}
    open: dict[str, str] = {}
    close: list[str] = []
    recall: list[str] = []


class Decision(Record):
    request: str = Field(pattern="^[a-f0-9]{64}$")
    notes: str
    chapter: Chapter


def norm(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def audit(c, b):
    text = norm(c.prose)
    return dict(
        words=len(text.split()),
        missing=[x for x in b.need if norm(x) not in text],
        forbidden=[x for x in b.avoid if norm(x) in text],
        repeated=len(c.scenes) - len({norm(x.text) for x in c.scenes}),
    )


def transition(facts, threads, b, number, last):
    for key, v in b.requires.items():
        if facts.get(key) != v:
            raise ValueError(
                f"Chương {number}: {key} cần {v}, hiện là {facts.get(key)}"
            )
    state = facts | b.set
    pending = threads.copy()
    for k, v in b.open.items():
        if k in pending:
            raise ValueError("Mở trùng nút truyện " + k)
        pending[k] = v
    for k in b.close:
        if k not in pending:
            raise ValueError("Đóng nút không tồn tại " + k)
        del pending[k]
    if last and pending:
        raise ValueError("Còn nút chưa khép: " + ", ".join(pending))
    return state, pending


def load_arc(folder, s):
    arc = TypeAdapter(list[Beat]).validate_json((folder / "arc.json").read_bytes())
    if not arc or len(arc) > s.chapters:
        raise ValueError("Số nhịp không phù hợp")
    facts, threads = {}, {}
    for i, b in enumerate(arc, 1):
        facts, threads = transition(facts, threads, b, i, i == s.chapters)
    return arc


class Ledger:
    def __init__(self, m):
        self.m = m
        self.db = m.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS ledger(n INTEGER PRIMARY KEY,parent TEXT,request TEXT,hash TEXT,data TEXT);
        CREATE VIRTUAL TABLE IF NOT EXISTS passages USING fts5(body,tokenize='unicode61 remove_diacritics 2');
        """)
        self.facts = {}
        self.threads = {}
        self.head = "root"
        self.previous = None
        self.matrix = []

    def packet(self, n, b):
        if n == 1:
            return {}
        keys = list(dict.fromkeys([*b.requires, *reversed(self.facts)]))
        known = {k: self.facts[k] for k in keys[:20]}
        terms = b.recall or [t for t in re.findall(r"\w+", b.beat) if len(t) > 3][:10]
        hits = []
        if terms:
            query = " OR ".join(
                '"' + t.replace('"', '""') + '"' for t in terms if t.strip()
            )
            if query:
                # Restrict retrieval to the accepted past, even during replay.
                rows = self.db.execute(
                    "SELECT rowid,body FROM passages WHERE passages MATCH ? AND rowid<? ORDER BY rowid DESC LIMIT 3",
                    (query, n - 1),
                )
                hits = [(i, text[:240]) for i, text in rows]
        return dict(
            previous=self.previous,
            states=known,
            questions=dict(list(self.threads.items())[:8]),
            references=hits,
        )

    def commit(self, n, b, ticket, decision):
        state, threads = transition(self.facts, self.threads, b, n, False)
        c = decision.chapter
        data = dict(
            number=n,
            changes=b.set,
            opened=b.open,
            closed=b.close,
            notes=decision.notes,
            summary=c.summary,
            last=c.prose[-210:],
            text_sha=sha(c.model_dump_json()),
        )
        raw = compact(data)
        key = sha(compact([self.head, ticket, raw]))
        stage = f"{n:04}-final"
        old = self.db.execute(
            "SELECT parent,request,hash,data FROM ledger WHERE n=?", (n,)
        ).fetchone()
        passage = c.summary + " " + compact(b.set) + " " + c.prose
        if old:
            entry = self.db.execute(
                "SELECT body FROM passages WHERE rowid=?", (n,)
            ).fetchone()
            if not entry or entry[0] != passage:
                raise ValueError(f"Sai chỉ mục truy hồi chương {n}")
            if (
                old != (self.head, ticket, key, raw)
                or self.m.read(stage, key, Chapter) != c
            ):
                raise ValueError(f"Sai chuỗi biên nhận chương {n}")
        else:
            with self.db:
                self.db.execute(
                    "INSERT INTO ledger VALUES(?,?,?,?,?)",
                    (n, self.head, ticket, key, raw),
                )
                self.db.execute(
                    "INSERT INTO passages(rowid,body) VALUES(?,?)",
                    (n, passage),
                )
                self.db.execute(
                    "INSERT INTO receipt(stage,request,value,digest,metrics) VALUES(?,?,?,?,?)",
                    (
                        stage,
                        key,
                        c.model_dump_json(),
                        data["text_sha"],
                        compact(dict(editor=True, words=len(c.prose.split()))),
                    ),
                )
        self.matrix.append(data | dict(hash=key, parent=self.head))
        self.head = key
        self.previous = dict(chapter=n, summary=c.summary, tail=c.prose[-210:])
        self.facts, self.threads = state, threads
