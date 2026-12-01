"""Read results from the screen by OCR-ing the recent-numbers strip."""

import ctypes
import time

from ..core import find_new_numbers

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

    def read_strip(self):
        import numpy as np
        from PIL import Image

        shot = self.sct.grab(self.c["region"])
        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        k = self.c.get("upscale", 2)
        if k and k > 1:
            img = img.resize((img.width * k, img.height * k), Image.LANCZOS)

        items = []
        for box, text, conf in self.reader.readtext(np.array(img), allowlist="0123456789"):
            text = text.strip()
            if conf < self.c.get("min_confidence", 0.5) or not text.isdigit():
                continue
            n = int(text)
            if 0 <= n <= 36:
                items.append((min(p[0] for p in box), min(p[1] for p in box), n))

        side = self.c.get("newest_side", "left")
        if side in ("left", "right"):
            items.sort(key=lambda t: t[0], reverse=(side == "right"))
        else:  # "top" / "bottom" for vertical strips
            items.sort(key=lambda t: t[1], reverse=(side == "bottom"))
        return [n for _, _, n in items]

    def spins(self):
        """Yield each new number, oldest first."""
        prev, candidate, seen = None, None, 0
        while True:
            cur = self.read_strip()
            if len(cur) >= 3:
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
                            print(f"[re-sync: couldn't match {prev[:6]} -> {cur[:6]}; skipping]", flush=True)
                        else:
                            yield from reversed(new)
                        prev = cur
            time.sleep(self.c.get("poll_seconds", 1.5))
