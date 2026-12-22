"""List decisions to revisit when declared evidence references change."""

import argparse
import json
import re
import sys
from pathlib import Path

MAX_BYTES = 131_072
LIMIT = 128


def label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", value):
        raise ValueError("invalid label")
    return value


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate field")
        result[key] = value
    return result


def load(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError("expected a local regular file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("file too large")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def mapping(value):
    if not isinstance(value, dict) or len(value) > LIMIT:
        raise ValueError("invalid mapping")
    for key in value:
        label(key)
    return value


def snapshot(data, fields):
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError("invalid snapshot")
    label(data["scope"])
    facts = mapping(data["facts"])
    for value in facts.values():
        if value is not None:
            label(value)
    return facts


def compare(baseline, current):
    before = snapshot(baseline, {"scope", "facts", "decisions"})
    after = snapshot(current, {"scope", "facts"})
    if baseline["scope"] != current["scope"] or after.keys() - before.keys():
        raise ValueError("different scope or undeclared facts")
    decisions = mapping(baseline["decisions"])
    if not decisions:
        raise ValueError("no decisions")

    rows = {}
    for name, needs in sorted(decisions.items()):
        if not isinstance(needs, list) or not 1 <= len(needs) <= LIMIT:
            raise ValueError("invalid dependency list")
        if any(label(key) not in before for key in needs) or len(set(needs)) != len(needs):
            raise ValueError("unknown or repeated dependency")

        # Keep changed facts visible even when another input is missing.
        missing_before = sorted(k for k in needs if before[k] is None)
        missing_now = sorted(k for k in needs if after.get(k) is None)
        changed = sorted(k for k in needs if before[k] is not None
                         and after.get(k) is not None and before[k] != after[k])
        if missing_before or missing_now:
            status = "HOLD"
        elif changed:
            status = "RECHECK"
        else:
            status = "UNCHANGED"
        rows[name] = {"status": status, "changed": changed,
                      "missing_before": missing_before, "missing_now": missing_now}
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        rows = compare(load(args.baseline), load(args.current))
    except (OSError, ValueError, RecursionError):
        parser.error("invalid comparison; check scope, labels, fields and limits")
    if args.json:
        print(json.dumps({"decisions": rows, "grants_authority": False}, sort_keys=True))
    else:
        for name, row in rows.items():
            reasons = [key + ": " + ", ".join(row[key])
                       for key in ("changed", "missing_before", "missing_now") if row[key]]
            print(f"{row['status']:10} {name}", *reasons, sep=" | ")
        print("Reference comparison only. No permission to act.")
    return int(any(row["status"] != "UNCHANGED" for row in rows.values()))


if __name__ == "__main__":
    sys.exit(main())
