"""
The prediction of aot on the annotated frequent forms of Flibusta that aot lacks (`agreement/prediction_gold.tsv`), in
a context: two words to the left and two to the right of a random sentence of the corpus (ddc on migalka:17000; the
form is taken as it is written more often: `Дамблдор`, `орков`). The contexts are kept in
`agreement/prediction_contexts.tsv` (`--fetch` gets them again). The form is analyzed
- without postmorphology: TestLem (the lemmatizer with the prediction, the capital letter of the form is kept);
- with postmorphology: TestMapost on the context (the rules of Mapost: names, the rare homonyms, ...).
A reading is a lemma, a part of speech and a set of grammems (as in `measure_agreement.py`); it is right if a gold
reading has its lemma and part of speech and all gold grammems are in it. Precision: the right pairs (lemma, part of
speech) among all pairs (Mapost splits an indeclinable word into a reading for each case); recall: the forms with a
right reading; F1. The report is `result/prediction_context.tsv`.
"""
import argparse
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request

from measure_agreement import BUILD, DROPPED_GRAMMEMS, KEPT_TYPE_GRAMMEMS, lemmatize, patronymic_lemmas

DDC = "http://migalka:17000/run_query"
RML = os.environ.get("RML", os.path.expanduser("~/proj/RML"))
WORD = re.compile(r"[А-Яа-яЁё]")


def ddc(query, **kw):
    data = urllib.parse.urlencode(dict(query=query, timeout=120, **kw)).encode()
    return urllib.request.urlopen(DDC, data, timeout=300).read().decode("utf-8", "replace")


def count(query):
    try:
        return json.loads(ddc(f"count({query})", format="json"))["counts_"][0][0]
    except Exception:
        return 0


def two_words_around(context: str):
    """`... a b &&form&& c d ...` -> `a b form c d`: two word tokens on each side, punctuation between them is kept"""
    tokens = context.split(" ")
    target = next((i for i, t in enumerate(tokens) if "&&" in t), None)
    if target is None:
        return None
    left, words = target, 0
    while left > 0 and words < 2:
        left -= 1
        words += bool(WORD.search(tokens[left]))
    right, words = target, 0
    while right < len(tokens) - 1 and words < 2:
        right += 1
        words += bool(WORD.search(tokens[right]))
    if sum(bool(WORD.search(t)) for t in tokens[left:target]) < 2 or \
            sum(bool(WORD.search(t)) for t in tokens[target + 1:right + 1]) < 2:
        return None
    return " ".join(tokens[left:right + 1]).replace("&&", "")


def fetch_context(form: str):
    variants = sorted({form, form[0].upper() + form[1:]}, key=lambda v: -count(f"@{v}"))
    for variant in variants:
        raw = ddc(f"@{variant} #random", format="text", start=0, limit=40)
        for line in raw.split("\n"):
            if "###" not in line:
                continue
            context = re.sub(r"\s+", " ", line.split("###")[-1]).strip()
            if "­" in context or "’" in context or "'" in context:
                continue
            snippet = two_words_around(context)
            if snippet:
                return variant, snippet
    return form, None


def parse_mapost(path: str, word: str):
    """the readings of the first token `word` of a TestMapost output: `Дамблдор 10 8 RLE Aa  - ДАМБЛДОР * но, С мр,им,ед,`"""
    readings, seen = set(), False
    for line in open(path):
        if not line.strip():
            continue
        homonym = line.startswith("  ")
        fields = line.split()
        if not homonym and seen:
            break
        if fields[0] != word:
            continue
        seen = True
        sign = next((i for i, f in enumerate(fields) if f in ("+", "-", "?")), None)
        if sign is None:
            continue
        rest = fields[sign + 1:]
        lemma, i, kept_type = rest[0], 1, set()
        if len(rest) > 2 and rest[1] == "*":
            kept_type = {g for g in rest[2].split(",") if g in KEPT_TYPE_GRAMMEMS}
            i = 3
        pos = None
        for token in rest[i:]:
            if "," in token:
                grammems = set(token.strip(",").split(",")) - DROPPED_GRAMMEMS
                readings.add((lemma.replace("Ё", "Е"), pos, frozenset(grammems | kept_type)))
                pos = None
            else:
                if pos is not None:
                    readings.add((lemma.replace("Ё", "Е"), pos, frozenset(kept_type)))
                pos = token
        if pos is not None:
            readings.add((lemma.replace("Ё", "Е"), pos, frozenset(kept_type)))
    return readings


