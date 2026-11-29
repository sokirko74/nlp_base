"""
Restores the past passive participles of aot that `remove_aot_participles.py` removed while the corpus of the ddc
server was the Flibusta books with >= 14 ratings, if the full corpus or the dictionary of Ushakov in it supports them
(`бунтованного солдата` of Solzhenitsyn, `столько прилгано`, `пепельницу, смаклаченную умельцем`).

The decisions are the rows `restore` of `participles_only_aot.tsv` (5 of the 36 removed verbs: БУНТОВАТЬ, ПОДОВРАТЬ,
ПОДРУЛИТЬ, ПРИЛГАТЬ, СМАКЛАЧИТЬ); the others have only other words in the contexts (`отчаленный крик` for `отчаянный`,
`повранном поясе` for `повреждённом`). The forms come back with their gramcodes and stress from the dictionary before the
removal (`git show d999b79^:data/Russian/morphs.json`, `--old`).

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
        if not line.startswith(("#", "lemma\t")) and len(parts) > 4 and parts[4] == "restore":
            restored.add(parts[0])

    def is_participle(gramcode: str) -> bool:
        value = codes[gramcode[:2]]
        return value["p"] in ("PARTICIPLE", "PARTICIPLE_SHORT") and "pass" in value["g"] and "past" in value["g"]

    def forms(dictionary, lemma):
        endings = dictionary["flexia_models"][lemma["f"]]["endings"]
        base = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
        return base, list(zip(endings, dictionary["accent_models"][lemma["a"]]))

    def is_verb(dictionary, lemma) -> bool:
        return codes[dictionary["flexia_models"][lemma["f"]]["endings"][0]["gramcode"][:2]]["p"] in ("INFINITIVE", "V")

    flexia, accents = data["flexia_models"], data["accent_models"]
    counts = Counter()
    for word in sorted(restored):
        old_lemmas = [lemma for lemma in old["lemmas"] if lemma["l"] == word and "n" not in lemma and is_verb(old, lemma)
                      and any(is_participle(e["gramcode"]) for e, _ in forms(old, lemma)[1])]
        targets = [lemma for lemma in data["lemmas"] if lemma["l"] == word and "n" not in lemma and is_verb(data, lemma)
                   and not any(is_participle(e["gramcode"]) for e, _ in forms(data, lemma)[1])]
        if len(old_lemmas) != 1 or len(targets) != 1:
            counts[f"{len(old_lemmas)} old, {len(targets)} current verbs"] += 1
            continue
        old_base, old_pairs = forms(old, old_lemmas[0])
        lemma = targets[0]
        base, pairs = forms(data, lemma)
        participle = [(e, old_base + e["flexia"], a) for e, a in old_pairs if is_participle(e["gramcode"])]
        all_forms = [(e, base + e["flexia"], a) for e, a in pairs] + participle
        new_base = base
        for _, form, _ in all_forms:
            while not form.startswith(new_base):
                new_base = new_base[:-1]
        model = {"endings": [dict(e, flexia=form[len(new_base):]) for e, form, _ in all_forms]}
        if model in flexia:
            lemma["f"] = flexia.index(model)
        else:
            lemma["f"] = len(flexia)
            flexia.append(model)
        accent_model = [a for _, _, a in all_forms]
        if accent_model in accents:
            lemma["a"] = accents.index(accent_model)
        else:
            lemma["a"] = len(accents)
            accents.append(accent_model)
        counts["verbs"] += 1
        counts["forms"] += len(participle)
    with open(args.output, "w") as outp:
        json.dump(data, outp, ensure_ascii=False)
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--old", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--decisions", default="participles_only_aot.tsv")
    args = parser.parse_args()
    main()
