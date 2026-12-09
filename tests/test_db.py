import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from engine import db


class AddContactTests(unittest.TestCase):
    def test_inserts_contact_using_automatic_id_and_persists_it(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "friday.db"
            with patch.object(db, "DB_PATH", database_path):
                contact_id = db.add_contact("  Alex O'Neil  ", "+91 98765 43210")

                connection = sqlite3.connect(database_path)
                try:
                    row = connection.execute(
                        "SELECT id, name, mobile_no FROM contacts_table"
                    ).fetchone()
                finally:
                    connection.close()

        self.assertEqual(contact_id, 1)
        self.assertEqual(row, (1, "Alex O'Neil", "+91 98765 43210"))

    def test_script_prompts_for_and_adds_a_contact(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "friday.db"
            with (
                patch.object(db, "DB_PATH", database_path),
                patch("builtins.input", side_effect=["Taylor", "9876543210"]),
                patch("builtins.print") as print_output,
            ):
                db.main()

            connection = sqlite3.connect(database_path)
            try:
                row = connection.execute(
                    "SELECT name, mobile_no FROM contacts_table"
                ).fetchone()
            finally:
                connection.close()

        self.assertEqual(row, ("Taylor", "9876543210"))
        print_output.assert_called_once()

    def test_rejects_missing_name_or_phone_number(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(db, "DB_PATH", Path(directory) / "friday.db"):
                with self.assertRaisesRegex(ValueError, "name"):
                    db.add_contact(" ", "9876543210")
                with self.assertRaisesRegex(ValueError, "phone number"):
                    db.add_contact("Alex", "")


if __name__ == "__main__":
    unittest.main()
