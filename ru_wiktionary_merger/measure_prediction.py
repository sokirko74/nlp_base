"""
The quality of the morphological prediction of aot on the word forms of Wiktionary that aot does not have: a random
sample (`--sample`, 100) of the forms of `result/wiktionary.slf` that are not forms of a lemma of aot is lemmatized by
TestLem with the dictionary of aot (the forms are predicted) and with the dictionary of Wiktionary (the answer, the
binary dictionary of `measure_agreement.py` in `tmp/agreement/bin`). A reading is a lemma, a part of speech and the
grammems of a form, normalized as in `measure_agreement.py`. A form is
- `exact`: a predicted reading is a reading of Wiktionary (the lemma, the part of speech and the grammems);
- `lemma`: a predicted reading has the lemma and the part of speech of a reading of Wiktionary, the grammems differ;
- `pos`: only the part of speech is right;
- `wrong`: no predicted reading has the part of speech;
- `none`: no prediction.
The report `result/prediction_sample.tsv`: the form, the class, the readings of Wiktionary, the predicted readings.

With `--gold agreement/prediction_gold.tsv` the forms are the most frequent forms of Flibusta that aot does not have,
annotated by hand (`skip`: a fragment of a word broken by a soft hyphen, `о'кей`): a gold reading is `LEMMA POS
grammems`, the grammems are required (a predicted reading may have more: the case of an indeclinable word is not
required), several readings are separated by ` | `.
"""
import argparse
import json
import os
import random
import re
from collections import Counter

from measure_agreement import build_wiki_dictionary, lemmatize, patronymic_lemmas

FORM = re.compile(r"^[а-яё]+(-[а-яё]+)*$")


def aot_forms(morphs_path):
    data = json.load(open(morphs_path))
    result = set()
    for lemma in data["lemmas"]:
        endings = data["flexia_models"][lemma["f"]]["endings"]
        stem = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
        result.update((e.get("prefix", "") + stem + e["flexia"]).replace("Ё", "Е") for e in endings)
    return result


def wiktionary_forms(slf_path):
    result = set()
    for line in open(slf_path):
        if line.startswith(("//", "$", "=")) or not line.strip():
            continue
        form = line.split(" ")[0].lower()
        if FORM.match(form):
            result.add(form)
    return result


def show(readings):
    return " | ".join(sorted(f"{lemma} {pos} {','.join(sorted(g))}" for lemma, pos, g in readings))


def gold_main():
    rows = [line.rstrip("\n").split("\t") for line in list(open(args.gold))[1:]]
    rows = [r for r in rows if r[2] != "skip"]
    work = os.path.abspath(args.work)
    os.makedirs(work, exist_ok=True)
    forms_path = os.path.join(work, "prediction_gold.txt")
    with open(forms_path, "w") as outp:
        outp.write("\n".join(r[0] for r in rows) + "\n")
    patronymics = patronymic_lemmas(args.aot_morphs, args.gramtab)
    aot = lemmatize(forms_path, os.path.join(work, "prediction_gold.lem"), None, patronymics)
    counts, report = Counter(), []
    for form, freq, gold, comment in (r + [""] * (4 - len(r)) for r in rows):
        predicted, found = aot.get(form, (set(), False))
        answers = []
        for reading in gold.split(" | "):
            lemma, pos, *rest = reading.split(" ")
            answers.append((lemma, pos, set(rest[0].split(",")) if rest else set()))
        if not predicted:
            kind = "none"
        elif any(l == gl and p == gp and gg <= g for l, p, g in predicted for gl, gp, gg in answers):
            kind = "exact"
        elif any(l == gl and p == gp for l, p, _ in predicted for gl, gp, _ in answers):
            kind = "lemma"
        elif any(p == gp for _, p, _ in predicted for _, gp, _ in answers):
            kind = "pos"
        else:
            kind = "wrong"
        if found:
            kind += " (found)"
        counts[kind] += 1
        report.append((form, freq, kind, gold, show(predicted)))
    with open(args.report, "w") as outp:
        outp.write("form\tfreq\tclass\tgold\tpredicted\n")
        for row in report:
            outp.write("\t".join(row) + "\n")
    print(f"{len(rows)} annotated forms:")
    for kind, n in counts.most_common():
        print(f"  {kind}\t{n}")


def main():
    known = aot_forms(args.aot_morphs)
    candidates = sorted(f for f in wiktionary_forms(args.slf) if f.upper().replace("Ё", "Е") not in known)
    random.seed(args.seed)
    sample = random.sample(candidates, args.sample)
    work = os.path.abspath(args.work)
    os.makedirs(work, exist_ok=True)
    forms_path = os.path.join(work, "prediction_forms.txt")
    with open(forms_path, "w") as outp:
        outp.write("\n".join(sample) + "\n")
    wiki_folder = os.path.join(work, "bin")
    if args.rebuild or not os.path.exists(os.path.join(wiki_folder, "morph.bases")):
        wiki_folder = build_wiki_dictionary(work)
    patronymics = patronymic_lemmas(args.aot_morphs, args.gramtab)
    aot = lemmatize(forms_path, os.path.join(work, "prediction_aot.lem"), None, patronymics)
    wiki = lemmatize(forms_path, os.path.join(work, "prediction_wiki.lem"), wiki_folder)
    counts, rows = Counter(), []
    for form in sample:
        predicted, found = aot.get(form, (set(), False))
        answer, _ = wiki.get(form, (set(), False))
        if not predicted:
            kind = "none"
        elif predicted & answer:
            kind = "exact"
        elif {(l, p) for l, p, _ in predicted} & {(l, p) for l, p, _ in answer}:
            kind = "lemma"
        elif {p for _, p, _ in predicted} & {p for _, p, _ in answer}:
            kind = "pos"
        else:
            kind = "wrong"
        if found:
            kind += " (found)"
        counts[kind] += 1
        rows.append((form, kind, show(answer), show(predicted), str(len({(l, p) for l, p, _ in predicted}))))
    with open(args.report, "w") as outp:
        outp.write("form\tclass\twiktionary\tpredicted\tpredicted lemmas\n")
        for row in sorted(rows, key=lambda r: (r[1], r[0])):
            outp.write("\t".join(row) + "\n")
    print(f"{len(candidates)} forms of Wiktionary are not in aot, a sample of {len(sample)}:")
    for kind, n in counts.most_common():
        print(f"  {kind}\t{n}")
    lemmas = [int(r[4]) for r in rows if r[4] != "0"]
    print(f"  predicted lemmas per form: {sum(lemmas) / max(1, len(lemmas)):.1f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--slf", default="result/wiktionary.slf")
    parser.add_argument("--aot-morphs", default="../data/Russian/morphs.json")
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--work", default="tmp/agreement")
    parser.add_argument("--sample", type=int, default=100)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--rebuild", action="store_true", help="rebuild the binary dictionary of Wiktionary")
    parser.add_argument("--report", default="result/prediction_sample.tsv")
    parser.add_argument("--gold", help="the forms annotated by hand: agreement/prediction_gold.tsv")
    args = parser.parse_args()
    if args.gold:
        gold_main()
    else:
        main()
