"""
Restores the comparatives of aot that `prune_aot_comparatives.py` removed with "no form in Flibusta" while the corpus
of the ddc server was the Flibusta books with >= 14 ratings (3.3e9 tokens) and that the full corpus has
(`безводнее`, `автоматичнее`, `барочнее`, `агитационнее`).

The old paradigms are taken from the dictionary before the removal (`git show 34ea8df^:data/Russian/morphs.json`,
`--old`). The corpus is the ddc server on migalka since 2026-11-29: Flibusta with >= 3 ratings, the books of Russian
writers with a Wikipedia article, Wikipedia; the frequency of the comparative forms without `по-` that are not forms
of other words of aot (`--freq`, the lowercase counts of `ddc_freq_lower.py`). The user decided to restore all the
adjectives whose comparative the corpus has (`restored_comparatives.tsv`: 354 with >= 5 uses, 836 with 1-4); the
voices: aot and the corpus, Wiktionary gives no comparative for them. All comparative forms of the old paradigm come
back with their gramcodes and stress, also those with `по-` (`побезводнее`).

The result should be saved by `slf_convert --to-mrd` with an empty slf file.
"""
import argparse
import json
from collections import Counter


def main():
    data = json.load(open(args.input))
    old = json.load(open(args.old))
    codes = json.load(open(args.gramtab))["gramcodes"]
    freq = {}
    for line in open(args.freq):
        word, count = line.rstrip("\n").split("\t")
        freq[word] = int(count)
    removed = set()
    for line in open(args.removed):
        if not line.startswith("lemma\t"):
            removed.add(line.split("\t")[0])

    def is_comparative(gramcode: str) -> bool:
        value = codes[gramcode[:2]]
        return value["p"] == "A" and "compar" in value["g"]

    def forms(dictionary, lemma):
        endings = dictionary["flexia_models"][lemma["f"]]["endings"]
        base = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
        return base, [(e, a) for e, a in zip(endings, dictionary["accent_models"][lemma["a"]])]

    def is_adjective(dictionary, lemma) -> bool:
        return codes[dictionary["flexia_models"][lemma["f"]]["endings"][0]["gramcode"][:2]]["p"] == "A"

    all_forms = set()
    for lemma in data["lemmas"]:
        base, pairs = forms(data, lemma)
        for e, _ in pairs:
            all_forms.add((e.get("prefix", "") + base + e["flexia"]).lower())
    old_by_word = {}
    for lemma in old["lemmas"]:
        if lemma["l"] in removed and "n" not in lemma and is_adjective(old, lemma):
            old_by_word.setdefault(lemma["l"], []).append(lemma)
    flexia, accents = data["flexia_models"], data["accent_models"]
    counts = Counter()
    report = []
    for word, old_lemmas in sorted(old_by_word.items()):
        if len(old_lemmas) != 1:
            counts["several old adjectives"] += 1
            continue
        old_base, old_pairs = forms(old, old_lemmas[0])
        comparative = [(e, a) for e, a in old_pairs if is_comparative(e["gramcode"])]
        plain = [(old_base + e["flexia"]).lower() for e, _ in comparative if not e.get("prefix")]
        corpus = sum(freq.get(f, 0) for f in plain if f not in all_forms)
        if corpus == 0:
            counts["corpus 0"] += 1
            continue
        targets = [lemma for lemma in data["lemmas"] if lemma["l"] == word and "n" not in lemma
                   and is_adjective(data, lemma)]
        if len(targets) != 1:
            counts[f"{len(targets)} current adjectives"] += 1
            continue
        lemma = targets[0]
        base, pairs = forms(data, lemma)
        if any(is_comparative(e["gramcode"]) for e, _ in pairs):
            counts["has a comparative already"] += 1
            continue
        # `недороже` of `недорог|ой`: the stem is shortened to the common beginning of all forms
        all_forms = [(e, base + e["flexia"], a) for e, a in pairs] + \
            [(e, old_base + e["flexia"], a) for e, a in comparative]
        new_base = base
        for _, form, _ in all_forms:
            while not form.startswith(new_base):
                new_base = new_base[:-1]
        new_pairs = [(dict(e, flexia=form[len(new_base):]), a) for e, form, a in all_forms]
        model = {"endings": [e for e, _ in new_pairs]}
        if model in flexia:
            lemma["f"] = flexia.index(model)
        else:
            lemma["f"] = len(flexia)
            flexia.append(model)
        accent_model = [a for _, a in new_pairs]
        if accent_model in accents:
            lemma["a"] = accents.index(accent_model)
        else:
            lemma["a"] = len(accents)
            accents.append(accent_model)
        counts["adjectives"] += 1
        counts["forms"] += len(new_pairs) - len(pairs)
        counts["corpus >= 5" if corpus >= 5 else "corpus 1-4"] += 1
        report.append((word, str(corpus), " ".join(sorted(set(plain)))))
    with open(args.output, "w") as outp:
        json.dump(data, outp, ensure_ascii=False)
    with open(args.report, "w") as outp:
        outp.write("lemma\tcorpus\trestored comparative\n")
        for row in report:
            outp.write("\t".join(row) + "\n")
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--old", required=True)
    parser.add_argument("--freq", required=True)
    parser.add_argument("--removed", default="result/aot_comparatives_removed.tsv")
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--report", default="restored_comparatives.tsv")
    args = parser.parse_args()
    main()
