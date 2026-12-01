"""
Removes the plural of the aot nouns that Wiktionary gives without the plural (`актинизм`, `гафний`, `Каунас`,
`бесснежье`) if the corpus does not support it.

The decisions are in `plurals_only_aot.tsv`: 372 nouns with one aot paradigm; the corpus is the ddc server on migalka
since 2026-11-29 (Flibusta with >= 3 ratings, the books of Russian writers with a Wikipedia article, Wikipedia), the
lowercase frequency of the plural forms that are not forms of other words (`аджики` is also the genitive singular).
Removed: corpus 0 (71) and 1-4 uses whose contexts show other words, names or one use (`род ртутей`, `германиев` of
the people, `Тереки` the name, `с кожгалантерей`); kept: >= 5 uses and the plurals of the contexts (`агробизнесы`,
`Версали и Петергофы`, `без смотрин, без пропоев`). The voices: Wiktionary and the corpus against aot.

The type grammem `sing_tant` is not changed: aot uses it for 25144 nouns with the plural.

The result should be saved by `slf_convert --to-mrd` with an empty slf file.
"""
import argparse
import json
from collections import Counter


def main():
    data = json.load(open(args.input))
    codes = json.load(open(args.gramtab))["gramcodes"]
    removed = set()
    for line in open(args.decisions):
        parts = line.rstrip("\n").split("\t")
        if not line.startswith(("#", "lemma\t")) and parts[2] == "remove":
            removed.add(parts[0])

    def is_plural(gramcode: str) -> bool:
        return all("pl" in codes[gramcode[i:i + 2]]["g"] for i in range(0, len(gramcode), 2))

    flexia, accents = data["flexia_models"], data["accent_models"]
    counts = Counter()
    for word in sorted(removed):
        targets = [lemma for lemma in data["lemmas"] if lemma["l"] == word and "n" not in lemma
                   and codes[flexia[lemma["f"]]["endings"][0]["gramcode"][:2]]["p"] == "N"]
        if len(targets) != 1:
            counts[f"{len(targets)} nouns"] += 1
            continue
        lemma = targets[0]
        pairs = [(e, a) for e, a in zip(flexia[lemma["f"]]["endings"], accents[lemma["a"]])
                 if not is_plural(e["gramcode"])]
        counts["forms"] += len(flexia[lemma["f"]]["endings"]) - len(pairs)
        model = {"endings": [e for e, _ in pairs]}
        if model in flexia:
            lemma["f"] = flexia.index(model)
        else:
            lemma["f"] = len(flexia)
            flexia.append(model)
        accent_model = [a for _, a in pairs]
        if accent_model in accents:
            lemma["a"] = accents.index(accent_model)
        else:
            lemma["a"] = len(accents)
            accents.append(accent_model)
        counts["nouns"] += 1
    with open(args.output, "w") as outp:
        json.dump(data, outp, ensure_ascii=False)
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--decisions", default="plurals_only_aot.tsv")
    args = parser.parse_args()
    main()
