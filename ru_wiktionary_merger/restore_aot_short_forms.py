"""
Restores the short forms of aot that `prune_aot_short_forms.py` removed with "no form in Flibusta" while the corpus of
the ddc server was the Flibusta books with >= 14 ratings (3.3e9 tokens), if the full corpus shows them as predicative
short forms (`полковник был молод, широкоплеч, бритоголов`, `эмали атмосферостойки`, `язык совершенно суконен`).

The old paradigms are taken from the dictionary before the removal (`git show 23a94bb^:data/Russian/morphs.json`,
`--old`). The corpus is the ddc server on migalka since 2026-11-29 (Flibusta with >= 3 ratings, the books of Russian
writers with a Wikipedia article, Wikipedia): 409 of the 1382 adjectives have a short form m, f or pl (lowercase, not a
form of another word of aot). The contexts were read (`restored_short_forms.tsv`): 100 show a predicative short form,
309 other words: folk full forms of an attribute (`батистовы рукава`, `шкатулка малахитова`), nouns (`внучат`,
`мотострелков`, `бомбов`), names (`айвов`, the German `ist`), broken words (`авиапромышлен-ности`). All short forms of the
old paradigm come back with their gramcodes and stress.

The result should be saved by `slf_convert --to-mrd` with an empty slf file.
"""
import argparse
import json
from collections import Counter


def main():
    data = json.load(open(args.input))
    old = json.load(open(args.old))
    codes = json.load(open(args.gramtab))["gramcodes"]
    restored = set()
    for line in open(args.decisions):
        parts = line.rstrip("\n").split("\t")
        if not line.startswith(("#", "lemma\t")) and parts[2] == "restore":
            restored.add(parts[0])

    def is_short(gramcode: str) -> bool:
        return codes[gramcode[:2]]["p"] == "ADJ_SHORT"

    def forms(dictionary, lemma):
        endings = dictionary["flexia_models"][lemma["f"]]["endings"]
        base = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
        return base, list(zip(endings, dictionary["accent_models"][lemma["a"]]))

    def is_adjective(dictionary, lemma) -> bool:
        return codes[dictionary["flexia_models"][lemma["f"]]["endings"][0]["gramcode"][:2]]["p"] == "A"

    old_by_word = {}
    for lemma in old["lemmas"]:
        if lemma["l"] in restored and "n" not in lemma and is_adjective(old, lemma):
            old_by_word.setdefault(lemma["l"], []).append(lemma)
    flexia, accents = data["flexia_models"], data["accent_models"]
    counts = Counter()
    for word in sorted(restored):
        old_lemmas = old_by_word.get(word, [])
        targets = [lemma for lemma in data["lemmas"] if lemma["l"] == word and "n" not in lemma
                   and is_adjective(data, lemma)]
        if len(old_lemmas) != 1 or len(targets) != 1:
            counts[f"{len(old_lemmas)} old, {len(targets)} current adjectives"] += 1
            continue
        old_base, old_pairs = forms(old, old_lemmas[0])
        lemma = targets[0]
        base, pairs = forms(data, lemma)
        if any(is_short(e["gramcode"]) for e, _ in pairs):
            counts["has short forms already"] += 1
            continue
        # `суконен` of `сукон|ный`: the stem is shortened to the common beginning of all forms
        short = [(e, old_base + e["flexia"], a) for e, a in old_pairs if is_short(e["gramcode"])]
        all_forms = [(e, base + e["flexia"], a) for e, a in pairs] + short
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
        counts["forms"] += len(short)
    counts["decisions not applied"] = len(restored) - counts["adjectives"]
    with open(args.output, "w") as outp:
        json.dump(data, outp, ensure_ascii=False)
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--old", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--decisions", default="restored_short_forms.tsv")
    args = parser.parse_args()
    main()
