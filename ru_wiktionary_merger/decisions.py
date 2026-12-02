"""
The reviewed differences of aot and Wiktionary: `compare_decisions.json`, a list of objects with the keys
`lemma`, `pos`, `reason`, `differences` (as in `result/compare/pairs.tsv`), `comment`, `wiktionary_fix` (what to change
in the Wiktionary article for a `wiki_error`), `wiktionary_status` (set by hand when the article is edited).
"""
import json
import os
from typing import Dict, List

COLUMNS = ["lemma", "pos", "reason", "differences", "comment", "wiktionary_fix", "wiktionary_status"]
DECISIONS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "compare_decisions.json")


def read_decisions(path: str = DECISIONS_PATH) -> List[Dict[str, str]]:
    with open(path) as inp:
        rows = json.load(inp)
    for row in rows:
        for column in COLUMNS:
            row.setdefault(column, "")
    return rows


def write_decisions(rows: List[Dict[str, str]], path: str = DECISIONS_PATH) -> None:
    with open(path, "w") as outp:
        json.dump([{c: row.get(c, "") for c in COLUMNS} for row in rows], outp, ensure_ascii=False, indent=4)
        outp.write("\n")


def add_decision(path: str = DECISIONS_PATH, **row) -> None:
    rows = read_decisions(path)
    rows.append(row)
    write_decisions(rows, path)
