"""Pure logic: number -> color, streak tracking, and matching the results strip."""

RED = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}


def color_of(number: int) -> str:
    if number == 0:
        return "green"
    return "red" if number in RED else "black"


class StreakTracker:
    """Counts consecutive spins of the same color.

    alert_mode:
      "once"  -> alert only when the streak reaches exactly n
      "every" -> alert on every spin while the streak is >= n
    zero_breaks_streak:
      True  -> a 0 resets the streak (standard)
      False -> a 0 is ignored; the streak carries on
    """

    def __init__(self, n: int, alert_mode: str = "once", zero_breaks_streak: bool = True):
        if n < 2:
            raise ValueError("n must be at least 2")
        if alert_mode not in ("once", "every"):
            raise ValueError('alert_mode must be "once" or "every"')
        self.n = n
        self.alert_mode = alert_mode
        self.zero_breaks_streak = zero_breaks_streak
        self.color = None
        self.count = 0

    def add(self, number: int):
        """Feed one spin. Returns an alert message, or None."""
        if not 0 <= number <= 36:
            raise ValueError(f"invalid roulette number: {number}")
        color = color_of(number)

        if color == "green" and not self.zero_breaks_streak:
            return None

        if color == self.color:
            self.count += 1
        else:
            self.color = color
            self.count = 1

        if color == "green":
            return None

        hit = self.count == self.n if self.alert_mode == "once" else self.count >= self.n
        if hit:
            return f"{self.color.upper()} has come {self.count} times in a row (last: {number})"
        return None


def top_row(items):
    """items: (x, y, height, number) boxes found on screen.

    Groups them into rows and returns (numbers in the top row sorted left to
    right, number of rows found). Used so that a box drawn around a whole
    results grid still reads only the newest row.
    """
    if not items:
        return [], 0
    rows = []
    for it in sorted(items, key=lambda t: t[1]):
        if rows and abs(it[1] - rows[-1][0][1]) < 0.6 * max(it[2], rows[-1][0][2]):
            rows[-1].append(it)
        else:
            rows.append([it])
    return [t[3] for t in sorted(rows[0], key=lambda t: t[0])], len(rows)


def find_new_numbers(old, new, max_shift=4, min_overlap=3):
    """Compare the previous and current results strip (both newest first).

    Returns the new spins (newest first), or None if the strips can't be lined up.
    Reading the whole strip means a repeated number (17 then 17) is still caught.
    """
    for s in range(1, max_shift + 1):
        m = min(len(new) - s, len(old), 8)
        if m < min_overlap:
            break
        if new[s:s + m] == old[:m]:
            return new[:s]
    return None
