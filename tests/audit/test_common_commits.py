# SPDX-License-Identifier: GPL-2.0-only
import runpy
import subprocess
import tempfile
import unittest
from pathlib import Path

ACK = runpy.run_path(str(Path(__file__).resolve().parents[2] / "tools/check-common-commits.py"))
AUTHOR = "Author <author@example.org>"
SIGN = ACK["SIGN"]
CHANGE = "Change-Id: I" + "1" * 40
SHA = "2" * 40
PICK = f"(cherry picked from commit {SHA})"


def message(kind, origin=""):
    return f"{kind}: test\n\nSigned-off-by: {AUTHOR}\n{CHANGE}\n{origin}{SIGN}\n"


class CommonCommits(unittest.TestCase):
    def test_imports(self):
        inspect = ACK["inspect"]
        self.assertEqual(inspect(message("UPSTREAM", PICK + "\n"), AUTHOR, set()), SHA)
        git = f"(cherry picked from commit {SHA} https://example.org/net.git main)\n"
        self.assertEqual(inspect(message("FROMGIT", git), AUTHOR, set()), SHA)
        for kind, origin in (("ANDROID", ""), ("BACKPORT", PICK + "\n[Adapted API]\n"),
                             ("BACKPORT: FROMGIT", git + "[Context]\n"),
                             ("FROMLIST", "Link: https://lore.kernel.org/r/abc\nBug: 123\n")):
            with self.subTest(kind=kind):
                self.assertIsNone(inspect(message(kind, origin), AUTHOR, set()))

    def test_bad_metadata(self):
        local = message("ANDROID")
        for msg in (message("tcp"), message("UPSTREAM"), message("FROMGIT", PICK + "\n"),
                    message("BACKPORT", PICK + "\n"), message("FROMLIST"),
                    local.replace(CHANGE, ""), local.replace(AUTHOR, "other"),
                    local + SIGN, local + CHANGE, local.replace(SIGN, "")):
            with self.subTest(msg=msg), self.assertRaises(ValueError):
                ACK["inspect"](msg, AUTHOR, set())
        seen = set()
        ACK["inspect"](local, AUTHOR, seen)
        with self.assertRaisesRegex(ValueError, "Change-Id"):
            ACK["inspect"](local, AUTHOR, seen)

    def test_changed_cherry_pick(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)

            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "user.name=Author", "-c", "user.email=author@example.org",
                     "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                    cwd=repo, text=True).strip()

            git("init", "-q")
            git("commit", "--allow-empty", "-qm", "base")
            base = git("rev-parse", "HEAD")
            (repo / "file").write_text("original\n")
            git("add", "file")
            git("commit", "-qm", "source")
            source = git("rev-parse", "HEAD")
            git("checkout", "-q", "--detach", base)
            for value in ("original", "modified"):
                (repo / "file").write_text(value + "\n")
                git("add", "file")
                git("commit", "--author", AUTHOR, "-qm", message("UPSTREAM", PICK.replace(SHA, source) + "\n"))
                if value == "original":
                    ACK["check"](repo, base, "HEAD", None)
                else:
                    with self.assertRaisesRegex(ValueError, "patch-id"):
                        ACK["check"](repo, "HEAD^", "HEAD", None)
