"""Read results from the game's live WebSocket feed (passive: listens only).

1. `roulette-streak sniff` records feed messages to ws_log.jsonl
2. find the message carrying the winning number and set ws.result_regex
   in config.json (first capture group = the number)
3. `roulette-streak ws` reads each result using that regex
"""

import json
import queue
import re
import time
from pathlib import Path

PROFILE_DIR = Path.cwd() / "browser_profile"


def _open_browser(p, url):
    kwargs = dict(user_data_dir=str(PROFILE_DIR), headless=False, no_viewport=True)
    try:
        ctx = p.chromium.launch_persistent_context(channel="chrome", **kwargs)
    except Exception:
        ctx = p.chromium.launch_persistent_context(**kwargs)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    if url:
        page.goto(url)
    return ctx, page


def _hook_all_pages(ctx, on_frame):
    def on_ws(ws):
        ws.on("framereceived", lambda payload: on_frame(ws.url, payload))

    for pg in ctx.pages:
        pg.on("websocket", on_ws)
    ctx.on("page", lambda pg: pg.on("websocket", on_ws))


def _as_text(payload):
    if isinstance(payload, bytes):
        try:
            return payload.decode("utf-8")
        except UnicodeDecodeError:
            return None
    return payload


def sniff(cfg: dict, out_file="ws_log.jsonl"):
    from playwright.sync_api import sync_playwright

    print("A browser will open. Log in, open the roulette table, and let 3-5 spins happen.")
    print("Note each winning number as it lands. Close the browser when done.\n")
    count = 0
    with sync_playwright() as p, open(out_file, "a", encoding="utf-8") as f:
        ctx, _ = _open_browser(p, cfg["ws"].get("url"))

        def on_frame(url, payload):
            nonlocal count
            text = _as_text(payload)
            if text is None or len(text) > 20000:
                return
            f.write(json.dumps({"t": time.strftime("%H:%M:%S"), "ws": url, "msg": text}) + "\n")
            f.flush()
            count += 1

        _hook_all_pages(ctx, on_frame)
        try:
            while ctx.pages:
                ctx.pages[0].wait_for_timeout(1000)
        except Exception:
            pass
    print(f"Saved {count} messages to {out_file}. It may contain your login session - keep it private.")


class WsSource:
    def __init__(self, cfg: dict):
        self.c = cfg["ws"]
        if not self.c.get("result_regex"):
            raise SystemExit("ws.result_regex is not set in config.json. Run `roulette-streak sniff` first.")
        self.rx = re.compile(self.c["result_regex"])

    def spins(self):
        from playwright.sync_api import sync_playwright

        q = queue.Queue()
        last = {"n": None, "t": 0.0}

        def on_frame(url, payload):
            text = _as_text(payload)
            m = self.rx.search(text) if text else None
            if not m:
                return
            n = int(m.group(1))
            now = time.time()
            # the same result is often broadcast several times; ignore repeats
            if n == last["n"] and now - last["t"] < self.c.get("dedupe_seconds", 15):
                return
            last["n"], last["t"] = n, now
            if 0 <= n <= 36:
                q.put(n)

        with sync_playwright() as p:
            ctx, _ = _open_browser(p, self.c.get("url"))
            _hook_all_pages(ctx, on_frame)
            print("Browser open. Log in and open the table; results will appear here.", flush=True)
            while ctx.pages:
                ctx.pages[0].wait_for_timeout(500)
                while not q.empty():
                    yield q.get()
