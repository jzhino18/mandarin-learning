#!/usr/bin/env python3
"""Make the next day's 100 words.

    python3 scripts/next_day.py plan
        Prints, as JSON, what today's day needs. Either
          {"action": "write", "day": 4, "words": [...100 words needing sentences...]}
        or, once every HSK 1-2 word has a sentence,
          {"action": "review", ...} after building a review day itself.
        Prints {"action": "none"} if a day dated today already exists (use --force to make another).

    python3 scripts/next_day.py add sentences.json
        sentences.json maps each word id from the plan to [Chinese, pinyin, English].
        Checks them and writes data/days/NNN.json.

Sentence rules (the same style as days 1-3): short (at most 12 characters),
something you'd really say day to day, and the word must appear in the sentence.
"""
import datetime
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DAYS = ROOT / "data" / "days"
WORDLIST = ROOT / "data" / "wordlist.json"
BANK = ROOT / "memory-bank.json"
PER_DAY = 100
MAX_CHARS = 12


def read(p):
    return json.loads(Path(p).read_text("utf-8"))


def write(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", "utf-8")


def days():
    return [read(f) for f in sorted(DAYS.glob("*.json"))]


def today():
    return datetime.date.today().isoformat()


def han_len(s):
    return len(re.findall(r"[\u4e00-\u9fff]", s))


def new_day_number(all_days):
    return max((d["day"] for d in all_days), default=0) + 1


def title_for(words, day, kind):
    levels = sorted({w["level"] for w in words})
    lv = "HSK " + "–".join(str(l) for l in (levels[0], levels[-1])) if len(levels) > 1 else f"HSK {levels[0]}"
    return f"Day {day} · {lv}" + (" review" if kind == "review" else "")


def build_review(all_days, words):
    """Every word has a sentence: build a review day from what you haven't learned yet,
    then the words you learned longest ago."""
    bank = read(BANK)["learned"] if BANK.exists() else {}
    sentence, first_day = {}, {}
    for d in all_days:
        if d.get("kind") != "new":
            continue
        for w in d["words"]:
            sentence.setdefault(w["id"], w["s"])
            first_day.setdefault(w["id"], d["day"])
    pool = [w for w in words if w["id"] in sentence]
    random.shuffle(pool)
    unlearned = sorted((w for w in pool if w["id"] not in bank), key=lambda w: first_day[w["id"]])
    learned = sorted((w for w in pool if w["id"] in bank), key=lambda w: bank[w["id"]]["learnedOn"])
    picked = (unlearned + learned)[:PER_DAY]
    day = new_day_number(all_days)
    out = {"day": day, "date": today(), "kind": "review", "words": [{**w, "s": sentence[w["id"]]} for w in picked]}
    out["title"] = title_for(out["words"], day, "review")
    path = DAYS / f"{day:03d}.json"
    write(path, out)
    return {"action": "review", "day": day, "file": str(path.relative_to(ROOT)),
            "unlearned": min(len(unlearned), PER_DAY), "learned_refresh": max(0, len(picked) - len(unlearned))}


def plan(force=False):
    all_days = days()
    if not force and any(d["date"] == today() for d in all_days):
        return {"action": "none", "reason": f"a day dated {today()} already exists"}
    words = read(WORDLIST)["words"]
    covered = {w["id"] for d in all_days if d.get("kind") == "new" for w in d["words"]}
    remaining = [w for w in words if w["id"] not in covered]
    if not remaining:
        return build_review(all_days, words)
    return {"action": "write", "day": new_day_number(all_days), "date": today(),
            "rules": f"For each word, one short everyday sentence (at most {MAX_CHARS} Chinese characters) that contains the word, with tone-marked pinyin and natural English. Use the meaning given.",
            "words": [{"id": w["id"], "w": w["w"], "r": w["r"], "m": w["m"], "level": w["level"]} for w in remaining[:PER_DAY]]}


def add(path):
    p = plan(force=True)
    if p["action"] != "write":
        sys.exit(f"Nothing to write: {p}")
    sentences = read(path)
    problems = []
    existing = {w["s"][0] for d in days() for w in d["words"]}
    seen = set()
    for w in p["words"]:
        s = sentences.get(w["id"])
        if not (isinstance(s, list) and len(s) == 3 and all(isinstance(x, str) and x.strip() for x in s)):
            problems.append(f"{w['id']}: needs [Chinese, pinyin, English]")
            continue
        if w["w"] not in s[0]:
            problems.append(f"{w['id']}: sentence doesn't contain {w['w']}")
        if han_len(s[0]) > MAX_CHARS:
            problems.append(f"{w['id']}: sentence has {han_len(s[0])} characters (max {MAX_CHARS})")
        if s[0] in existing or s[0] in seen:
            problems.append(f"{w['id']}: sentence already used")
        if not re.search(r"[āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ]", s[1]):
            problems.append(f"{w['id']}: pinyin has no tone marks")
        seen.add(s[0])
    extra = set(sentences) - {w["id"] for w in p["words"]}
    if extra:
        problems.append("ids not in today's plan: " + ", ".join(sorted(extra)))
    if problems:
        sys.exit("Not written. Fix these:\n  " + "\n  ".join(problems))
    out = {"day": p["day"], "date": p["date"], "kind": "new",
           "words": [{**w, "s": sentences[w["id"]]} for w in p["words"]]}
    out["title"] = title_for(out["words"], p["day"], "new")
    dest = DAYS / f"{p['day']:03d}.json"
    write(dest, out)
    print(json.dumps({"written": str(dest.relative_to(ROOT)), "day": p["day"], "words": len(out["words"]), "title": out["title"]}, ensure_ascii=False))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["plan"]:
        print(json.dumps(plan(force="--force" in args), ensure_ascii=False, indent=1))
    elif args[:1] == ["add"] and len(args) == 2:
        add(args[1])
    else:
        sys.exit(__doc__)
