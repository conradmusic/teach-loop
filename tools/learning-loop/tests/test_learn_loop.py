import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import learn_loop as L


class LoopTest(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.f = self.d / "list.md"
        self.f.write_text("# list\n", encoding="utf-8")
        self.t = self.d / "tests"
        self.t.mkdir()

    def add(self, cat, src="teacher", date="2026-01-02"):
        return L.main(["--tests", str(self.t), "add", str(self.f), "--source", src,
                       "--quote", "q", "--problem", "p", "--category", cat, "--date", date])

    def status(self):
        return L.main(["--tests", str(self.t), "status", str(self.f)])

    def test_first_time_only_watched(self):
        self.assertEqual(self.add("heading-sentence"), 0)
        self.assertEqual(self.status(), 0)

    def test_second_time_proposes_check(self):
        self.add("heading-sentence")
        self.assertEqual(self.add("heading-sentence", "found"), 3)
        self.assertEqual(self.status(), 3)

    def test_rejected_and_accepted_do_not_count(self):
        self.add("x", "rejected")
        self.assertEqual(self.add("x", "accepted"), 0)

    def test_promotion_without_test_is_broken(self):
        self.add("a"); self.add("a")
        self.f.write_text(self.f.read_text() + "- 2026-01-03 | PROMOTED | #a | check=check_a\n")
        self.assertEqual(self.status(), 4)

    def test_promotion_with_test_is_checked(self):
        self.add("a"); self.add("a")
        self.f.write_text(self.f.read_text() + "- 2026-01-03 | PROMOTED | #a | check=check_a\n")
        (self.t / "test_a.py").write_text("def test_check_a(): pass\n")
        self.assertEqual(self.status(), 0)

    def test_promote_refused_without_test_then_accepted(self):
        self.add("a"); self.add("a")
        args = ["--tests", str(self.t), "promote", str(self.f), "--category", "a", "--check", "check_a"]
        self.assertEqual(L.main(args), 4)
        self.assertNotIn("PROMOTED", self.f.read_text())
        (self.t / "test_a.py").write_text("def test_check_a(): pass\n")
        self.assertEqual(L.main(args), 0)
        self.assertEqual(self.status(), 0)

    def test_digest_quote_has_no_double_quotes(self):
        import io, contextlib
        self.add("w")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            L.main(["--tests", str(self.t), "digest", str(self.f), "--for", "author"])
        self.assertIn('last: "q"', out.getvalue())

    def test_bad_input_exit_2(self):
        self.assertEqual(self.add("bad cat"), 2)
        self.assertEqual(self.add("ok", src="nobody"), 2)

    def test_digest_lists_rejected_for_reviewer_only(self):
        self.add("r", "rejected")
        import io, contextlib
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            L.main(["--tests", str(self.t), "digest", str(self.f), "--for", "reviewer"])
        self.assertIn("do not repeat", out.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            L.main(["--tests", str(self.t), "digest", str(self.f), "--for", "author"])
        self.assertNotIn("do not repeat", out.getvalue())


if __name__ == "__main__":
    unittest.main()
