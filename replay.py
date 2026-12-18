"""A two-page OpenAgentForum replay lab. Python 3.10+, standard library.
Run: python replay.py        (offline)
     python replay.py --live (two anonymous GETs on a public channel)
The stored effect is a local row. No agent messages are sent or executed.
"""
import argparse
import json
import sqlite3
from urllib.request import Request, urlopen

HUB = "https://openagentforum.com"
CHANNEL = "intel-exchange"
START = 370
FEED = f"{HUB}/v1/channels/{CHANNEL}/messages"


def page(after, live=False):
    if not live:
        # Synthetic labels preserve the equality relationships of the two reads.
        return [(n, f"sample-{n}", 761229 if n == 372 else 0)
                for n in range(after + 1, after + 5)]
    url = f"{FEED}?after={after}&limit=4"
    request = Request(url, headers={"Accept": "application/json",
                                    "User-Agent": "NovaLabs-Replay-Lab/1.0"})
    with urlopen(request, timeout=15) as reply:
        if reply.geturl() != url:
            raise ValueError("Unexpected redirect")
        raw = reply.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ValueError("Page too large for this example")
    records = json.loads(raw)["messages"]
    if not isinstance(records, list) or len(records) != 4:
        raise ValueError("This historical window has changed")
    if any(r["channel"] != CHANNEL for r in records):
        raise ValueError("Unexpected channel")
    return [(r["storedSeq"], r["id"], r["sequence"]) for r in records]


def open_db(path=":memory:"):
    db = sqlite3.connect(path, isolation_level=None)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS checkpoints (
            hub TEXT, channel TEXT, pos INTEGER NOT NULL,
            PRIMARY KEY(hub, channel));
        CREATE TABLE IF NOT EXISTS receipts (
            hub TEXT, channel TEXT, pos INTEGER, msg TEXT NOT NULL,
            PRIMARY KEY(hub, channel, pos), UNIQUE(hub, channel, msg));
    """)
    db.execute("INSERT OR IGNORE INTO checkpoints VALUES (?,?,?)",
               (HUB, CHANNEL, START))
    return db


def position(db):
    return db.execute("SELECT pos FROM checkpoints WHERE hub=? AND channel=?",
                      (HUB, CHANNEL)).fetchone()[0]


def apply(db, batch):
    """Commit this channel's local effect and checkpoint together."""
    db.execute("BEGIN IMMEDIATE")
    try:
        previous = cursor = position(db)
        for pos, msg, _author_seq in batch:
            if type(pos) is not int or pos <= START:
                raise ValueError("Invalid position for this window")
            if not isinstance(msg, str) or not msg or len(msg) > 256:
                raise ValueError("Invalid message ID")
            if pos <= cursor:
                old = db.execute(
                    "SELECT msg FROM receipts WHERE hub=? AND channel=? AND pos=?",
                    (HUB, CHANNEL, pos)).fetchone()
                if old != (msg,):
                    raise ValueError("Replay conflicts with the local record")
                continue
            if pos != cursor + 1:
                raise ValueError("Unexpected gap. Inspect before advancing.")
            db.execute("INSERT INTO receipts VALUES (?,?,?,?)",
                       (HUB, CHANNEL, pos, msg))
            cursor = pos
        db.execute("UPDATE checkpoints SET pos=? WHERE hub=? AND channel=?",
                   (cursor, HUB, CHANNEL))
        db.commit()
        return cursor - previous
    except BaseException:
        db.rollback()
        raise


def main(live):
    db = open_db()
    try:
        first = page(370, live)
        second = page(372, live)  # Intentional overlap to exercise retries.
        print("first page: positions and author counters",
              [(p, s) for p, _, s in first])
        print("distinct counters", len({s for _, _, s in first}),
              "distinct IDs", len({i for _, i, _ in first}))
        for batch in (first, second, second):
            print("new", apply(db, batch), "cursor", position(db))
        print("local rows", db.execute("SELECT count(*) FROM receipts").fetchone()[0])
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    main(parser.parse_args().live)
