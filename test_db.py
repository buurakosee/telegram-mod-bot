import os
import tempfile
import unittest

from db import DEFAULT_RULES, DEFAULT_WELCOME, Database


class DatabaseTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.db = Database(self.path)

    def tearDown(self):
        os.remove(self.path)

    def test_defaults(self):
        self.assertEqual(self.db.welcome(1), DEFAULT_WELCOME)
        self.assertEqual(self.db.rules(1), DEFAULT_RULES)
        self.assertFalse(self.db.antilink(1))

    def test_settings_are_per_chat(self):
        self.db.set_setting(1, "rules", "Saygılı ol")
        self.db.set_setting(1, "antilink", 1)
        self.assertEqual(self.db.rules(1), "Saygılı ol")
        self.assertTrue(self.db.antilink(1))
        self.assertEqual(self.db.rules(2), DEFAULT_RULES)
        self.assertFalse(self.db.antilink(2))

    def test_warns_increment_and_reset(self):
        self.assertEqual(self.db.add_warn(1, 10), 1)
        self.assertEqual(self.db.add_warn(1, 10), 2)
        self.assertEqual(self.db.get_warns(1, 10), 2)
        self.assertEqual(self.db.get_warns(1, 11), 0)
        self.assertEqual(self.db.get_warns(2, 10), 0)
        self.db.reset_warns(1, 10)
        self.assertEqual(self.db.get_warns(1, 10), 0)

    def test_invalid_field_rejected(self):
        with self.assertRaises(AssertionError):
            self.db.set_setting(1, "x; DROP TABLE warns", "1")


if __name__ == "__main__":
    unittest.main()
