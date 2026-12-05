"""
The lemmas of Wiktionary that aot does not have (no lemma of aot with this spelling and part of speech), if no form of
the paradigm is a form of a lemma of aot (`пятью` the adverb,
`горой` the adverb, `потерпевший` the noun, `расположенный` the adjective: the homonyms of aot forms change the
analysis of the texts of the tests, 12107 lemmas, decision `aot homonym`), except a personal name whose forms are
only forms of names, surnames and patronymics of aot (`Лёшка`: `Лёшек` and the Polish name ЛЕШЕК, 788 lemmas,
2026-12-05, decision `added, name homonym`); one-letter lemmas are left out (the letters are not added,
2026-12-01). There was a filter of the 10000 most frequent forms of Flibusta against the homonyms of frequent words
(`белый` the substantive), removed 2026-12-05: the filter of aot homonyms does it, and the frequent filter left out
the frequent words that aot lacks (`орк`, `эльфийка`, `хрень`, `м-да`). The paradigms are those of `export_slf.py --stress` (`result/wiktionary_stress.slf`: the stress is an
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


PROPER = {"name", "surname", "patr"}


def is_name(lines) -> bool:
    """a personal name: the forms have the grammem `name` (`лёшка N mas,name,sg,nom`)"""
    return "name" in lines[0].split(" ")[-1].split(",")


def main():
    data = json.load(open(args.aot))
    codes = json.load(open(args.gramtab))["gramcodes"]
    aot, aot_forms = set(), set()
    # the forms of aot that are not forms of a name, a surname or a patronymic
    common_forms = set()
    for lemma in data["lemmas"]:
        endings = data["flexia_models"][lemma["f"]]["endings"]
        stem = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
        type_grammems = set(codes[lemma["t"]]["g"]) if lemma.get("t") else set()
        for e in endings:
            form = (e.get("prefix", "") + stem + e["flexia"]).replace("Ё", "Е")
            aot_forms.add(form)
            if not (set(codes[e["gramcode"]]["g"]) | type_grammems) & PROPER:
                common_forms.add(form)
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
        report.write("lemma\tpos\tdecision\taot homonyms\n")
        for block in open(args.input).read().split("=====\n"):
            lines = [line for line in block.split("\n") if line and not line.startswith(("//", "$"))]
            if not lines:
                continue
            lemma, pos = lines[0].split(" ")[:2]
            group = GROUP.get(pos, pos)
            key = (plain(lemma).upper(), group)
            if key in aot:
                continue
            frequent = []
            if len(plain(lemma)) <= 1:
                decision = "one letter"
            elif key in excluded:
                decision = "rare flexia model"
            elif (homonyms := sorted({plain(line.split(" ")[0]).upper() for line in lines if " compos" not in line}
                                     & aot_forms)) and not (is_name(lines) and not set(homonyms) & common_forms):
                decision = "aot homonym"
                frequent = [h.lower() for h in homonyms]
            else:
                decision = "added, name homonym" if homonyms else "added"
                frequent = [h.lower() for h in homonyms]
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
    parser.add_argument("--exclude", help="the lemmas not to add, `result/rare_flexia_lemmas.tsv`")
    args = parser.parse_args()
    main()