def gold_readings(gold: str):
    result = []
    for reading in gold.split(" | "):
        lemma, pos, *rest = reading.split(" ")
        result.append((lemma, pos, set(rest[0].split(",")) if rest else set()))
    return result


def score(readings, gold):
    """
    the units of precision are the pairs (lemma, part of speech): Mapost splits an indeclinable word into a reading
    for each case (`дроу`: 24 readings), a pair is right if one of its readings fits a gold reading
    """
    pairs = {(r[0], r[1]) for r in readings}
    right = {(r[0], r[1]) for r in readings if any(r[0] == l and r[1] == p and g <= r[2] for l, p, g in gold)}
    return len(right), len(pairs), bool(right)


def main():
    rows = [line.rstrip("\n").split("\t") for line in list(open(args.gold))[1:]]
    rows = [r for r in rows if r[2] != "skip"]
    contexts = {}
    if os.path.exists(args.contexts) and not args.fetch:
        for line in list(open(args.contexts))[1:]:
            form, variant, snippet = line.rstrip("\n").split("\t")
            contexts[form] = (variant, snippet)
    for form, *_ in rows:
        if form not in contexts:
            contexts[form] = fetch_context(form)
            print(form, contexts[form])
    with open(args.contexts, "w") as outp:
        outp.write("form\tas written\tcontext\n")
        for form, *_ in rows:
            outp.write(f"{form}\t{contexts[form][0]}\t{contexts[form][1] or ''}\n")

    work = os.path.abspath(os.path.join(args.work, "context"))
    os.makedirs(work, exist_ok=True)
    for name in os.listdir(work):
        os.remove(os.path.join(work, name))
    forms_path = os.path.join(args.work, "prediction_context_forms.txt")
    with open(forms_path, "w") as outp:
        outp.write("\n".join(contexts[r[0]][0] for r in rows) + "\n")
    patronymics = patronymic_lemmas(args.aot_morphs, args.gramtab)
    lemmatized = lemmatize(forms_path, os.path.join(args.work, "prediction_context.lem"), None, patronymics)
    for k, (form, *_) in enumerate(rows):
        with open(os.path.join(work, f"{k:03d}.txt"), "w") as outp:
            outp.write((contexts[form][1] or contexts[form][0]) + "\n")
    subprocess.run([os.path.join(RML, "build/Source/synan/TestMapost/TestMapost"), "--language", "Russian",
                    "--input-file-mask", os.path.join(work, "*.txt")], check=True, capture_output=True)

    totals = {"morph": [0, 0, 0], "mapost": [0, 0, 0]}
    report = []
    for k, (form, freq, gold, *_) in enumerate(rows):
        variant = contexts[form][0]
        answers = gold_readings(gold)
        morph = lemmatized.get(variant, (set(), False))[0]
        mapost = parse_mapost(os.path.join(work, f"{k:03d}.txt.mapost"), variant)
        line = [form, contexts[form][1] or "", gold]
        for name, readings in (("morph", morph), ("mapost", mapost)):
            right, total, found = score(readings, answers)
            totals[name][0] += right
            totals[name][1] += total
            totals[name][2] += found
            line += [f"{right}/{total}", " | ".join(sorted(f"{l} {p} {','.join(sorted(g))}" for l, p, g in readings))]
        report.append(line)
    with open(args.report, "w") as outp:
        outp.write("form\tcontext\tgold\tmorph right/all\tmorph readings\tmapost right/all\tmapost readings\n")
        for line in report:
            outp.write("\t".join(line) + "\n")
    print(f"{len(rows)} forms")
    for name, (right, total, found) in totals.items():
        precision = right / max(1, total)
        recall = found / len(rows)
        f1 = 2 * precision * recall / max(1e-9, precision + recall)
        print(f"  {name}: precision {precision:.2f} ({right}/{total}), recall {recall:.2f} ({found}/{len(rows)}), F1 {f1:.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", default="agreement/prediction_gold.tsv")
    parser.add_argument("--contexts", default="agreement/prediction_contexts.tsv")
    parser.add_argument("--fetch", action="store_true", help="get the contexts from the corpus again")
    parser.add_argument("--aot-morphs", default="../data/Russian/morphs.json")
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--work", default="tmp/agreement")
    parser.add_argument("--report", default="result/prediction_context.tsv")
    args = parser.parse_args()
    main()
