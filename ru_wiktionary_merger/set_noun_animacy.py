"""
Changes the animacy of the nouns whose animacy in aot is not confirmed by Wiktionary and the corpus.

The decisions are in `noun_animacy.tsv` (`anim` or `inanim`): the nouns whose accusative plural differs in aot and
Wiktionary as the animacy (`буйволы` / `буйволов`). The corpus test is the accusative after `на / про / через / за`:
the form of the nominative plural is inanimate (`на фотки`), that of the genitive plural is animate (`охота на
буйволов`); the contexts were read (`на риелтора` is the singular, `на пупочек` is of `пупочек`).

For a noun the accusative plural takes the form of the genitive plural (anim) or of the nominative plural (inanim);
the accusative singular of a masculine noun that equals the nominative or the genitive singular does the same
(`буйвола`). The stress is that of the source form. The type grammems of the lemma get `anim` or `inanim`
(aot has `фотка` with `inanim` and the accusative `фоток`).

The result should be saved by `slf_convert --to-mrd` with an empty slf file.
"""
import argparse
import json
from collections import Counter


def main():
    data = json.load(open(args.input))
    codes = json.load(open(args.gramtab))["gramcodes"]
    decisions = {}
    for line in open(args.decisions):
        parts = line.rstrip("\n").split("\t")
        if not line.startswith(("#", "lemma\t")) and parts[1] in ("anim", "inanim"):
            decisions[parts[0]] = parts[1]

    def grammems(gramcode: str) -> set:
        return set(codes[gramcode[:2]]["g"])

    by_grammems = {}
    for code, value in codes.items():
        by_grammems.setdefault((value["p"], frozenset(value["g"])), code)

    flexia, accents = data["flexia_models"], data["accent_models"]
    counts = Counter()
    report = []
    for word, animacy in sorted(decisions.items()):
        targets = [lemma for lemma in data["lemmas"] if lemma["l"] == word and "n" not in lemma
                   and codes[flexia[lemma["f"]]["endings"][0]["gramcode"][:2]]["p"] == "N"]
        if len(targets) != 1:
            counts[f"{len(targets)} nouns"] += 1
            continue
        lemma = targets[0]
        endings = flexia[lemma["f"]]["endings"]
        accent = accents[lemma["a"]]
        base = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]

        def find(case: str, number: str):
            for e, a in zip(endings, accent):
                g = grammems(e["gramcode"])
                if case in g and number in g and "2" not in g:
                    return e["flexia"], a
            return None

        source = "gen" if animacy == "anim" else "nom"
        new_endings, new_accent, changed = [], [], []
        for e, a in zip(endings, accent):
            g = grammems(e["gramcode"])
            e = dict(e)
            if "acc" in g and "2" not in g and len(e["gramcode"]) == 2:
                number = "pl" if "pl" in g else "sg"
                same = find(source, number)
                other = find("nom" if source == "gen" else "gen", number)
                if same is None:
                    continue_change = False
                else:
                    continue_change = number == "pl" or (
                        "mas" in g and other is not None and e["flexia"] in (same[0], other[0]))
                if continue_change and e["flexia"] != same[0]:
                    changed.append(f"{base + e['flexia']} -> {base + same[0]}")
                    e["flexia"], a = same
            new_endings.append(e)
            new_accent.append(a)
        model = {"endings": new_endings}
        if model in flexia:
            lemma["f"] = flexia.index(model)
        else:
            lemma["f"] = len(flexia)
            flexia.append(model)
        if new_accent in accents:
            lemma["a"] = accents.index(new_accent)
        else:
            lemma["a"] = len(accents)
            accents.append(new_accent)
        if lemma.get("t"):
            value = codes[lemma["t"]]
            g = (set(value["g"]) - {"anim", "inanim"}) | {animacy}
            code = by_grammems.get((value["p"], frozenset(g)))
            if code is None:
                counts["no type gramcode"] += 1
            elif code != lemma["t"]:
                lemma["t"] = code
                changed.append(f"type {animacy}")
        counts[animacy] += 1
        report.append((word, animacy, ", ".join(changed)))
    with open(args.output, "w") as outp:
        json.dump(data, outp, ensure_ascii=False)
    with open(args.report, "w") as outp:
        outp.write("lemma\tanimacy\tchanges\n")
        for row in report:
            outp.write("\t".join(row) + "\n")
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--decisions", default="noun_animacy.tsv")
    parser.add_argument("--report", default="result/noun_animacy_changed.tsv")
    args = parser.parse_args()
    main()
