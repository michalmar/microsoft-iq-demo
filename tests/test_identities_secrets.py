import os
import stat
import tempfile
import unittest
from pathlib import Path

from miq_demo.identities import SecretFile


class SecretFileTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def test_refuses_to_write_a_file_git_would_track(self):
        f = SecretFile(self.dir / ".env.users", is_ignored=lambda p: False)
        f["MIQ_JANA_PASSWORD"] = "pw"
        with self.assertRaisesRegex(RuntimeError, "gitignored"):
            f.save()
        self.assertFalse((self.dir / ".env.users").exists())

    def test_saves_owner_only_and_round_trips_existing_keys(self):
        path = self.dir / ".env.users"
        path.write_text("KEEP=me\n")
        f = SecretFile(path, is_ignored=lambda p: True)
        self.assertEqual(f["KEEP"], "me")
        f["MIQ_JANA_PASSWORD"] = "p'w"
        f.save()
        self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
        self.assertEqual(dict(SecretFile(path, is_ignored=lambda p: True)), {"KEEP": "me", "MIQ_JANA_PASSWORD": "p'w"})

    def test_unchanged_store_is_not_rewritten(self):
        f = SecretFile(self.dir / ".env.apps", is_ignored=lambda p: False)
        f.save()
        self.assertFalse((self.dir / ".env.apps").exists())


if __name__ == "__main__":
    unittest.main()
