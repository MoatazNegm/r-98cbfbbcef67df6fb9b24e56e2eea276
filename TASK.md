# Task: a bug list shorter than its count must not lose faults

## How it works now (flow_groups.py)
A "waiting group" is a set of non-critical faults of one task that will become a fix job later.
There are two sorts:
- **left groups** (`left=1`, key starts with `left-`): faults an earlier check of one part left open;
- **list groups** (`left=0`): made from the file of the full validator (`## group NAME` sections with one `- ` line
  per bug; a file with no section is one group).

The full validator hands back a count, `noncritical=N`, and the path of that file. When it passes,
`groups_file` drops every waiting group of the task (both sorts) and then makes list groups from the file.

## The fault
The full validator says `noncritical=3`, a left group of 3 faults is waiting, and the file lists only 1 bug.
The left group is dropped, the new group holds 1 fault, and nothing tells of the other 2.
The same loss happens when the file cannot be read at all.

## What to do
Let M be the number of bug lines (`^\s*-\s+\S`) that end up in list groups: with `## group` sections the lines of
all sections (lines before the first section do not count); with no section the lines of the whole file; 0 when
there is no file, it cannot be read or it is empty.

1. **M < N** (short list): the task's waiting **left groups stay waiting**. Record exactly one event:
   `R.add_event(self.c, "groups_short", cd=<task>, note="noncritical=N listed=M")`.
2. **M >= N** (this includes N = 0, whatever the file path is, also `none` or missing): as now, every waiting group
   is dropped, and no `groups_short` event.
3. In both cases the list groups of an **earlier** full validation (`left=0`) are dropped, and the list groups of
   this file are made as now (same keys, same texts, same counts).
4. Another task's groups are never touched. With `do=False` nothing is recorded (as now).

## Rules
- Change only the lines between `>>> region A` / `<<< region A` and `>>> region B` / `<<< region B`, and keep the
  marker lines and the indentation. Both regions are copied back into a larger file: use only `os`, `re`, `R`,
  `F`, `BUGS_HOLD` and `self` (no new imports, nothing new outside the regions). A small helper method inside
  region A is fine.
- Keep the change small.

## Success
`python3 test/test_current.py` passes, and every rule above holds (checked with further tests you do not see).
Add your own tests for the new cases.
