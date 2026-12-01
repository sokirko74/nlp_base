"""
Adds the past gerunds and the past active participles of Wiktionary to the verbs in -нуть and -зти/-сти of aot
(`привёзши` next to `привезя`, `затрясшись`, `утопший` next to `утопнувший`, `разверзнувшийся`).

The decisions are the rows `add` of `nut_verbs.tsv`: the forms of Wiktionary that aot lacks; the corpus is the ddc
server on migalka since 2026-11-29, the lowercase frequency of the forms that are not forms of other words. Added: the
gerunds whose contexts were read (22: `не довёзши до границы`, `потрясши свет`, `отрясши прах от ног`; not `мокши`, the
Moksha, nor `Липши` the name) and the participles with >= 5 uses or two contexts (96: `утопший`, `привядший`,
`повиснувший`, `навязнувшие в зубах`). The forms of aot that Wiktionary lacks are kept (`повиснув` 19196, `привыкнув`
14835).

The forms come with the gramcodes of the Wiktionary paradigm (`result/mrd/morphs.json`, ё as е) and the stress of
`result/verbs.jsonl`; it lists only the nominative of a participle, the other forms take the same stressed vowel from
the beginning of the word; the forms in -нувш- without stress in Wiktionary take the stressed vowel of the infinitive
of aot (`взмо́кнуть` -> `взмо́кнувший`).

The result should be saved by `slf_convert --to-mrd` with an empty slf file.
"""
import argparse
import json
from collections import Counter

from add_wiki_participles import plain_and_accent, UNKNOWN_ACCENT, VOWELS


def vowel_count(word: str) -> int:
    return sum(1 for c in word if c in VOWELS)


def main():
    data = json.load(open(args.input))
    wiki = json.load(open(args.wiki))
    codes = json.load(open(args.gramtab))["gramcodes"]
    decisions = {}
    for line in open(args.decisions):
        parts = line.rstrip("\n").split("\t")
        if not line.startswith(("#", "lemma\t")) and parts[4] == "add":
            kind = "ADV_PARTICIPLE" if parts[1] == "wiki gerund" else "PARTICIPLE"
            decisions.setdefault(parts[0], set()).add(kind)

    def selected(gramcode: str, kinds: set) -> bool:
        value = codes[gramcode[:2]]
        return value["p"] in kinds and "past" in value["g"] and ("act" in value["g"] or value["p"] == "ADV_PARTICIPLE")

    def is_verb(dictionary, lemma) -> bool:
        return codes[dictionary["flexia_models"][lemma["f"]]["endings"][0]["gramcode"][:2]]["p"] in ("INFINITIVE", "V")

    def forms(dictionary, lemma):
        endings = dictionary["flexia_models"][lemma["f"]]["endings"]
        base = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
        return [(base + e["flexia"], e["gramcode"], a)
                for e, a in zip(endings, dictionary["accent_models"][lemma["a"]])]

    stress = {}
    # the stressed vowel from the beginning of the word, the same in all forms of a participle (`взмо́кнувший`)
    from_start = {}
    for line in open(args.verbs):
        article = json.loads(line)
        word = article["title"].upper().replace("Ё", "Е")
        if word in decisions:
            for values in article["generated_forms"].values():
                for value in values:
                    form, accent = plain_and_accent(value)
                    if accent != UNKNOWN_ACCENT:
                        form = form.replace("Ё", "Е")
                        stress.setdefault(word, {})[form] = accent
                        if form.endswith(("ВШИЙ", "ВШИЙСЯ", "ШИЙ", "ШИЙСЯ")):
                            from_start.setdefault(word, {})[form[:-4] if form.endswith("ИЙСЯ") else form[:-2]] = \
                                vowel_count(form) - 1 - accent
    wiki_forms = {}
    for lemma in wiki["lemmas"]:
        if lemma["l"] in decisions and is_verb(wiki, lemma):
            wiki_forms.setdefault(lemma["l"], []).append(
                [(f.replace("Ё", "Е"), c) for f, c, _ in forms(wiki, lemma) if selected(c, decisions[lemma["l"]])])
    flexia, accents = data["flexia_models"], data["accent_models"]
    counts = Counter()
    report = []
    for word, kinds in sorted(decisions.items()):
        variants = [v for v in wiki_forms.get(word, []) if v]
        targets = [lemma for lemma in data["lemmas"] if lemma["l"] == word and "n" not in lemma and is_verb(data, lemma)]
        if len(variants) != 1 or len(targets) != 1:
            counts[f"{len(variants)} Wiktionary paradigms, {len(targets)} aot verbs"] += 1
            continue
        lemma = targets[0]
        old = forms(data, lemma)
        present = {(f, c) for f, c, _ in old}
        def accent_of(form: str) -> int:
            if form in stress.get(word, {}):
                return stress[word][form]
            stems = [s for s in from_start.get(word, {}) if form.startswith(s)]
            if stems:
                return vowel_count(form) - 1 - from_start[word][max(stems, key=len)]
            # `взмокнувший`: Wiktionary has no stress, the verb is stressed on the stem as the infinitive `взмо́кнуть`
            infinitive, _, accent = old[0]
            if accent != UNKNOWN_ACCENT and form.startswith(infinitive[:-4]):
                return vowel_count(form) - 1 - (vowel_count(infinitive) - 1 - accent)
            return UNKNOWN_ACCENT

        new = [(f, c, accent_of(f)) for f, c in variants[0] if (f, c) not in present]
        if not new:
            counts["nothing new"] += 1
            continue
        all_forms = old + new
        base = lemma["l"]
        for form, _, _ in all_forms:
            while not form.startswith(base):
                base = base[:-1]
        model = {"endings": [{"flexia": f[len(base):], "gramcode": c} for f, c, _ in all_forms]}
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
        counts["forms"] += len(new)
        counts["unknown stress"] += sum(1 for _, _, a in new if a == UNKNOWN_ACCENT)
        report.append((word, " ".join(sorted({f for f, _, _ in new}))))
    with open(args.output, "w") as outp:
        json.dump(data, outp, ensure_ascii=False)
    with open(args.report, "w") as outp:
        outp.write("lemma\tadded forms\n")
        for row in report:
            outp.write("\t".join(row) + "\n")
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--wiki", default="result/mrd/morphs.json")
    parser.add_argument("--verbs", default="result/verbs.jsonl")
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--decisions", default="nut_verbs.tsv")
    parser.add_argument("--report", default="result/nut_verbs_added.tsv")
    args = parser.parse_args()
    main()
