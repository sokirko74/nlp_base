"""
Adds the rare words of Wiktionary that are homonyms of frequent words (`По`: Эдгар По, the river По, and the
preposition `по`).

The decisions are in `rare_homonyms.tsv`: the new lemma takes the flexia and type models of another lemma of the same
declension (`model`, its part of speech `pos` and type grammems); `stress` is the stressed vowel counted from the end
of the word for all forms (empty keeps the accent model of the model lemma). The column `frequent` is the line of
`Dicts/Morph/Russian/HomonymFixList.txt` of RML that gives the frequent homonym the weight 100000; the Mapost rule
`Rule_DeleteRareHomonyms` (`Source/synan/MAPostLib`) removes a homonym whose weight is 100000 times less than the
weight of another homonym of the word, and the homonyms not listed in `HomonymFixList.txt` have the weight 1. So the new word
stays in the dictionary (the lemmatizer, the morphological generator) and does not reach the syntax. The script checks
that the line is in `HomonymFixList.txt`.

The result should be saved by `slf_convert --to-mrd` with an empty slf file.
"""
import argparse
import json
import time
from collections import Counter


def main():
    with open(args.input) as inp:
        data = json.load(inp)
    codes = json.load(open(args.gramtab))["gramcodes"]
    flexia, accents = data["flexia_models"], data["accent_models"]
    stat_lines = set()
    for line in open(args.fix_list):
        parts = line.split()
        if len(parts) >= 4 and parts[-1].isdigit() and int(parts[-1]) >= 100000:
            stat_lines.add(" ".join(parts[:-1]))

    def pos(lemma) -> str:
        return codes[flexia[lemma["f"]]["endings"][0]["gramcode"][:2]]["p"]

    def type_grammems(lemma) -> set:
        return set(codes[lemma["t"]]["g"]) if lemma.get("t") else set()

    now = time.strftime("%H:%M, %d %B %Y")
    data["sessions"].append({"user": args.user, "start": now, "last_save": now})
    session = len(data["sessions"]) - 1
    counts = Counter()
    for line in open(args.decisions):
        if line.startswith(("#", "lemma\t")) or not line.strip():
            continue
        word, model_word, part_of_speech, grammems, stress, frequent, _ = line.rstrip("\n").split("\t")
        if frequent not in stat_lines:
            raise ValueError(f"no line «{frequent} 100000» in {args.fix_list}")
        grammems = set(grammems.split(",")) if grammems else set()
        models = [lemma for lemma in data["lemmas"] if lemma["l"] == model_word and "n" not in lemma
                  and pos(lemma) == part_of_speech and type_grammems(lemma) == grammems]
        if len(models) != 1:
            raise ValueError(f"no single model {model_word} {part_of_speech} {grammems}")
        model = models[0]
        accent = model["a"]
        if stress:
            new_accent = [int(stress)] * len(flexia[model["f"]]["endings"])
            if new_accent in accents:
                accent = accents.index(new_accent)
            else:
                accent = len(accents)
                accents.append(new_accent)
        if any(lemma["l"] == word and lemma["f"] == model["f"] and lemma.get("t") == model.get("t")
               and "n" not in lemma for lemma in data["lemmas"]):
            counts["lemma exists"] += 1
            continue
        lemma = {"l": word, "f": model["f"], "a": accent, "s": session}
        if model.get("t"):
            lemma["t"] = model["t"]
        data["lemmas"].append(lemma)
        counts["lemmas added"] += 1
    with open(args.output, "w") as outp:
        json.dump(data, outp, ensure_ascii=False)
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--decisions", default="rare_homonyms.tsv")
    parser.add_argument("--fix-list", default="../../../Dicts/Morph/Russian/HomonymFixList.txt")
    parser.add_argument("--user", default="wiktionary")
    args = parser.parse_args()
    main()
