"""
The agreement of the dictionary of aot with the dictionary of Wiktionary on a text: how fast the differences go down.

Both dictionaries analyze the word forms of a fixed text with the same lemmatizer (TestLem, no Mapost, no syntax):
- aot: the binary dictionary of `Dicts/Morph/Russian` (built by `BinDicts` from `../data/Russian/morphs.json`);
- Wiktionary: the binary dictionary built here from `result/mrd` (`export_slf.py` + `slf_convert --to-mrd`, the
  participles are in the paradigms of verbs, the personal names have `name`) with the plug noun НЕУБИВАЙМЕНЯ that
  `morph_gen` needs for the prediction.

The text is a list of word forms with their frequencies (`agreement/chekhov_forms.tsv`: 21 stories of Chekhov, see
README), lowercase, the case does not change the result of the lemmatizer. A reading is a lemma, a part of speech and
the grammems of a form; `ё` is `е`; the grammems that the dictionary of Wiktionary never has are dropped: the
obsolete forms (`арх`), the interrogative and demonstrative words (`вопр`, `указат`: `как`, `так`), the impersonal
verbs (`безл`); the composite forms (`композ`) are not compared, a patronymic of aot (a form of the name: `Ивановны` of ИВАН) gets
the lemma of the nominative patronymic of the paradigm with the longest common prefix (ИВАНОВНА, `Иваныча`: ИВАНЫЧ),
as in Wiktionary, of the type grammems only the animacy, the aspect, the transitivity and `фам` are compared (aot has `кач`,
`дфст`, `лок` that Wiktionary does not give). The transitivity of the impersonal verbs of aot (`хотелось`: `безл`) is
not compared, aot gives it inconsistently. A word form is:
- `equal`: the same readings;
- `explained`: different readings, every lemma of the differing ones has a decision in `compare_decisions.json`
  (a convention, a form missing in Wiktionary, an error of Wiktionary);
- `differ`: other different readings (`aot_more`: the readings of Wiktionary are a part of those of aot,
  `wiki_more`: the reverse, `mixed`);
- `only_aot`, `only_wiki`: the word is in one dictionary only (the other predicts it) and the readings differ; a
  predicted word with the same readings is `equal` (since 2026-12-03, `Лаевский`);
- `unknown`: neither has it.
The main number is the share of the differing tokens (`differ` + `only_aot` + `only_wiki`) of all tokens; the same by
word forms. The second number is the difference after the choice of one reading: an ideal disambiguation chooses the
right reading, it is the same in both dictionaries if they have a common reading, so a word form differs after the
choice only if its readings (found or predicted) have nothing in common (`только` ADV in Wiktionary and
PARTICLE in aot); a rare homonym (`По` the surname) does not count there. The forms are in
`result/agreement_<text>_after_choice.tsv`. A line is appended to `chekhov_metrics.tsv`, the differing forms are in `result/agreement_<text>.tsv`.
"""
import argparse
import csv
import datetime
import json
import os
import shutil
import subprocess
from collections import Counter, defaultdict
from decisions import DECISIONS_PATH, read_decisions

RML = os.environ.get("RML", os.path.expanduser("~/proj/RML"))
BUILD = os.path.join(RML, "build/Source/nlp_base")
POS_GROUP = {"С": "N", "П": "A", "КР_ПРИЛ": "A", "Г": "V", "ИНФИНИТИВ": "V", "ПРИЧАСТИЕ": "V", "ДЕЕПРИЧАСТИЕ": "V",
             "КР_ПРИЧАСТИЕ": "V", "МС": "PRON", "МС-П": "PA", "МС-ПРЕДК": "P_PRED", "ЧИСЛ": "NUM",
             "ЧИСЛ-П": "ORD_NUM", "Н": "ADV", "ПРЕДК": "PRED", "ПРЕДЛ": "PREP", "ПОСЛ": "POSL", "СОЮЗ": "CONJ",
             "МЕЖД": "INT", "ВВОДН": "INP", "ФРАЗ": "COLLOC", "ЧАСТ": "PARTICLE"}
