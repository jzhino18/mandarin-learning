# HSK Daily Quiz

A quiz site you run on your own computer for learning HSK 1 and 2 vocabulary. It adds 100 words a day. You answer one word at a time by picking its meaning from 4 options, and you can see the word used in a short everyday sentence like 下雨了，我们点外卖吧。 ("It's raining, let's order delivery.").

## Run it

```bash
python3 server.py
```

Then open http://localhost:8800. It only needs Python 3, with no packages to install.

## How it works

- **Days.** Each file in `data/days/` holds 100 words. For each word it stores the pinyin, the meaning and a sentence (Chinese, pinyin, English). Days 1 to 3 cover all 300 HSK 1 words. Days 4 and 5 cover the 200 HSK 2 words. Once every word has a sentence, each new day is a review set: first the words you haven't learned yet, then the ones you learned longest ago.
- **Memory bank.** A word counts as learned when you get it right the first time it comes up in a session. It's saved to `memory-bank.json` as soon as you answer. When the session ends, the server commits that file and pushes it. Words you get right during "Retry the ones I missed" or "Review memory bank" don't count, because those are practice.
- **Daily words.** A scheduled Claude task runs every morning. It runs `python3 scripts/next_day.py plan`, writes the sentences, adds them with `scripts/next_day.py add`, then commits and pushes. The script checks every sentence before writing the day: it must contain the word, be 12 characters or fewer, have tone-marked pinyin, and not already be used.

## Files

| Path | What it is |
|---|---|
| `server.py` | Local server for the site and the memory bank API |
| `site/index.html` | The quiz |
| `data/wordlist.json` | The 500 HSK 1–2 words with pinyin and meanings |
| `data/days/NNN.json` | One file per day |
| `memory-bank.json` | Words you've learned and a log of your sessions |
| `scripts/next_day.py` | Plans, checks and writes each day |
| `hsk-context-sentences/` | A Chrome extension that adds the sentence button to the hsk-exam.com quiz |

Word list: HSK 3.0, levels 1 and 2. All sentences are original.
