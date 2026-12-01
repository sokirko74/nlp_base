"""
Adds the instrumental singular in -ою/-ею of the feminine nouns that Wiktionary gives and aot does not (`Абхазиею`,
`сковородою`).

The nouns are those of `result/compare/pairs.tsv` whose only instrumental singular in aot is -ой/-ей while Wiktionary
also has -ою/-ею: 148 feminine toponyms (type grammem `loc`: `Абхазия`, `Австрия`, `Азия`) and 14 common feminine
nouns (`сковорода`, `геоэкология`, `госавтоинспекция`). The form is the form in -ой/-ей with -ю, the stress is on the same vowel.
The toponyms get the gramcode with `arch` (`Bb`: N fem,sg,ins,arch) at the user's wish: `Россиею` is old-fashioned;
the common nouns get the gramcode of the form in -ой/-ей, as the other common nouns of aot (`армиею`, `кошкою`).
The surnames of both genders (`Бульба`, `Вайда`, 55) are not changed.

The result should be saved by `slf_convert --to-mrd` with an empty slf file.
"""
import argparse
import csv
import json
import re
from collections import Counter

UNKNOWN_ACCENT = 255


def main():
    data = json.load(open(args.input))
    codes = json.load(open(args.gramtab))["gramcodes"]
    words = set()
    for row in csv.reader(open(args.pairs), delimiter="\t"):
        if row[1] == "N" and any(re.match(r"N [a-z,]*ins[a-z,]*: -[ЕО]Ю / 0$", d) and "sg" in d
                                 for d in row[4].split(" | ")):
            words.add(row[0])
    arch_code = next(code for code, value in codes.items()
                     if value["p"] == "N" and set(value["g"]) == {"fem", "sg", "ins", "arch"})
    flexia, accents = data["flexia_models"], data["accent_models"]
    counts = Counter()
    for lemma in data["lemmas"]:
        if lemma["l"] not in words or "n" in lemma:
            continue
        endings = flexia[lemma["f"]]["endings"]
        first = codes[endings[0]["gramcode"][:2]]
        type_grammems = set(codes[lemma["t"]]["g"]) if lemma.get("t") else set()
        if first["p"] != "N" or "fem" not in first["g"] or "name" in first["g"] or "surn" in type_grammems \
                or any("mas" in codes[e["gramcode"][:2]]["g"] for e in endings):
            continue
        base = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
        pairs = list(zip(endings, accents[lemma["a"]]))
        instrumental = [(e, a) for e, a in pairs if {"ins", "sg"} <= set(codes[e["gramcode"][:2]]["g"])]
        if len(instrumental) != 1 or not instrumental[0][0]["flexia"].endswith(("ОЙ", "ЕЙ")):
            counts["not one instrumental in -ой/-ей"] += 1
            continue
        e, a = instrumental[0]
        toponym = "loc" in type_grammems
        new = dict(e, flexia=e["flexia"][:-1] + "Ю", gramcode=arch_code if toponym else e["gramcode"])
        position = pairs.index((e, a)) + 1
        # the stress is counted from the end of the word in vowels, `ю` is one more vowel than `й`
        pairs.insert(position, (new, a if a == UNKNOWN_ACCENT else a + 1))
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
        counts["toponyms, arch" if toponym else "common nouns"] += 1
    with open(args.output, "w") as outp:
        json.dump(data, outp, ensure_ascii=False)
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--pairs", default="result/compare/pairs.tsv")
    args = parser.parse_args()
    main()
