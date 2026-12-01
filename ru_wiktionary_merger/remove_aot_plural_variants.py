"""
Removes the variant plural forms of aot that Wiktionary does not give and the corpus does not support
(`видеомонтажов` next to `видеомонтажей`, `велокресл`, `бугульм`).

The decisions are the rows `remove` of `plural_variants_only_aot.tsv`: 120 nouns with one aot paradigm whose plural
has forms that are not in Wiktionary; the corpus is the ddc server on migalka since 2026-11-29, the lowercase frequency
of these forms that are not forms of other words. Removed: corpus 0 (14) and 1-10 uses whose contexts show other words
(`Москв.` and `Лапт.` are abbreviations, `Сердцев` a surname, `Дубен` another town). Kept: the forms of the contexts
(`военных спецев`, `все поедут в пионерлагери`, `из Коломн и Калуг`) and the frequent ones (`иг`, `свеч`, `князи`,
`костьми`, `адресы`); Wiktionary lacks them.

If Wiktionary has another form for the gramcode, the form is replaced (`видеомонтажов` -> `видеомонтажей`, the stress
of the removed form is on the same vowel); otherwise the gramcode is left without a form, as in Wiktionary, whose index
marks the genitive plural as difficult (`ж 1a÷` of `Вязьма`, Zaliznyak's `затрудн.`), and the report says so.

The result should be saved by `slf_convert --to-mrd` with an empty slf file.
"""
import argparse
import json
from collections import Counter

CELL = {"nom", "gen", "dat", "acc", "ins", "prp", "sg", "pl"}


def main():
    data = json.load(open(args.input))
    codes = json.load(open(args.gramtab))["gramcodes"]
    decisions = {}
    for line in open(args.decisions):
        parts = line.rstrip("\n").split("\t")
        if not line.startswith(("#", "lemma\t")) and parts[3] == "remove":
            decisions[parts[0]] = set(parts[1].upper().split())

    def cell(gramcode: str) -> frozenset:
        return frozenset(codes[gramcode[:2]]["g"]) & CELL

    wiki = json.load(open(args.wiki))
    wiki_forms = {}
    paradigms = Counter(lemma["l"] for lemma in wiki["lemmas"] if lemma["l"] in decisions)
    for lemma in wiki["lemmas"]:
        # `Бабушкин`: the town and the surname, the forms of the surname are not taken
        if paradigms[lemma["l"]] == 1:
            endings = wiki["flexia_models"][lemma["f"]]["endings"]
            base = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
            for e in endings:
                wiki_forms.setdefault((lemma["l"], cell(e["gramcode"])), set()).add(base + e["flexia"])
    flexia, accents = data["flexia_models"], data["accent_models"]
    counts = Counter()
    report = []
    for word, removed in sorted(decisions.items()):
        targets = [lemma for lemma in data["lemmas"] if lemma["l"] == word and "n" not in lemma
                   and codes[flexia[lemma["f"]]["endings"][0]["gramcode"][:2]]["p"] == "N"]
        if len(targets) != 1:
            counts[f"{len(targets)} nouns"] += 1
            continue
        lemma = targets[0]
        endings = flexia[lemma["f"]]["endings"]
        base = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
        pairs = list(zip(endings, accents[lemma["a"]]))
        kept = []
        for e, a in pairs:
            if base + e["flexia"] not in removed:
                kept.append((e, a))
                continue
            others = [f for f in wiki_forms.get((word, cell(e["gramcode"])), ()) if f.startswith(base) and f not in removed]
            if len(others) == 1 and not any(k["gramcode"] == e["gramcode"] for k, _ in pairs
                                            if base + k["flexia"] not in removed):
                kept.append((dict(e, flexia=others[0][len(base):]), a))
                counts["forms replaced"] += 1
        left = {e["gramcode"] for e, _ in kept}
        empty = sorted({",".join(codes[e["gramcode"][:2]]["g"]) for e, _ in pairs if e["gramcode"] not in left})
        counts["forms"] += len(pairs) - len(kept)
        model = {"endings": [e for e, _ in kept]}
        if model in flexia:
            lemma["f"] = flexia.index(model)
        else:
            lemma["f"] = len(flexia)
            flexia.append(model)
        accent_model = [a for _, a in kept]
        if accent_model in accents:
            lemma["a"] = accents.index(accent_model)
        else:
            lemma["a"] = len(accents)
            accents.append(accent_model)
        counts["nouns"] += 1
        counts["nouns with a gramcode left without a form"] += bool(empty)
        report.append((word, " ".join(sorted(removed)), " ".join(empty)))
    with open(args.output, "w") as outp:
        json.dump(data, outp, ensure_ascii=False)
    with open(args.report, "w") as outp:
        outp.write("lemma\tremoved\tgramcodes without a form\n")
        for row in report:
            outp.write("\t".join(row) + "\n")
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--decisions", default="plural_variants_only_aot.tsv")
    parser.add_argument("--wiki", default="result/mrd/morphs.json")
    parser.add_argument("--report", default="result/plural_variants_removed.tsv")
    args = parser.parse_args()
    main()
