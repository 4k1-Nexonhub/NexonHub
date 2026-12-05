import unittest

from src.utils import split_discord_message


class SplitMessageTests(unittest.TestCase):
    def test_short_text_is_one_chunk(self):
        self.assertEqual(split_discord_message("Hej!"), ["Hej!"])

    def test_long_text_is_split_without_loss(self):
        original = ("slowo " * 900).strip()
        chunks = split_discord_message(original, limit=500)
        self.assertTrue(all(len(chunk) <= 500 for chunk in chunks))
        self.assertEqual(" ".join(chunks), original)

    def test_empty_text_has_fallback(self):
        self.assertTrue(split_discord_message("  ")[0])


if __name__ == "__main__":
    unittest.main()