KEPT_TYPE_GRAMMEMS = {"од", "но", "св", "нс", "пе", "нп", "фам"}
# the grammems of forms that the dictionary of Wiktionary never has (it has no such category): the interrogative and
# demonstrative adverbs and pronouns (`как`, `так`), the impersonal verbs, the obsolete forms
DROPPED_GRAMMEMS = {"вопр", "указат", "безл", "арх", ""}


def build_wiki_dictionary(folder: str):
    mrd = os.path.join(folder, "mrd")
    if os.path.exists(mrd):
        shutil.rmtree(mrd)
    shutil.copytree("result/mrd", mrd)
    plug = os.path.join(folder, "plug.slf")
    with open(plug, "w") as outp:
        outp.write("неубивайменя N mas,fem,neu,sg,pl,nom,gen,dat,acc,ins,prp\n")
    subprocess.run([os.path.join(BUILD, "slf_convert/slf_convert"), "--to-mrd", "--slf", plug, "--mwz",
                    os.path.join(mrd, "project.mwz"), "--user", "wiktionary"], check=True, capture_output=True)
    binary = os.path.join(folder, "bin")
    os.makedirs(binary, exist_ok=True)
    subprocess.run([os.path.join(BUILD, "morph_gen/morph_gen"), "--input", "project.mwz", "--output-folder",
                    os.path.abspath(binary), "--postfix-len", "5", "--min-freq", "3"], cwd=mrd, check=True,
                   capture_output=True)
    return binary


def patronymic_lemmas(morphs_path: str, gramtab_path: str):
    """
    aot gives a patronymic as a form of the name (`Ивановны`: ИВАН, `отч,жр,рд,ед`), Wiktionary as a lemma
    (ИВАНОВНА). name lemma -> the nominative singular patronymics of its paradigm (`ИВАНОВИЧ`, `ИВАНЫЧ`, `ИВАНОВНА`).
    """
    data = json.load(open(morphs_path))
    codes = json.load(open(gramtab_path))["gramcodes"]
    flexia = data["flexia_models"]
    nominative = {}
    for model_no, model in enumerate(flexia):
        endings = [e["flexia"] for e in model["endings"]
                   if {"patr", "nom", "sg"} <= set(codes[e["gramcode"][:2]]["g"])]
        if endings:
            nominative[model_no] = endings
    result = defaultdict(set)
    for lemma in data["lemmas"]:
        if lemma["f"] in nominative and "n" not in lemma:
            endings = flexia[lemma["f"]]["endings"]
            base = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
            result[lemma["l"].replace("Ё", "Е")].update((base + ending).replace("Ё", "Е") for ending in nominative[lemma["f"]])
    return result


def patronymic_lemma(form: str, candidates) -> str:
    """the nominative patronymic with the longest common prefix: `ИВАНЫЧА` -> ИВАНЫЧ, `ИВАНОВНЫ` -> ИВАНОВНА"""
    return max(sorted(candidates), key=lambda c: len(os.path.commonprefix([c, form])))


# the impersonal verbs (`хотелось`: `безл,нс,прш`): `export_slf.py` writes the verbs that Wiktionary calls
# `безличный` as aot does; aot gives the transitivity of impersonal verbs inconsistently (ХОТЕТЬСЯ none,
# ЗАХОТЕТЬСЯ `нп`), so it is not compared for the verbs that aot marks `безл`
IMPERSONAL = set()
IMPERSONAL_DROPPED = {"нп", "пе"}


def normalize_impersonal(readings):
    return {(lemma, pos, frozenset(grammems - IMPERSONAL_DROPPED) if lemma in IMPERSONAL and pos == "Г" else grammems)
            for lemma, pos, grammems in readings}


