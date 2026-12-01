import unittest

from roulette_streak.core import StreakTracker, color_of, find_new_numbers


class ColorTest(unittest.TestCase):
    def test_colors(self):
        self.assertEqual(color_of(0), "green")
        self.assertEqual(color_of(1), "red")
        self.assertEqual(color_of(2), "black")
        self.assertEqual(color_of(36), "red")
        self.assertEqual(sum(color_of(i) == "red" for i in range(37)), 18)


class StreakTest(unittest.TestCase):
    def test_alerts_once_at_n(self):
        t = StreakTracker(3)
        out = [t.add(x) for x in [1, 3, 5, 7, 2]]
        self.assertIsNone(out[1])
        self.assertIn("RED", out[2])
        self.assertIsNone(out[3])  # "once" mode: no repeat at 4

    def test_every_mode(self):
        t = StreakTracker(2, alert_mode="every")
        out = [t.add(x) for x in [2, 4, 6]]
        self.assertEqual([o is not None for o in out], [False, True, True])

    def test_zero_breaks_streak(self):
        t = StreakTracker(3)
        out = [t.add(x) for x in [1, 3, 0, 5]]
        self.assertTrue(all(o is None for o in out))

    def test_zero_ignored(self):
        t = StreakTracker(3, zero_breaks_streak=False)
        out = [t.add(x) for x in [1, 3, 0, 5]]
        self.assertIsNotNone(out[3])

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            StreakTracker(1)
        with self.assertRaises(ValueError):
            StreakTracker(3).add(37)


class StripTest(unittest.TestCase):
    def test_repeated_number(self):
        self.assertEqual(find_new_numbers([17, 5, 32, 8, 1], [17, 17, 5, 32, 8]), [17])

    def test_two_new(self):
        self.assertEqual(find_new_numbers([17, 5, 32, 8, 1], [4, 9, 17, 5, 32]), [4, 9])

    def test_no_match(self):
        self.assertIsNone(find_new_numbers([1, 2, 3, 4], [9, 8, 7, 6]))


if __name__ == "__main__":
    unittest.main()
