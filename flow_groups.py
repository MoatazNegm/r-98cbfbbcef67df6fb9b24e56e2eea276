#!/usr/bin/env python3
"""The part of a flow engine that turns a full validator's non-critical bug list into waiting bug groups.
Only the two marked regions are yours to change (see TASK.md). Everything else is a stub."""
import os, re
import records as R
import flowdb as F

BUGS_HOLD = 3


def count(hb, key):
    """A count of a hand-back as a number; None when it is missing or not a number."""
    v = hb.get(key) or ""
    return int(v) if re.match(r"^[0-9]{1,6}\Z", v) else None


class Engine:
    def __init__(self, d, do=True):
        self.d = os.path.abspath(d)
        self.c = F.connect(self.d)
        self.do = do

    # >>> region A
    def bug_group(self, task, key, n, text):
        """One group of non-critical bugs of a task, waiting to become a bug task (bug_tasks): its text in a file, the
        group itself an event (bug_group: code the bug task's id, note n=N file=PATH), so the records keep it."""
        if not self.do:
            return
        import hashlib
        left = key.startswith("left-")
        key = re.sub(r"[^A-Za-z0-9_.-]", "-", key)
        it = (F.get(self.c, task) or {}).get("iter") or 1
        n_ = self.c.execute("SELECT COUNT(*) FROM events WHERE kind='bug_group' AND note LIKE ?",
                            ("%% task=%s %%" % task,)).fetchone()[0]
        tid = "%s-%s-%s" % (task[:36], key[:16], hashlib.sha256(("%s/%s/%d/%d" % (task, key, it, n_)).encode()).hexdigest()[:4])
        if any(y["text_key"] == key and y["iter"] == it for y in self.bug_groups(task)):
            return                                        # this pass's group is in already
        w = os.path.join(self.d, "flow-work", "bugs")
        os.makedirs(w, exist_ok=True)
        desc = os.path.join(w, tid + ".md")
        with open(desc, "w") as fh:
            fh.write(text[:20000] + "\n")
        R.add_event(self.c, "bug_group", cd=tid, note="n=%d task=%s it=%d left=%d key=%s file=%s" % (
            int(n or 0), task, it, 1 if left else 0, key[:40], desc))

    def bug_groups(self, task=None):
        """The groups that wait: bug_group events with no bug_task or bug_dropped of the same code."""
        out = []
        ended = {r[0] for r in self.c.execute("SELECT code FROM events WHERE kind IN ('bug_task', 'bug_dropped')")}
        for cd, note in self.c.execute("SELECT code, note FROM events WHERE kind='bug_group' ORDER BY id"):
            if cd in ended:
                continue
            m = re.match(r"n=(\d+) task=(\S+) it=(\d+) left=([01]) key=(\S+) file=(.+)$", note or "")
            if m and (task is None or m.group(2) == task):
                out.append({"tid": cd, "n": int(m.group(1)), "task": m.group(2), "iter": int(m.group(3)),
                            "left": m.group(4) == "1", "text_key": m.group(5), "file": m.group(6)})
        return out

    def drop_bug_groups(self, task, why, left_only=False):
        for y in self.bug_groups(task):
            if not left_only or y["left"]:
                R.add_event(self.c, "bug_dropped", cd=y["tid"], note=why)

    def groups_file(self, x, path, n=0):
        """The full validator's non-critical groups (one per `## group NAME` section, its bugs as `- ` lines).
        n is the validator's count: a list with fewer bug lines than that keeps the faults left waiting."""
        if not self.do:
            return
        try:
            text = open(path, errors="replace").read(200000) if path else ""
        except (OSError, ValueError):
            text = ""
        first = re.search(r"(?m)^##\s+group\s+", text)          # with sections, lines before the first do not count
        listed = len(re.findall(r"(?m)^[^\S\n]*-[^\S\n]+\S", text[first.start() if first else 0:]))
        for y in self.bug_groups(x["item"]):             # an earlier pass's groups go, whatever this pass found;
            if listed >= n or not y["left"]:             # the slices' faults left only when the list covers them
                R.add_event(self.c, "bug_dropped", cd=y["tid"], note="a newer full validation replaces them")
        if listed < n:
            R.add_event(self.c, "groups_short", cd=x["item"], note="noncritical=%d listed=%d" % (n, listed))
        parts = re.split(r"(?m)^##\s+group\s+", text)
        for k, part in enumerate(parts[1:], 1):
            name = part.splitlines()[0].strip() if part.strip() else "group%d" % k
            n = len(re.findall(r"(?m)^\s*-\s+\S", part))
            self.bug_group(x["item"], "g%d-%s" % (k, name), n, "Non-critical bugs found by the full validation of task %s, "
                           "group %s:\n\n## %s" % (x["item"], name, part.strip()))
        if len(parts) == 1 and text.strip():             # not in groups: one bug task for the whole file
            self.bug_group(x["item"], "g1-all", len(re.findall(r"(?m)^\s*-\s+\S", text)) or BUGS_HOLD,
                           "Non-critical bugs found by the full validation of task %s:\n\n%s" % (x["item"], text.strip()))

    # <<< region A

    def full_validation_done(self, x, hb):
        """hb: the fields of the full validator's hand-back line, every value a string."""
        f = x["facts"]
        if x:
            if hb:
                crit, non = int(hb.get("critical") or 0), int(hb.get("noncritical") or 0)
                if crit == 0 and non <= 10:
                    # >>> region B
                    f["groups"] = hb.get("groups")
                    self.groups_file(x, f["groups"], non)
                    # <<< region B
                    return True
                return False
