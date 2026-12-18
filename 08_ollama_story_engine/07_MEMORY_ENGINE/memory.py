import sqlite3, json, hashlib, time
from local_model import generate
from capacity import available
from prompts import compact


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


class Memory:
    def __init__(self, folder):
        self.db = sqlite3.connect(folder / "memory.sqlite", timeout=60)
        self.db.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA synchronous=FULL;
        CREATE TABLE IF NOT EXISTS receipt(stage TEXT PRIMARY KEY, request TEXT, value TEXT, digest TEXT, metrics TEXT, updated TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY, stage TEXT, status TEXT, detail TEXT, updated TEXT DEFAULT CURRENT_TIMESTAMP);
        """)

    def mark(self, stage, status, detail=""):
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO state(id,stage,status,detail) VALUES(1,?,?,?)",
                (stage, status, detail),
            )
        print(stage, status, detail[:150], flush=True)

    def read(self, stage, key, schema):
        row = self.db.execute(
            "SELECT request,value,digest FROM receipt WHERE stage=?", (stage,)
        ).fetchone()
        if not row:
            return None
        if key != row[0] or sha(row[1]) != row[2]:
            raise ValueError(
                f"{stage}: nội dung hoặc cấu hình đã thay đổi. Khôi phục bản gốc hoặc tạo thư mục bộ mới."
            )
        return schema.model_validate_json(row[1])

    def save(self, stage, key, value, metrics):
        raw = value.model_dump_json()
        with self.db:
            self.db.execute(
                "INSERT INTO receipt(stage,request,value,digest,metrics) VALUES(?,?,?,?,?)",
                (stage, key, raw, sha(raw), compact(metrics)),
            )

    def ask(self, stage, prompt, schema, seed=19):
        key = sha(compact([self.model_id, prompt, schema.model_json_schema(), seed]))
        result = self.read(stage, key, schema)
        if result:
            print(stage, "reuse", flush=True)
            return result
        self.mark(stage, "running")
        for _ in range(30):
            if available() >= 8:
                break
            time.sleep(2)
        else:
            raise RuntimeError("Còn dưới 8 GiB RAM khả dụng, tạm dừng")
        start = time.monotonic()
        value, stats = generate(self.model, prompt, schema, seed)
        stats["wall_seconds"] = round(time.monotonic() - start, 2)
        self.save(stage, key, value, stats)
        self.mark(stage, "ack", str(stats["eval_count"]) + " tokens")
        return value

    def stats(self):
        return {
            stage: json.loads(raw)
            for stage, raw in self.db.execute(
                "SELECT stage,metrics FROM receipt ORDER BY rowid"
            )
        }


def recall(history):
    return [
        dict(chapter=i + 1, summary=c.summary, open=c.unresolved)
        for i, c in enumerate(history)
        if i == 0 or i >= len(history) - 2
    ]
