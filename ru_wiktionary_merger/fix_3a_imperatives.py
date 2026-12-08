"""
The imperative of the verbs of type 3a whose imperative is wrong in aot (2026-12-08, `check_3a_imperatives.py`,
`result/3a_imperatives.tsv`). The voices: the corpus, Claude, the rule of the templates of Wiktionary (`3a-г`: a vowel
before `-нуть` and the stress on the stem give `-ь`: `сунь`; a consonant cluster gives `-и`: `крикни`; the suffix
`-ян-` of a single action gives `-и`: `кашляни`):
- `-ь`: поглянуть (`поглянь` 519 : `погляни` 0), посунуться (64 : 0), засунуться (20 : 0), отсунуть (13 : 0),
  глянуться (12 : 2), присунуться (10 : 0), всунуться (5 : 0), выклюнуть (4 : 0, aot had both);
- `-и`: пшикнуть (`пшикни` 24 : 0), гыкнуть (3 : 0), пшекнуть (no form, a consonant cluster), выкашлянуть,
  откашлянуть, прокашлянуть (no form, as `кашляни` 166 : `кашлянь` 2).
A lemma gets its own copy of the endings (`-И` <-> `-Ь`, `-ИТЕ` <-> `-ЬТЕ`, `-ИСЬ` <-> `-ЬСЯ`, `-ИТЕСЬ` <->
`-ЬТЕСЬ`) and of the accents (the stress is on the stem, its number from the end changes with the vowels of the
ending); `slf_convert --pack` sorts the endings and merges the copy with an equal model.
"""
import argparse
import json

TARGET = {"ПОГЛЯНУТЬ": "Ь", "ПОСУНУТЬСЯ": "Ь", "ЗАСУНУТЬСЯ": "Ь", "ОТСУНУТЬ": "Ь", "ГЛЯНУТЬСЯ": "Ь",
          "ПРИСУНУТЬСЯ": "Ь", "ВСУНУТЬСЯ": "Ь", "ВЫКЛЮНУТЬ": "Ь",
          "ПШИКНУТЬ": "И", "ГЫКНУТЬ": "И", "ПШЕКНУТЬ": "И", "ВЫКАШЛЯНУТЬ": "И", "ОТКАШЛЯНУТЬ": "И",
          "ПРОКАШЛЯНУТЬ": "И"}
# the imperative endings after the stem (`всун`): the singular and the plural, plain and reflexive
ENDINGS = {"Ь": {"И": "Ь", "ИТЕ": "ЬТЕ", "ИСЬ": "ЬСЯ", "ИТЕСЬ": "ЬТЕСЬ"},
           "И": {"Ь": "И", "ЬТЕ": "ИТЕ", "ЬСЯ": "ИСЬ", "ЬТЕСЬ": "ИТЕСЬ"}}
VOWELS = set("АЕЁИОУЫЭЮЯ")


def vowels(s: str) -> int:
    return sum(c in VOWELS for c in s)


def main():
    data = json.load(open(args.input))
    codes = json.load(open(args.gramtab))["gramcodes"]
    flexia, accents = data["flexia_models"], data["accent_models"]
    changed = []
    for lemma in data["lemmas"]:
        target = TARGET.get(lemma["l"])
        if target is None or codes[flexia[lemma["f"]]["endings"][0]["gramcode"]]["p"] != "INFINITIVE":
            continue
        endings = [dict(e) for e in flexia[lemma["f"]]["endings"]]
        stem_len = len(lemma["l"]) - len(endings[0]["flexia"])
        stress = list(accents[lemma["a"]]) if lemma["a"] < len(accents) else None
        replace = ENDINGS[target]
        forms, seen = [], set()
        new_endings, new_stress = [], []
        for k, e in enumerate(endings):
            g = set(codes[e["gramcode"]]["g"])
            form = lemma["l"][:stem_len] + e["flexia"]
            if "imp" in g and "2p" in g:
                for old, new in sorted(replace.items(), key=lambda x: -len(x[0])):
                    # the ending after the stem `...Н` (`ВСУН` + `И`), not a longer word part
                    if form.endswith("Н" + old):
                        form = form[:-len(old)] + new
                        if stress is not None and stress[k] != 255:
                            stress[k] += vowels(new) - vowels(old)
                        break
                e = {**e, "flexia": form[stem_len:]}
            key = (e["flexia"], e["gramcode"])
            if key in seen:
                continue
            seen.add(key)
            new_endings.append(e)
            if stress is not None:
                new_stress.append(stress[k])
        if [e["flexia"] for e in new_endings] == [e["flexia"] for e in flexia[lemma["f"]]["endings"]]:
            continue
        flexia.append({"endings": new_endings})
        lemma["f"] = len(flexia) - 1
        if stress is not None:
            accents.append(new_stress)
            lemma["a"] = len(accents) - 1
        imperative = [lemma["l"][:stem_len] + e["flexia"] for e in new_endings
                      if {"imp", "2p"} <= set(codes[e["gramcode"]]["g"])]
        changed.append((lemma["l"], " ".join(imperative)))
    json.dump(data, open(args.output, "w"), ensure_ascii=False)
    for row in changed:
        print(*row)
    print(f"{len(changed)} lemmas changed, not found: {sorted(set(TARGET) - {r[0] for r in changed})}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="../data/Russian/morphs.json")
    parser.add_argument("--output", default="../data/Russian/morphs.json")
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    args = parser.parse_args()
    main()
