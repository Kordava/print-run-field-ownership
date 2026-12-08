"""Verify print-run-field-ownership through its installed CLI."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path



def command(*args, expected=0, input=None, cwd=None):
    """Run the installed command and require the expected exit status."""
    result = subprocess.run(["print-run-field-ownership", *args], input=input, text=True, cwd=cwd,
                            capture_output=True, timeout=12)
    if result.returncode != expected:
        raise AssertionError(f"status {result.returncode}: {result.stderr}")
    return result


class CommandTests(unittest.TestCase):
    """Exercise the external command and its resulting state."""


    def test_independent_updates(self):
        """Replay a counter batch after approval and preserve the operator's field."""
        with tempfile.TemporaryDirectory() as work:
            db = Path(work) / "runs.sqlite"
            packet = Path(work) / "counts.json"
            command("init", db)
            packet.write_text('[{"job":"cards","sheets":80}]')
            command("receive", db, str(packet))
            self.assertEqual(json.loads(command("show", db).stdout),
                             [{"job": "cards", "sheets": 80, "accepted": False}])
            command("accept", db, "cards")
            packet.write_text('[{"job":"cards","sheets":100,"accepted":false}]')
            for _ in range(2):
                command("receive", db, str(packet))
                self.assertEqual(json.loads(command("show", db).stdout),
                                 [{"job": "cards", "sheets": 100, "accepted": True}])
        print("80 → 100 sheets; the operator’s acceptance survives replay.")


if __name__ == "__main__":
    unittest.main()
