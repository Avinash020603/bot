# roulette-streak

Watches a live roulette table and alerts you when the same color lands **n times in a row**. You choose n.

It only watches. It never clicks, bets or logs in for you.

```
21:04:12   7  red    streak: 3 x red
21:04:58  12  red    streak: 4 x red
21:05:41  30  red    streak: 5 x red

*** ALERT: RED has come 5 times in a row (last: 30) ***
```

## Quick start (Windows)

You need [Python 3.10+](https://www.python.org/downloads/). When installing it, tick **"Add Python to PATH"**.

```
git clone https://github.com/Avinash020603/bot.git
cd bot
run
```

You can also double-click `run.bat`. The first run installs everything into a local `.venv` folder (about 1–2 GB, a few minutes). After that it starts straight away. If you move or copy the folder, the next run rebuilds `.venv` automatically.

Without git, download the zip (Code → Download ZIP on GitHub), extract it and double-click `run.bat`.

On the first run, a screenshot of your screen opens. Drag a box around the table's **recent numbers** strip. From then on, each spin is printed, and you get a sound and a pop-up when the streak reaches n.

## Commands

| Command | What it does |
|---|---|
| `run` | Watch the screen and alert. Asks you to mark the strip the first time. |
| `run calibrate` | Mark the recent-numbers strip again (for example after moving the window) |
| `run sniff` | Record the game's live data feed, for setting up `ws` |
| `run ws` | Read results from the live data feed instead of the screen |
| `run manual` | Type each number yourself |
| `run simulate` | Test with 100,000 random spins. No casino needed. |

Add `--n 7` to any command to change n for that run.

If you prefer installing it as a normal package: `pip install .`, then `playwright install chromium`, then use `roulette-streak` instead of `run`.

## Settings

`config.json` is created in the project folder on first run.

| Setting | Meaning |
|---|---|
| `n` | Streak length that triggers an alert (default 5) |
| `alert_mode` | `"once"` alerts when the streak reaches n. `"every"` alerts on every spin after that too. |
| `zero_breaks_streak` | `true`: a 0 resets the streak. `false`: a 0 is ignored. |
| `alerts.sound`, `alerts.windows_popup` | Turn each alert type on or off |
| `alerts.telegram` | Phone alerts. Create a bot with [@BotFather](https://t.me/BotFather), paste its token, and set your chat id. |
| `ocr.newest_side` | Where the newest number sits in the strip: `left`, `right`, `top` or `bottom` |
| `ocr.poll_seconds` | How often the screen is read |
| `ws.url`, `ws.result_regex` | Live-feed mode. The regex's first group must capture the winning number. |

## Reading the live feed (optional, more accurate)

1. Run `run sniff`. Log in, open the table and let 3–5 spins land, writing each number down. Close the browser.
2. Open `ws_log.jsonl` and find the message containing the winning number. Write a regex that captures it and put it in `ws.result_regex`.
3. Run `run ws`.

`ws_log.jsonl` and `browser_profile/` contain your login session. They're listed in `.gitignore`, so never force-add them.

## Tests

```
python -m unittest discover -s tests
```

## Disclaimer

- Each spin is independent. A streak does **not** change the odds of the next spin. This tool tells you a streak happened and gives no edge.
- Many casinos' terms prohibit automated tools, even passive ones. Check before using it, because your account is your responsibility.
- Gamble responsibly.
