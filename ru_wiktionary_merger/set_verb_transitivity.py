"""
Changes the transitivity of the verbs (the type grammems `trans`, `intrans`) by `verb_transitivity.tsv`: the
decisions taken with the corpus tests (the passive participles, the direct object in the accusative, read in
contexts). Only the type grammems change, the paradigm stays.

The result should be saved by `slf_convert --to-mrd` with an empty slf file.
"""
import argparse
import json
from collections import Counter


def main():
    data = json.load(open(args.input))
    codes = json.load(open(args.gramtab))["gramcodes"]
    flexia = data["flexia_models"]
    by_grammems = {}
    for code, value in codes.items():
        by_grammems.setdefault((value["p"], frozenset(value["g"])), code)
    decisions = {}
    for line in open(args.decisions):
        parts = line.rstrip("\n").split("\t")
        if not line.startswith(("#", "lemma\t")) and len(parts) > 3 and parts[3] in ("trans", "intrans"):
            decisions[parts[0]] = parts[3]
    counts = Counter()
    for lemma in data["lemmas"]:
        if lemma["l"] not in decisions or "n" in lemma or not lemma.get("t"):
            continue
        if codes[flexia[lemma["f"]]["endings"][0]["gramcode"][:2]]["p"] not in ("INFINITIVE", "V"):
            continue
        value = codes[lemma["t"]]
        new = decisions[lemma["l"]]
        grammems = (set(value["g"]) - {"trans", "intrans"}) | {new}
        code = by_grammems.get((value["p"], frozenset(grammems)))
        if code is None:
            counts["no type gramcode " + lemma["l"]] += 1
        elif code != lemma["t"]:
            lemma["t"] = code
            counts[new] += 1
        else:
            counts["unchanged"] += 1
    json.dump(data, open(args.output, "w"), ensure_ascii=False)
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--decisions", default="verb_transitivity.tsv")
    args = parser.parse_args()
    main()
