"""Command-line entry point: `roulette-streak [command]`."""

import argparse
import csv
import random
import time
from pathlib import Path

from . import __version__, config
from .alerts import Alerter
from .core import StreakTracker, color_of

COMMANDS = {
    "ocr": "watch the screen and alert (default; calibrates on first run)",
    "calibrate": "mark the recent-numbers strip on screen",
    "sniff": "record the game's live data feed (one-time setup for ws)",
    "ws": "read the live data feed and alert",
    "manual": "type each number yourself",
    "simulate": "test with random spins, no casino needed",
}


def run(source, cfg, alerter):
    tracker = StreakTracker(cfg["n"], cfg["alert_mode"], cfg["zero_breaks_streak"])
    log_path = Path(cfg["log_file"])
    new_file = not log_path.exists()

    print(f"Watching for {cfg['n']} of the same color in a row. Ctrl+C to stop.\n", flush=True)
    with open(log_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["time", "number", "color", "streak_color", "streak"])
        try:
            for number in source:
                if number is None:  # source lost track; a spin may be missing
                    tracker.reset()
                    print("[streak reset - a spin may have been missed, so counting starts again "
                          "to avoid a false alert]", flush=True)
                    writer.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), "", "missed?", "", 0])
                    f.flush()
                    continue
                msg = tracker.add(number)
                print(f"{time.strftime('%H:%M:%S')}  {number:>2}  {color_of(number):<5}  "
                      f"streak: {tracker.count} x {tracker.color}", flush=True)
                writer.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), number, color_of(number),
                                 tracker.color, tracker.count])
                f.flush()
                if msg:
                    alerter.send(msg)
        except KeyboardInterrupt:
            print("\nStopped.")


def manual_source():
    while True:
        try:
            s = input("Number (q to quit): ").strip().lower()
        except EOFError:
            return
        if s == "q":
            return
        if s.isdigit() and 0 <= int(s) <= 36:
            yield int(s)
        else:
            print("Enter 0-36.")


def simulate(cfg, spins):
    tracker = StreakTracker(cfg["n"], "once", cfg["zero_breaks_streak"])
    alerts = sum(1 for _ in range(spins) if tracker.add(random.randint(0, 36)))
    print(f"{spins} random spins, n={cfg['n']}: {alerts} alerts "
          f"(about 1 every {spins / max(alerts, 1):.0f} spins)")


def do_calibrate(cfg_path):
    from .sources.ocr import calibrate

    region = calibrate()
    if not region:
        print("Cancelled.")
        return None
    cfg = config.load(cfg_path)
    cfg["ocr"]["region"] = region
    config.save(cfg_path, cfg)
    print(f"Saved region {region}. Check region_preview.png to confirm it covers the numbers.")
    return region


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="roulette-streak",
        description="Alerts you when the same roulette color lands n times in a row.",
        epilog="commands:\n" + "\n".join(f"  {k:<10} {v}" for k, v in COMMANDS.items()),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("command", nargs="?", default="ocr", choices=COMMANDS, metavar="command")
    ap.add_argument("--n", type=int, help="override n from config.json for this run")
    ap.add_argument("--config", type=Path, default=Path("config.json"), help="settings file (default: ./config.json)")
    ap.add_argument("--spins", type=int, default=100_000, help="number of spins for simulate")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = ap.parse_args(argv)

    cfg = config.load(args.config)
    if args.n:
        cfg["n"] = args.n

    if args.command == "simulate":
        simulate(cfg, args.spins)
    elif args.command == "manual":
        run(manual_source(), cfg, Alerter(cfg))
    elif args.command == "calibrate":
        do_calibrate(args.config)
    elif args.command == "ocr":
        from .sources.ocr import OcrSource

        if not cfg["ocr"].get("region"):
            print("First run: mark where the recent numbers are on screen.")
            region = do_calibrate(args.config)
            if not region:
                return
            cfg["ocr"]["region"] = region
        run(OcrSource(cfg).spins(), cfg, Alerter(cfg))
    elif args.command == "sniff":
        from .sources.ws import sniff

        sniff(cfg)
    elif args.command == "ws":
        from .sources.ws import WsSource

        run(WsSource(cfg).spins(), cfg, Alerter(cfg))


if __name__ == "__main__":
    main()
