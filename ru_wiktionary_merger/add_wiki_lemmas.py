"""
The lemmas of Wiktionary that aot does not have (no lemma of aot with this spelling and part of speech), if no form of
the paradigm is among the most frequent word forms of the corpus (`--top`, 10000: the homonyms of frequent words,
`белый` the substantive, `сегодня` the noun, are left out), nor a form of a lemma of aot (`пятью` the adverb,
`горой` the adverb, `потерпевший` the noun, `расположенный` the adjective: the homonyms of aot forms change the
analysis of the texts of the tests, 12107 lemmas, decision `aot homonym`); one-letter lemmas are left out (the letters are not added,
2026-12-01). The paradigms are those of `export_slf.py --stress` (`result/wiktionary_stress.slf`: the stress is an
apostrophe after the stressed vowel, as in the slf of MorphWizard, `$type_grm` the type grammems). The result is an slf
file to be added to aot:
    python export_slf.py --stress --output result/wiktionary_stress.slf
    python add_wiki_lemmas.py
    slf_convert --to-mrd --slf result/new_lemmas.slf --mwz ../data/Russian/project.mwz --user guest
The lemmas of a new flexia model of fewer than 10 lemmas are not added: the second pass, see `rare_flexia_lemmas.py`.

The paradigms follow the conventions of aot (`aot_conventions`), otherwise a paradigm of Wiktionary gets a new flexia
model that differs from a model of aot by one ending: a full adjective (`-ый`, `-ий`, `-ой`) has the form of the
first part of a compound (`абгазно-`, `A compos`, made of the genitive `абгазного`), as all 41726 such adjectives of
aot; the inclusive imperative (`пору'таемте`, `-мтесь`) is obsolete (`arch`, 13424 verbs of aot, 283 without the mark).
"""
import argparse
import json
import re
from collections import Counter

GROUP = {"INFINITIVE": "V", "V": "V", "PARTICIPLE": "V", "ADV_PARTICIPLE": "V", "PARTICIPLE_SHORT": "V",
         "A": "A", "ADJ_SHORT": "A", "PA": "A", "ORD_NUM": "A"}


def plain(form: str) -> str:
    return form.replace("'", "").replace("ё", "е")


INCLUSIVE_IMPERATIVE = re.compile(r"^(\S+(?:мте|мтесь)) (V .*\bimp\b.*\b1p\b.*)$")


def aot_conventions(lines: list) -> list:
    """`lines`: the lemma line and the forms `абга'зный A mas,sg,nom,anim,inanim`."""
    result = [line if "arch" in line else INCLUSIVE_IMPERATIVE.sub(r"\1 \2,arch", line) for line in lines]
    lemma, pos = lines[0].split(" ")[:2]
    if pos == "A" and plain(lemma).endswith(("ый", "ий", "ой")) and not any(" compos" in l for l in lines):
        genitive = next((l.split(" ")[0] for l in lines if re.search(r" A mas,sg,gen\b", l)), None)
        if genitive and plain(genitive).endswith(("ого", "его")):
            # `абга'зного` -> `абга'зно-`, `больно'го` -> `больно'-`
            result.append(genitive[:-2] + "- A compos")
    return result


def main():
    top = set()
    for line in open(args.frequencies):
        word = line.split("\t")[0]
        if re.fullmatch(r"[а-яё-]+", word) and word != "-":
            top.add(word.replace("ё", "е"))
            if len(top) >= args.top:
                break
    data = json.load(open(args.aot))
    codes = json.load(open(args.gramtab))["gramcodes"]
    aot, aot_forms = set(), set()
    for lemma in data["lemmas"]:
        endings = data["flexia_models"][lemma["f"]]["endings"]
        stem = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
        aot_forms.update((e.get("prefix", "") + stem + e["flexia"]).replace("Ё", "Е") for e in endings)
        pos = codes[data["flexia_models"][lemma["f"]]["endings"][0]["gramcode"][:2]]["p"]
        aot.add((lemma["l"].replace("Ё", "Е"), GROUP.get(pos, pos)))
    # `rare_flexia_lemmas.py`: the lemmas of the new flexia models of fewer than 10 lemmas
    excluded = set()
    if args.exclude:
        for line in list(open(args.exclude))[1:]:
            lemma, pos = line.split("\t")[:2]
            excluded.add((lemma.replace("Ё", "Е"), GROUP.get(pos, pos)))
    counts = Counter()
    with open(args.output, "w") as outp, open(args.report, "w") as report:
        report.write("lemma\tpos\tdecision\tfrequent forms\n")
        for block in open(args.input).read().split("=====\n"):
            lines = [line for line in block.split("\n") if line and not line.startswith(("//", "$"))]
            if not lines:
                continue
            lemma, pos = lines[0].split(" ")[:2]
            group = GROUP.get(pos, pos)
            key = (plain(lemma).upper(), group)
            if key in aot:
                continue
            frequent = sorted({plain(line.split(" ")[0]) for line in lines} & top)
            if len(plain(lemma)) <= 1:
                decision = "one letter"
            elif key in excluded:
                decision = "rare flexia model"
            elif frequent:
                decision = "frequent form"
            elif homonyms := sorted({plain(line.split(" ")[0]).upper() for line in lines if " compos" not in line}
                                    & aot_forms):
                decision = "aot homonym"
                frequent = [h.lower() for h in homonyms]
            else:
                decision = "added"
                header = [line for line in block.split("\n") if line.startswith(("//", "$"))]
                outp.write("=====\n" + "\n".join(header + aot_conventions(lines)) + "\n")
            counts[decision] += 1
            counts[decision + " " + group] += 1
            report.write(f"{plain(lemma)}\t{group}\t{decision}\t{', '.join(frequent)}\n")
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="result/wiktionary_stress.slf")
    parser.add_argument("--output", default="result/new_lemmas.slf")
    parser.add_argument("--report", default="result/new_lemmas.tsv")
    parser.add_argument("--aot", default="../data/Russian/morphs.json")
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--frequencies", default="/home/sokirko/data/flibusta/wordfreq.tsv")
    parser.add_argument("--exclude", help="the lemmas not to add, `result/rare_flexia_lemmas.tsv`")
    parser.add_argument("--top", type=int, default=10000)
    args = parser.parse_args()
    main()