def lemmatize(forms_path: str, out_path: str, morph_folder=None, patronymics=None):
    command = [os.path.join(BUILD, "test_lem/TestLem"), "--input", forms_path, "--output", out_path,
               "--language", "Russian", "--echo", "--no-ids", "--sort"]
    if morph_folder:
        command += ["--morph-folder", morph_folder]
    subprocess.run(command, check=True, capture_output=True)
    result, word = {}, None
    for line in open(out_path):
        line = line.rstrip("\n")
        if not line:
            continue
        if not line.startswith("\t"):
            word, line = line.split("\t", 1)
            result[word] = (set(), False)
            if not line.strip():
                # no reading at all (`армяшки-то`)
                continue
        # `+ В ПРЕДЛ  `: the empty grammems of an unchangeable word end the line
        fields = line.lstrip("\t").split(" ") + ["", ""]
        sign, lemma, pos, type_grammems, form_grammems = fields[:5]
        readings, found = result[word]
        kept_type = {g for g in type_grammems.split(",") if g in KEPT_TYPE_GRAMMEMS}
        for grammems in form_grammems.split(";"):
            if "безл" in grammems.split(","):
                IMPERSONAL.add(lemma.replace("Ё", "Е"))
            grammems = set(grammems.split(",")) - DROPPED_GRAMMEMS
            if "композ" in grammems:
                continue
            reading_lemma = lemma
            if "отч" in grammems:
                # the patronymic of aot is a lemma of its own, as in Wiktionary
                name = lemma.replace("Ё", "Е")
                if not patronymics or name not in patronymics:
                    continue
                reading_lemma = patronymic_lemma(word.upper().replace("Ё", "Е"), patronymics[name])
                grammems -= {"отч", "разг"}
                kept_type_here = kept_type - {"фам"}
                readings.add((reading_lemma.replace("Ё", "Е"), pos, frozenset(grammems | kept_type_here)))
                continue
            readings.add((reading_lemma.replace("Ё", "Е"), pos, frozenset(grammems | kept_type)))
        result[word] = (readings, found or sign == "+")
    return result


