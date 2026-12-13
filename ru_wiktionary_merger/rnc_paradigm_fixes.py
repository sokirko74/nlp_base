"""
The paradigms that the first version of the Russian National Corpus showed wrong (2026-12-08):
- ВИДНЫЙ had no short forms (`виден`, `видна`, `видны` were the short participles of ВИДЕТЬ only); Wiktionary `1*a'`,
  `краткая=1`: the lemma gets the models of ВЕРНЫЙ (1*a', the same paradigm plus `верен, верна, верно, верны`);
- the second genitive (`ни шагу`, `ни духу`, `не в ладу`... `кипяточку`): the form of the dative singular gets the
gramcode of the second genitive (AC: mas,sg,gen,2) with the same stress. The lemmas: those whose paradigm in Wiktionary
has `Р=` (the second genitive) and the first version of the Russian National Corpus marks the form as the genitive
(2026-12-08); РАЗ (`ни разу`: a phraseologism in Wiktionary, the user decided to add it, 2026-12-08). КРАЙ, БОК, ПОЛ
(`с краю`, `с боку на бок`, `с полу`, `женского полу`: Wiktionary gives only the locative, the user decided to add the
second genitive, 2026-12-13). The other
forms of the corpus (`с голоду`, `до зарезу`, `с перепугу`) are phraseologisms in Wiktionary and are not added. An animate homonym (ДУХ the being) gets no second genitive.
- the second locative `на весу́`, `на (каждом) шагу́` (2026-12-13): Wiktionary `М=`, the corpus 21 `пр`; the form of
the dative gets the gramcode AH (mas,sg,prp,2) with the stress on the ending (as САД `в саду́`).
The 22 nouns of `add_second_genitive.py` (2026-11-01) got it before. A lemma gets its own copy of the endings,
`slf_convert --pack` merges equal models.
"""
import argparse
import json

TARGET = {"ШАГ", "ДУХ", "ЛАД", "КИПЯТОЧЕК", "РАЗ", "КРАЙ", "БОК", "ПОЛ"}
SECOND_GENITIVE = "AC"
LOCATIVE_TARGET = {"ВЕС", "ШАГ"}
SECOND_LOCATIVE = "AH"


def add_form(lemma, flexia, accents, k, gramcode, accent):
    endings = flexia[lemma["f"]]["endings"]
    flexia.append({"endings": endings + [{**endings[k], "gramcode": gramcode}]})
    lemma["f"] = len(flexia) - 1
    accents.append(accents[lemma["a"]] + [accent(accents[lemma["a"]][k])])
    lemma["a"] = len(accents) - 1


def main():
    data = json.load(open(args.input))
    codes = json.load(open(args.gramtab))["gramcodes"]
    flexia, accents = data["flexia_models"], data["accent_models"]
    by_lemma = {lemma["l"]: lemma for lemma in data["lemmas"]}
    visible, faithful = by_lemma["ВИДНЫЙ"], by_lemma["ВЕРНЫЙ"]
    if visible["f"] != faithful["f"]:
        short = {"ES", "ET", "EU", "EV"}
        assert accents[visible["a"]] == [a for a, e in zip(accents[faithful["a"]], flexia[faithful["f"]]["endings"])
                                         if e["gramcode"] not in short]
        visible["f"], visible["a"], visible["t"] = faithful["f"], faithful["a"], faithful["t"]
        print("ВИДНЫЙ: the short forms")
    for lemma in data["lemmas"]:
        if lemma["l"] in LOCATIVE_TARGET and "anim" not in codes.get(lemma.get("t", ""), {}).get("g", []):
            endings = flexia[lemma["f"]]["endings"]
            if not any(e["gramcode"] == SECOND_LOCATIVE for e in endings):
                k = [k for k, e in enumerate(endings) if {"mas", "sg", "dat"} <= set(codes[e["gramcode"]]["g"])][0]
                # the accent is counted from the end of the word: 0 is the ending `у́`
                add_form(lemma, flexia, accents, k, SECOND_LOCATIVE, lambda a: 0)
                print(lemma["l"], "the second locative")
        if lemma["l"] not in TARGET or "anim" in codes.get(lemma.get("t", ""), {}).get("g", []):
            continue
        endings = flexia[lemma["f"]]["endings"]
        if codes[endings[0]["gramcode"]]["p"] != "N" or any(e["gramcode"] == SECOND_GENITIVE for e in endings):
            continue
        dative = [k for k, e in enumerate(endings) if {"mas", "sg", "dat"} <= set(codes[e["gramcode"]]["g"])]
        if not dative:
            continue
        k = dative[0]
        flexia.append({"endings": endings + [{**endings[k], "gramcode": SECOND_GENITIVE}]})
        lemma["f"] = len(flexia) - 1
        if lemma["a"] < len(accents):
            accents.append(accents[lemma["a"]] + [accents[lemma["a"]][k]])
            lemma["a"] = len(accents) - 1
        stem = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
        print(lemma["l"], stem + endings[k]["flexia"])
    json.dump(data, open(args.output, "w"), ensure_ascii=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="../data/Russian/morphs.json")
    parser.add_argument("--output", default="../data/Russian/morphs.json")
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    args = parser.parse_args()
    main()
