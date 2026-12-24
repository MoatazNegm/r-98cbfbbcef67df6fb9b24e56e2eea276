"""A list shorter than the count must not lose faults. Run: python3 test/test_short_list.py"""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import flow_groups as G


class ShortList(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.e = G.Engine(self.d)
        self.e.bug_group("t1", "left-s1-r1", 3, "faults left")
        self.e.bug_group("t1", "g1-old", 1, "earlier full validation")
        self.e.bug_group("t2", "left-s1-r1", 2, "another task")

    def done(self, count, text=None, path=None, engine=None):
        if text is not None:
            path = os.path.join(self.d, "groups.md")
            with open(path, "w") as fh:
                fh.write(text)
        hb = {"critical": "0", "noncritical": str(count)}
        if path is not None:
            hb["groups"] = path
        self.assertTrue((engine or self.e).full_validation_done({"item": "t1", "facts": {}}, hb))

    def groups(self, task="t1"):
        return sorted((g["n"], g["left"]) for g in self.e.bug_groups(task))

    def events(self, kind):
        return list(self.e.c.execute("SELECT code, note FROM events WHERE kind=?", (kind,)))

    def short(self, listed, count=3):
        self.assertEqual(self.events("groups_short"), [("t1", "noncritical=%d listed=%d" % (count, listed))])
        self.assertEqual(self.groups("t2"), [(2, True)])

    def test_short_list_keeps_left_groups(self):
        self.done(3, "- a\n")
        self.assertEqual(self.groups(), [(1, False), (3, True)])
        self.short(1)

    def test_no_file_none_missing_or_empty(self):
        for path in (None, "", "none", os.path.join(self.d, "absent.md"), self.d):
            self.setUp()
            self.done(3, path=path)
            self.assertEqual(self.groups(), [(3, True)], path)
            self.short(0)
        self.setUp()
        self.done(3, "")
        self.assertEqual(self.groups(), [(3, True)])
        self.short(0)

    def test_lines_before_the_first_section_do_not_count(self):
        self.done(3, "- intro\n- intro\n## group a\n- a\n## group b\n- b\n")
        self.assertEqual(self.groups(), [(1, False), (1, False), (3, True)])
        self.short(2)

    def test_empty_bullet_is_no_bug_line(self):
        self.done(2, "- a\n- \nend\n")
        self.assertEqual([g for g in self.groups() if g[1]], [(3, True)])
        self.short(1, 2)

    def test_text_without_bug_lines(self):
        self.done(1, "see the log\n")
        self.assertEqual(self.groups(), [(3, False), (3, True)])      # the list group keeps its count of 3
        self.short(0, 1)

    def test_long_enough_list_drops_all(self):
        for text in ("- a\n- b\n- c\n", "## group x\n- a\n- b\n- c\n- d\n"):
            self.setUp()
            self.done(3, text)
            self.assertEqual([g[1] for g in self.groups()], [False])
            self.assertEqual(self.events("groups_short"), [])
            self.assertEqual(self.groups("t2"), [(2, True)])

    def test_zero_count_drops_all(self):
        for path in (None, "none", os.path.join(self.d, "absent.md")):
            self.setUp()
            self.done(0, path=path)
            self.assertEqual(self.groups(), [])
            self.assertEqual(self.events("groups_short"), [])

    def test_do_false_records_nothing(self):
        before = self.e.c.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        self.done(3, "- a\n", engine=G.Engine(self.d, do=False))
        self.assertEqual(self.e.c.execute("SELECT COUNT(*) FROM events").fetchone()[0], before)


if __name__ == "__main__":
    unittest.main()
