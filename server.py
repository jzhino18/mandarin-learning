#!/usr/bin/env python3
"""Local server for the HSK quiz site.

Serves the site and the daily word sets, and keeps memory-bank.json up to date:
a word you answer correctly the first time it comes up in a session is saved
there straight away. When a session ends, the memory bank is committed and
pushed to GitHub in the background.

    python3 server.py            # http://localhost:8800
    python3 server.py --no-push  # commit locally, don't push
"""
import argparse
import datetime
import json
import os
import subprocess
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DAYS = ROOT / "data" / "days"
BANK = ROOT / "memory-bank.json"
LOCK = threading.Lock()
PUSH = True


def load_bank():
    if BANK.exists():
        return json.loads(BANK.read_text("utf-8"))
    return {"learned": {}, "sessions": []}


def save_bank(bank):
    tmp = BANK.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(bank, ensure_ascii=False, indent=1) + "\n", "utf-8")
    os.replace(tmp, BANK)


def load_days():
    days = []
    for f in sorted(DAYS.glob("*.json")):
        d = json.loads(f.read_text("utf-8"))
        days.append(d)
    return days


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def commit_bank(message):
    """Commit memory-bank.json (and push, unless --no-push). Runs in a thread."""
    with LOCK:
        if not git("status", "--porcelain", "memory-bank.json").stdout.strip():
            return
        git("add", "memory-bank.json")
        r = git("commit", "-m", message)
        if r.returncode != 0:
            print("[memory bank] commit failed:", r.stderr.strip() or r.stdout.strip())
            return
        print("[memory bank] committed:", message)
        if PUSH:
            r = git("push", "--quiet")
            print("[memory bank] pushed" if r.returncode == 0 else "[memory bank] push failed: " + r.stderr.strip())


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def log_message(self, fmt, *args):
        if "/api/" in (args[0] if args else ""):
            super().log_message(fmt, *args)

    def send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.path = "/site/index.html"
        if self.path == "/api/state":
            with LOCK:
                bank = load_bank()
            days = load_days()
            return self.send_json({"days": days, "learned": bank["learned"], "sessions": bank["sessions"][-20:]})
        # only the site and the word data are served
        if not (self.path.startswith("/site/") or self.path.startswith("/data/")):
            return self.send_error(404)
        return super().do_GET()

    def do_POST(self):
        try:
            body = self.read_json()
        except ValueError:
            return self.send_error(400, "bad json")
        today = datetime.date.today().isoformat()

        if self.path == "/api/learned":
            # {"day": 3, "word": {"id": "hsk1:能", "w": "能", "r": "néng", "m": "..."}}
            word, day = body.get("word") or {}, body.get("day")
            if not word.get("id"):
                return self.send_error(400, "missing word id")
            with LOCK:
                bank = load_bank()
                added = word["id"] not in bank["learned"]
                if added:
                    bank["learned"][word["id"]] = {
                        "w": word.get("w"), "r": word.get("r"), "m": word.get("m"),
                        "day": day, "learnedOn": today,
                    }
                    save_bank(bank)
            return self.send_json({"added": added, "total": len(bank["learned"])})

        if self.path == "/api/session":
            # {"day": 3, "title": "...", "answered": 100, "correct": 80, "learned": [ids], "missed": [ids]}
            learned = body.get("learned") or []
            with LOCK:
                bank = load_bank()
                bank["sessions"].append({
                    "date": today,
                    "time": datetime.datetime.now().strftime("%H:%M"),
                    "day": body.get("day"),
                    "title": body.get("title"),
                    "answered": body.get("answered", 0),
                    "correct": body.get("correct", 0),
                    "learned": learned,
                    "missed": body.get("missed") or [],
                })
                save_bank(bank)
                total = len(bank["learned"])
            msg = f"Memory bank: +{len(learned)} words from {body.get('title') or 'a session'} ({total} learned)"
            threading.Thread(target=commit_bank, args=(msg,), daemon=True).start()
            return self.send_json({"saved": True, "total": total})

        return self.send_error(404)


def main():
    global PUSH
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8800)
    p.add_argument("--no-push", action="store_true", help="commit the memory bank but don't push")
    a = p.parse_args()
    PUSH = not a.no_push
    server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"HSK quiz running at http://localhost:{a.port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
