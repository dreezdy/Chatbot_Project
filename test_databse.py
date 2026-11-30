import tempfile
import unittest
from pathlib import Path
from src import database as db

class DatabaseTests(unittest.TestCase):
    def test_chat_lifecycle_and_owner_isolation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "chats.db")
            db.init_db(path)
            chat = db.new_chat(path, "owner1", "Python")
            self.assertTrue(db.chats_exists(path, "owner1", chat))
            self.assertFalse(db.chats_exists(path, "owner2", chat))
            db.add_message(path, "owner1", chat, "user", "Hello")
            db.add_message(path, "owner1", chat, "assistant", "Hi")
            self.assertEqual([m["content"] for m in db.messages(path, "owner1", chat)], ["Hello", "Hi"])
            self.assertEqual(db.messages(path, "owner2", chat), [])
            db.rename_chat(path, "owner1", chat, "Renamed")
            self.assertEqual(db.list_chats(path, "owner1")[0]["title"], "Renamed")
            with self.assertRaises(ValueError):
                db.add_message(path, "owner2", chat, "user", "Not allowed")
            db.delete_chat(path, "owner1", chat)
            self.assertFalse(db.chats_exists(path, "owner1", chat))

if __name__ == "__main__": 
    unittest.main()