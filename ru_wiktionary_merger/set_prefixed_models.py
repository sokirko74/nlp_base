"""
A lemma with a prefix set (`АДАПТАЦИЯ` with `РЕ`: `реадаптация`) takes the flexia model, the accent model and the type
grammems of the lemma without prefixes, when they describe the same word and the prefixed one lacks forms.

`PREFIXED`: (lemma, prefix). `реадаптация`, `дезактивизация` were singularia tantum (`sing_tant`, the model of
the organizations like `агропромхимия`), Wiktionary gives them the plural (`сущ ru f ina 7a`, as `адаптация`), the corpus
has `реадаптаций`, `реадаптациям`, `реадаптациями` (one use each).

The result should be saved by `slf_convert --to-mrd` with an empty slf file.
"""
import argparse
import json

PREFIXED = [("АДАПТАЦИЯ", "РЕ"), ("АКТИВИЗАЦИЯ", "ДЕЗ")]


def main():
    data = json.load(open(args.input))
    codes = json.load(open(args.gramtab))["gramcodes"]
    flexia = data["flexia_models"]

    def pos(lemma) -> str:
        return codes[flexia[lemma["f"]]["endings"][0]["gramcode"][:2]]["p"]

    for word, prefix in PREFIXED:
        prefixed = [lemma for lemma in data["lemmas"] if lemma["l"] == word and "p" in lemma
                    and prefix in data["prefix_sets"][lemma["p"]]]
        if len(prefixed) != 1:
            raise ValueError(f"no single lemma {prefix}+{word}")
        lemma = prefixed[0]
        plain = [other for other in data["lemmas"] if other["l"] == word and "p" not in other and "n" not in other
                 and pos(other) == pos(lemma)]
        if len(plain) != 1:
            raise ValueError(f"no single lemma {word} without prefixes")
        for key in ("f", "a", "t"):
            if key in plain[0]:
                lemma[key] = plain[0][key]
            else:
                lemma.pop(key, None)
        print(f"{prefix}+{word}: the model of {word}")
    with open(args.output, "w") as outp:
        json.dump(data, outp, ensure_ascii=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    args = parser.parse_args()
    main()
