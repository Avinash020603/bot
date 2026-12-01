"""Alert channels: console, sound, Windows pop-up, Telegram."""

import json
import threading
import urllib.parse
import urllib.request


class Alerter:
    def __init__(self, cfg: dict):
        self.cfg = cfg.get("alerts", {})

    def send(self, message: str):
        print(f"\n*** ALERT: {message} ***\n", flush=True)
        if self.cfg.get("sound"):
            threading.Thread(target=self._beep, daemon=True).start()
        if self.cfg.get("windows_popup"):
            self._popup(message)
        tg = self.cfg.get("telegram", {})
        if tg.get("enabled") and tg.get("bot_token") and tg.get("chat_id"):
            threading.Thread(target=self._telegram, args=(tg, message), daemon=True).start()

    @staticmethod
    def _beep():
        try:
            import winsound
            for _ in range(3):
                winsound.Beep(1200, 250)
                winsound.Beep(900, 250)
        except Exception:
            print("\a", end="", flush=True)  # terminal bell on non-Windows

    @staticmethod
    def _popup(message: str):
        try:
            from plyer import notification
            notification.notify(title="Roulette streak", message=message, timeout=8)
        except Exception as e:
            print(f"[pop-up failed: {e}]")

    @staticmethod
    def _telegram(tg: dict, message: str):
        try:
            url = f"https://api.telegram.org/bot{tg['bot_token']}/sendMessage"
            data = urllib.parse.urlencode({"chat_id": tg["chat_id"], "text": message}).encode()
            with urllib.request.urlopen(url, data=data, timeout=10) as r:
                json.load(r)
        except Exception as e:
            print(f"[telegram failed: {e}]")
