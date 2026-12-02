"""Read results from the screen by OCR-ing the recent-numbers strip."""

import ctypes
import time
import warnings

from ..core import find_new_numbers, top_row

# torch prints harmless deprecation / "no GPU" warnings when EasyOCR loads.
warnings.filterwarnings("ignore", category=UserWarning)

# Make screen capture and the calibration window use the same (physical) pixels
# on Windows displays with scaling (125%, 150%, ...).
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass


def calibrate(save_preview: str = "region_preview.png"):
    """Let the user drag a box around the recent-numbers strip. Returns the region or None."""
    import tkinter as tk

    import mss
    from PIL import Image, ImageTk

    with mss.mss() as sct:
        mon = sct.monitors[1]  # primary monitor
        shot = sct.grab(mon)
    img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")

    root = tk.Tk()
    root.attributes("-fullscreen", True)
    root.attributes("-topmost", True)
    canvas = tk.Canvas(root, cursor="cross", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    tk_img = ImageTk.PhotoImage(img)
    canvas.create_image(0, 0, image=tk_img, anchor="nw")
    canvas.create_text(
        mon["width"] // 2, 30, fill="yellow", font=("Segoe UI", 18, "bold"),
        text="Drag a box around the RECENT NUMBERS strip, then release. Esc = cancel",
    )

    state = {"start": None, "rect": None, "region": None}

    def down(e):
        state["start"] = (e.x, e.y)
        state["rect"] = canvas.create_rectangle(e.x, e.y, e.x, e.y, outline="red", width=3)

    def move(e):
        if state["start"]:
            x0, y0 = state["start"]
            canvas.coords(state["rect"], x0, y0, e.x, e.y)

    def up(e):
        if not state["start"]:
            return
        x0, y0 = state["start"]
        left, top = min(x0, e.x), min(y0, e.y)
        w, h = abs(e.x - x0), abs(e.y - y0)
        if w > 10 and h > 5:
            state["region"] = {"left": mon["left"] + left, "top": mon["top"] + top, "width": w, "height": h}
            root.destroy()

    canvas.bind("<ButtonPress-1>", down)
    canvas.bind("<B1-Motion>", move)
    canvas.bind("<ButtonRelease-1>", up)
    root.bind("<Escape>", lambda e: root.destroy())
    root.mainloop()

    r = state["region"]
    if r:
        x, y = r["left"] - mon["left"], r["top"] - mon["top"]
        img.crop((x, y, x + r["width"], y + r["height"])).save(save_preview)
    return r


class OcrSource:
    def __init__(self, cfg: dict):
        import easyocr
        import mss

        self.c = cfg["ocr"]
        if not self.c.get("region"):
            raise SystemExit("No screen region set. Run:  roulette-streak calibrate")
        print("Loading OCR model (first run downloads it, ~100 MB)...", flush=True)
        self.reader = easyocr.Reader(["en"], gpu=False, verbose=False)
        self.sct = mss.mss()
        self.warned_rows = False

    def read_strip(self):
        import numpy as np
        from PIL import Image

        shot = self.sct.grab(self.c["region"])
        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        k = self.c.get("upscale", 2)
        if k and k > 1:
            img = img.resize((img.width * k, img.height * k), Image.LANCZOS)

        # Brightest channel per pixel: red, green and white digits all become
        # bright on the dark background, so red numbers aren't missed.
        gray = np.array(img).max(axis=2)

        items = []
        # width_ths: don't merge neighbouring numbers into one box ("0 0" -> "00",
        # "33 15" -> "3315"), which made numbers silently disappear.
        for box, text, conf in self.reader.readtext(gray, allowlist="0123456789", width_ths=0.05):
            text = text.strip()
            if conf < self.c.get("min_confidence", 0.5) or not text.isdigit():
                continue
            n = int(text)
            if 0 <= n <= 36:
                ys = [p[1] for p in box]
                items.append((min(p[0] for p in box), (min(ys) + max(ys)) / 2, max(ys) - min(ys), n))

        side = self.c.get("newest_side", "left")
        if side in ("top", "bottom"):  # vertical strips
            items.sort(key=lambda t: t[1], reverse=(side == "bottom"))
            return [t[3] for t in items]

        numbers, n_rows = top_row(items)
        if n_rows > 1 and not self.warned_rows:
            self.warned_rows = True
            print(f"[warning: the marked area has {n_rows} rows of numbers; using only the top row. "
                  f"For best results run `run calibrate` and box just ONE row of recent results]", flush=True)
        return numbers[::-1] if side == "right" else numbers

    def spins(self):
        """Yield each new number, oldest first. Yields None when spins may have
        been missed, so the caller can reset the streak instead of counting wrong."""
        prev, candidate, seen = None, None, 0
        short_reads, warned_short = 0, False
        while True:
            cur = self.read_strip()
            if 2 <= len(cur) < 5:
                short_reads += 1
                if short_reads >= 5 and not warned_short:
                    warned_short = True
                    print(f"[warning: only {len(cur)} numbers readable in the marked area. Run `run calibrate` "
                          f"and box the WHOLE row (10+ numbers) - more numbers = fewer sync errors]", flush=True)
            if len(cur) >= 2:
                if cur == candidate:
                    seen += 1
                else:
                    candidate, seen = cur, 1

                if seen == self.c.get("stable_frames", 2):
                    if prev is None:
                        print(f"Synced. Strip currently shows (newest first): {cur}", flush=True)
                        prev = cur
                    elif cur != prev:
                        new = find_new_numbers(prev, cur)
                        if new is None:
                            print(f"[re-sync: couldn't match {prev} -> {cur}]", flush=True)
                            yield None
                        else:
                            yield from reversed(new)  # [] = just OCR noise, nothing new
                        prev = cur
            time.sleep(self.c.get("poll_seconds", 1.5))
