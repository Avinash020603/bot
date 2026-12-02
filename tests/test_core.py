import unittest

from roulette_streak.core import StreakTracker, color_of, find_new_numbers, top_row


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

    def test_reset_prevents_false_streak(self):
        t = StreakTracker(5)
        for x in [35, 28, 24]:  # 3 x black
            t.add(x)
        t.reset()               # a spin was missed here
        out = [t.add(x) for x in [6, 15]]
        self.assertEqual(t.count, 2)
        self.assertTrue(all(o is None for o in out))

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

    def test_no_change(self):
        self.assertEqual(find_new_numbers([5, 21, 25, 11, 22], [5, 21, 25, 11, 22]), [])

    # Real readings from the table, where OCR dropped numbers
    def test_new_spin_while_ocr_drops_a_zero(self):
        old = [33, 15, 0, 0, 34, 2, 10, 10, 5, 21, 25, 11]
        new = [15, 33, 15, 0, 34, 2, 10, 10, 5, 21, 25]  # one 0 missing
        self.assertEqual(find_new_numbers(old, new), [15])

    def test_new_spin_while_ocr_drops_other_numbers(self):
        old = [15, 33, 15, 0, 34, 2, 10, 10, 5, 21, 25]
        new = [27, 15, 0, 0, 34, 2, 10, 10, 5, 21, 25, 11]  # 33 and a 15 missing
        self.assertEqual(find_new_numbers(old, new), [27])

    def test_dropped_number_alone_is_not_a_spin(self):
        old = [15, 33, 15, 0, 0, 34, 2, 10, 10, 5]
        new = [15, 33, 15, 0, 34, 2, 10, 10, 5]
        self.assertEqual(find_new_numbers(old, new), [])

    def test_regained_number_is_not_a_spin(self):
        old = [15, 33, 15, 0, 34, 2, 10, 10, 5]
        new = [15, 33, 15, 0, 0, 34, 2, 10, 10]
        self.assertEqual(find_new_numbers(old, new), [])

    # Real short-strip readings that previously failed to re-sync
    def test_short_strip_new_spin_8(self):
        self.assertEqual(find_new_numbers([27, 14, 8, 14], [8, 27, 14]), [8])

    def test_short_strip_new_spin_22(self):
        self.assertEqual(find_new_numbers([31, 15, 6, 31], [22, 31, 15]), [22])

    def test_short_strip_dropped_first_is_noise(self):
        self.assertEqual(find_new_numbers([27, 14, 8, 14], [14, 8, 14]), [])

    def test_short_strip_unrelated_is_rejected(self):
        self.assertIsNone(find_new_numbers([27, 14, 8, 14], [3, 9, 33]))

    def test_repeat_of_first_number(self):
        old = [7, 22, 31, 4, 18, 9, 30, 12]
        self.assertEqual(find_new_numbers(old, [7, 7, 22, 31, 4, 18, 9, 30]), [7])


class TopRowTest(unittest.TestCase):
    def test_grid_uses_top_row_only(self):
        # (x, y_center, height, number): two rows, given out of order
        items = [(50, 41, 20, 24), (10, 10, 20, 1), (30, 11, 20, 28), (10, 40, 20, 10), (50, 9, 20, 27)]
        self.assertEqual(top_row(items), ([1, 28, 27], 2))

    def test_single_row(self):
        self.assertEqual(top_row([(30, 10, 20, 5), (10, 12, 20, 7)]), ([7, 5], 1))

    def test_empty(self):
        self.assertEqual(top_row([]), ([], 0))


if __name__ == "__main__":
    unittest.main()
