# Decision Diff

![A new draft and missing photo terms put the cover photo and print review on hold. Recheck the copy. The layout reference is unchanged.](assets/cover.png)

**Does the designer need to start over?** A museum has a new draft of its
guide and can't find the photo terms. The designer is using the same
template. In this example, that's the only record the layout review used.
The print review needs all three.

## Compare the records

Run from the repository root with Python 3.13 or 3.14. No extra packages
are needed. **Expect exit code 1:** at least one review needs attention.

```sh
python3 -IB decision_diff.py examples/before.json examples/after.json
```

```text
RECHECK    copy-review | changed: text
HOLD       cover-photo | missing_now: photo-rights
UNCHANGED  layout
HOLD       print-review | changed: text | missing_now: photo-rights
Reference comparison only. No permission to act.
```

To check the first line, compare the `text` entry in
[before.json](examples/before.json) and [after.json](examples/after.json).
It changed from `draft-a` to `draft-b`. The layout row has no text dependency.
The print row shows both the new draft and the missing photo terms.

Now compare the same identifiers:

```sh
python3 -IB decision_diff.py examples/before.json examples/same.json
```

All four rows should be unchanged and the command should exit 0.

## How to read a result

The baseline lists which facts each decision used.
The second file supplies the current identifiers. It cannot
rewrite the dependencies. The script compares the identifiers, not the
files behind them. It prints names and reasons, not the values.

| Result | Rule |
| --- | --- |
| HOLD | A needed identifier was missing on either side. Other changes still appear. |
| RECHECK | Every required identifier is present and at least one changed. |
| UNCHANGED | Every required identifier is present and matches. |

**Unchanged does not mean safe to proceed.** If a file changes under an old
identifier, the script cannot see it. If a longer draft affects layout,
include `text` in the original layout dependencies. The script cannot
infer that relationship or authenticate either snapshot. The museum is a
fictional example, not a production evaluation.

## Input contract

Use JSON files of at most 128 KiB, encoded as `utf-8`. The schema requires the same
`scope` label in both files. Each `facts` map uses version labels or
`null`. Omitting a current fact marks it missing. A new fact name or a
different scope requires a new baseline. Only the baseline has a
`decisions` map, with a nonempty list of known fact names per decision.

Labels start with a letter from a to z. Use lowercase letters a to z,
digits, underscores or hyphens, up to 48 characters. Limit each map to
128 entries. Only facts named in a dependency list affect the rows.
Duplicate keys and repeated dependencies fail validation.

Add `--json` for sorted, deterministic output. Exit 1 means at least one
decision needs attention, 0 means none do, and 2 means an invalid input
or invocation. These are reporting codes, not instructions to execute.

## Run the tests

```sh
python3 -B -m unittest discover -s tests -v
```

The tests change each fact in turn and check which decisions move.
They also check that new evidence cannot fill a gap in the historical record.

## Related checks

- [Boundary Snapshot](https://github.com/regsaddler/boundary-snapshot) · Two logs agree on all twelve counts. Why does one say yes and the other no?
- [Consensus Is Not Evidence](https://github.com/regsaddler/consensus-is-not-evidence) · Independent reports? Follow five accounts of a bridge opening to find their shared source.
- [Chief of Staff Lite](https://github.com/regsaddler/chief-of-staff-lite) · Two yes votes hide a change in the approval rule. Does each role still have an independent veto? Try one yes instead.

## License

The [MIT License](LICENSE) covers the code, tests, examples, cover art and documentation.
Use of the Difference Theory name or logo does not imply endorsement.

[Report a concern](SECURITY.md) · [Difference Theory](https://differencetheory.com/)