def main():
    forms = [(row[0], int(row[1])) for row in csv.reader(open(args.text), delimiter="\t")]
    work = os.path.abspath(args.work)
    os.makedirs(work, exist_ok=True)
    forms_path = os.path.join(work, "forms.txt")
    with open(forms_path, "w") as outp:
        outp.write("\n".join(form for form, _ in forms) + "\n")
    wiki_folder = build_wiki_dictionary(work)
    patronymics = patronymic_lemmas(args.aot_morphs, args.gramtab)
    aot = lemmatize(forms_path, os.path.join(work, "aot.lem"), args.aot_folder, patronymics)
    wiki = lemmatize(forms_path, os.path.join(work, "wiki.lem"), wiki_folder)
    aot = {form: (normalize_impersonal(readings), found) for form, (readings, found) in aot.items()}
    wiki = {form: (normalize_impersonal(readings), found) for form, (readings, found) in wiki.items()}
    decided = set()
    for row in read_decisions(args.decisions):
        decided.add((row["lemma"].replace("Ё", "Е"), row["pos"]))

    tokens, types = Counter(), Counter()
    choice_tokens = choice_types = 0
    differing, differing_choice = [], []
    for form, count in forms:
        (a_readings, a_found), (w_readings, w_found) = aot.get(form, (set(), False)), wiki.get(form, (set(), False))
        # a word that one dictionary predicts is compared by its readings too (`Лаевский`: the surname of aot and
        # the predicted adjective of Wiktionary are the same reading); `only_aot`, `only_wiki` are the words with
        # different readings that one dictionary does not know
        if not a_found and not w_found:
            kind = "unknown"
        elif a_readings == w_readings:
            kind = "equal"
        else:
            lemmas = {(lemma, POS_GROUP.get(pos, pos)) for lemma, pos, _ in a_readings ^ w_readings}
            if lemmas <= decided:
                kind = "explained"
            elif not w_found:
                kind = "only_aot"
            elif not a_found:
                kind = "only_wiki"
            elif w_readings < a_readings:
                kind = "aot_more"
            elif a_readings < w_readings:
                kind = "wiki_more"
            else:
                kind = "mixed"
        tokens[kind] += count
        types[kind] += 1
        # an ideal disambiguation chooses one reading: the dictionaries differ if they have no common reading
        if kind in ("only_aot", "only_wiki", "aot_more", "wiki_more", "mixed") and not a_readings & w_readings:
            choice_tokens += count
            choice_types += 1
            differing_choice.append((count, form, kind))
        if kind not in ("equal", "unknown"):
            def show(readings):
                grouped = defaultdict(list)
                for lemma, pos, grammems in sorted(readings, key=lambda r: (r[0], r[1], sorted(r[2]))):
                    grouped[(lemma, pos)].append(",".join(sorted(grammems)))
                return " | ".join(f"{lemma} {pos} {';'.join(g)}" for (lemma, pos), g in grouped.items())
            differing.append((count, form, kind, show(a_readings - w_readings), show(w_readings - a_readings)))

    differ_kinds = ("aot_more", "wiki_more", "mixed", "only_aot", "only_wiki")
    total_tokens, total_types = sum(tokens.values()), sum(types.values())
    token_share = sum(tokens[k] for k in differ_kinds) / total_tokens
    type_share = sum(types[k] for k in differ_kinds) / total_types
    choice_token_share, choice_type_share = choice_tokens / total_tokens, choice_types / total_types
    name = os.path.splitext(os.path.basename(args.text))[0]
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    new_file = not os.path.exists(args.metrics)
    with open(args.metrics, "a") as outp:
        columns = ["equal", "explained"] + list(differ_kinds) + ["unknown"]
        if new_file:
            outp.write("date\tcommit\ttext\ttokens\tforms\tdiffer_tokens\tdiffer_forms\t"
                       "differ_tokens_after_choice\tdiffer_forms_after_choice\t" +
                       "\t".join(f"{c}_tokens" for c in columns) + "\t" + "\t".join(f"{c}_forms" for c in columns) + "\n")
        outp.write("\t".join([datetime.date.today().isoformat(), commit, name, str(total_tokens), str(total_types),
                              f"{100 * token_share:.2f}%", f"{100 * type_share:.2f}%",
                              f"{100 * choice_token_share:.2f}%", f"{100 * choice_type_share:.2f}%"] +
                             [str(tokens[c]) for c in columns] + [str(types[c]) for c in columns]) + "\n")
    with open(f"result/agreement_{name}.tsv", "w") as outp:
        outp.write("count\tform\tkind\tonly aot\tonly wiki\n")
        for row in sorted(differing, key=lambda r: -r[0]):
            outp.write("\t".join(map(str, row)) + "\n")
    with open(f"result/agreement_{name}_after_choice.tsv", "w") as outp:
        outp.write("count\tform\tkind\tonly aot\tonly wiki\n")
        rows = {row[1]: row for row in differing}
        for count, form, kind in sorted(differing_choice, key=lambda r: -r[0]):
            outp.write("\t".join(map(str, rows[form])) + "\n")
    print(f"{name}: {total_tokens} tokens, {total_types} forms; differing tokens {100 * token_share:.2f}%, "
          f"forms {100 * type_share:.2f}%; after the choice of one reading: tokens {100 * choice_token_share:.2f}%, "
          f"forms {100 * choice_type_share:.2f}%")
    for kind in ("equal", "explained") + differ_kinds + ("unknown",):
        print(f"  {kind}\t{tokens[kind]}\t{100 * tokens[kind] / total_tokens:.2f}%\t{types[kind]} forms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", default="agreement/chekhov_forms.tsv", help="word forms with frequencies")
    parser.add_argument("--aot-folder", default=None, help="the binary aot dictionary, default: that of RML")
    parser.add_argument("--decisions", default=DECISIONS_PATH)
    parser.add_argument("--aot-morphs", default="../data/Russian/morphs.json", help="the patronymics of aot")
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--metrics", default="chekhov_metrics.tsv")
    parser.add_argument("--work", default="tmp/agreement")
    args = parser.parse_args()
    main()
