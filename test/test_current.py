"""Behaviour that works today and must keep working. Run: python3 test/test_current.py"""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import flow_groups as G
import records as R


class Current(unittest.TestCase):
    def test_full_list_replaces_waiting_groups(self):
        d = tempfile.mkdtemp()
        e = G.Engine(d)
        e.bug_group("t1", "left-s1-r1", 2, "faults left")
        path = os.path.join(d, "groups.md")
        open(path, "w").write("## group parser\n- a\n- b\n## group screen\n- c\n")
        self.assertTrue(e.full_validation_done({"item": "t1", "facts": {}},
                        {"critical": "0", "noncritical": "3", "groups": path}))
        self.assertEqual(sorted((g["n"], g["left"]) for g in e.bug_groups("t1")), [(1, False), (2, False)])

    def test_no_faults_drops_everything(self):
        d = tempfile.mkdtemp()
        e = G.Engine(d)
        e.bug_group("t1", "left-s1-r1", 2, "faults left")
        e.full_validation_done({"item": "t1", "facts": {}}, {"critical": "0", "noncritical": "0", "groups": "none"})
        self.assertEqual(e.bug_groups("t1"), [])


if __name__ == "__main__":
    unittest.main()
