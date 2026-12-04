"""
The verbs that Wiktionary calls impersonal (`|безличный=1`: «Глагол, несовершенный вид, непереходный, безличный»)
and aot gives as personal ones, by `impersonal_verbs.tsv`:
- `convert`: the personal lemma of aot becomes impersonal (the corpus has almost no personal forms: `пуржить`);
- `personal`: nothing is done: a personal verb with an impersonal meaning (`дует из окна`, `его рвало`, `сдаётся
  мне`) has the forms of the personal paradigm (`рвало` is the neuter of the past), an impersonal homonym would only
  repeat them with another gramcode (the user decided 2026-12-04); Wiktionary has a personal article too (`рвать` 1
  and 2) or the corpus has personal forms (`в его словах сквозила ирония`).
The impersonal paradigm is that of aot (ХОТЕТЬСЯ, СВЕТАТЬ): the infinitive `INFINITIVE impers`, the 3rd person singular
`V impers,pres` / `V impers,fut`, the neuter of the past `V impers,past`; the forms and the stress are those of the
impersonal article of Wiktionary (`result/verbs.jsonl`), the type grammems are the aspect.

The result should be saved by `slf_convert --to-mrd` with an empty slf file.
"""
import argparse
import json
import os
import time
import unicodedata
from collections import Counter

VOWELS = "АЕЁИОУЫЭЮЯ"
UNKNOWN_ACCENT = 255


def plain_and_accent(form: str):
    """`стемне́ло` -> (СТЕМНЕЛО, the stressed vowel counted from the end)"""
    decomposed = unicodedata.normalize("NFD", form)
    word, stressed = "", None
    for ch in decomposed:
        if ch in "́̀":
            stressed = len(unicodedata.normalize("NFC", word)) - 1
            continue
        word += ch
    word = unicodedata.normalize("NFC", word).upper()
    vowels = [i for i, c in enumerate(word) if c in VOWELS]
    if stressed is None:
        accent = UNKNOWN_ACCENT if len(vowels) != 1 else 0
    else:
        accent = len(vowels) - 1 - vowels.index(stressed) if stressed in vowels else UNKNOWN_ACCENT
    # aot writes `е` for `ё` (`РВЕТ`), the stress keeps the vowel
    return word.replace("Ё", "Е"), accent


def main():
    data = json.load(open(args.input))
    codes = json.load(open(args.gramtab))["gramcodes"]
    flexia, accents = data["flexia_models"], data["accent_models"]
    by_grammems = {}
    for code, value in codes.items():
        by_grammems.setdefault((value["p"], frozenset(value["g"])), code)
    code = {name: by_grammems[(pos, frozenset(grammems))] for name, pos, grammems in
            (("inf", "INFINITIVE", {"impers"}), ("pres", "V", {"impers", "pres"}), ("fut", "V", {"impers", "fut"}),
             ("past", "V", {"impers", "past"}))}
    type_pos = codes[next(c for c, v in codes.items() if v["g"] == ["imperf"])]["p"]
    wiki = {}
    for line in open(args.verbs):
        article = json.loads(line)
        if article.get("impersonal"):
            wiki.setdefault(article["title"].upper().replace("Ё", "Е"), article)
    decisions = [line.rstrip("\n").split("\t") for line in open(args.decisions)
                 if not line.startswith(("#", "lemma\t")) and line.strip()]
    now = time.strftime("%H:%M, %d %B %Y")
    data["sessions"].append({"user": args.user, "start": now, "last_save": now})
    session = len(data["sessions"]) - 1
    counts = Counter()

    def verb(lemma):
        return codes[flexia[lemma["f"]]["endings"][0]["gramcode"][:2]]["p"] in ("INFINITIVE", "V")

    def impersonal(lemma):
        return any("impers" in codes[e["gramcode"][:2]]["g"] for e in flexia[lemma["f"]]["endings"])

    for word, action, _ in decisions:
        if action != "convert":
            counts[action] += 1
            continue
        article = wiki[word]
        forms = article["generated_forms"]
        tenses = {"impf": ["pres"], "pf": ["fut"], "both": ["pres", "fut"]}[article["aspect"]]
        aspect = {"impf": {"imperf"}, "pf": {"perf"}, "both": {"imperf", "perf"}}[article["aspect"]]
        lines = [(forms["inf"][0], code["inf"])]
        lines += [(forms["npst-sg-3"][0], code[tense]) for tense in tenses]
        lines += [(forms["pst-sg-n"][0], code["past"])]
        words = [plain_and_accent(form) for form, _ in lines]
        base = os.path.commonprefix([w for w, _ in words])
        model = {"endings": [{"flexia": w[len(base):], "gramcode": c} for (w, _), (_, c) in zip(words, lines)]}
        accent = [a for _, a in words]
        if model not in flexia:
            flexia.append(model)
        if accent not in accents:
            accents.append(accent)
        type_code = by_grammems[(type_pos, frozenset(aspect))]
        targets = [lemma for lemma in data["lemmas"] if lemma["l"] == word and "n" not in lemma and verb(lemma)]
        if any(impersonal(lemma) for lemma in targets):
            counts["already impersonal"] += 1
            continue
        for lemma in targets:
            lemma.update({"f": flexia.index(model), "a": accents.index(accent), "t": type_code, "s": session})
        counts["converted"] += 1
    json.dump(data, open(args.output, "w"), ensure_ascii=False)
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--verbs", default="result/verbs.jsonl")
    parser.add_argument("--decisions", default="impersonal_verbs.tsv")
    parser.add_argument("--user", default="wiktionary")
    args = parser.parse_args()
    main()
