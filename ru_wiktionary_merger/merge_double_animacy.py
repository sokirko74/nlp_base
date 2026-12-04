"""
Nouns of double animacy: the index of Zaliznyak in Wiktionary gives both animacies (`микроб`: `мо//м, 1a`,
`бацилла`: `ж//жо 1a`), both accusatives are right (`выделили микробов` and `микробы`). aot gives such a noun one
lemma with the type grammems `anim,inanim` (БАКТЕРИЯ: the accusative plural `бактерии` and `бактерий`), the user
decided 2026-12-04 to follow Wiktionary:
- a pair of aot lemmas, `anim` and `inanim`, with the same forms apart from the accusative (МИКРОБ, БАЦИЛЛА, АНАЭРОБ)
  becomes one lemma `anim,inanim`: the animate lemma gets the accusatives of the inanimate one with their stress, the
  inanimate lemma is removed; only the words of a Wiktionary article with double animacy are merged, the other
  735 pairs of aot are homonyms (БОЕВИК the film and the fighter: two articles in Wiktionary) or not confirmed;
- a lemma with both accusatives already (МАЙНЕР of `add_wiki_lemmas.py`, `anim`) gets the type `anim,inanim`;
- an animate lemma of `ADD_INANIMATE` (decided by the user) gets the inanimate accusative, equal to the nominative,
  and the type `anim,inanim`: СОБАКА, the sign `@` (`замените в адресах все собаки на точки`).
The endings are appended at the end of a model: `slf_convert --pack` sorts them.
    python merge_double_animacy.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
    slf_convert --pack --mwz ../data/Russian/project.mwz
The report: `result/double_animacy.tsv` (lemma, action, the Wiktionary index).
"""
import argparse
import json
from collections import defaultdict

from src.slf import double_animacy

PROPER = {"name", "surname", "geo", "patr", "org"}
# animate in aot, both in Wiktionary: the inanimate accusative is added (the user decided 2026-12-04)
ADD_INANIMATE = {"СОБАКА"}


def main():
    data = json.load(open(args.input))
    codes = json.load(open(args.gramtab))["gramcodes"]
    both = next(code for code, v in codes.items() if not v["p"] and set(v["g"]) == {"anim", "inanim"})
    flexia, accents = data["flexia_models"], data["accent_models"]

    def grammems(code):
        return set(codes[code]["g"])

    wiktionary = {}
    for line in open(args.nouns):
        article = json.loads(line)
        if double_animacy(article["morpho"]):
            morpho = article["morpho"]
            index = (morpho.get("alternate") or {}).get("index") or morpho.get("info", {}).get("2", "")
            wiktionary[article["title"].upper().replace("Ё", "Е")] = index

    by_lemma = defaultdict(list)
    for i, lemma in enumerate(data["lemmas"]):
        endings = flexia[lemma["f"]]["endings"]
        if codes[endings[0]["gramcode"]]["p"] != "N" or "n" in lemma:
            continue
        if lemma.get("t") and grammems(lemma["t"]) & PROPER or any(grammems(e["gramcode"]) & PROPER for e in endings):
            continue
        if lemma["l"].replace("Ё", "Е") in wiktionary:
            by_lemma[lemma["l"]].append(i)

    def animacy(lemma):
        g = grammems(lemma["t"]) if lemma.get("t") else set()
        return "both" if {"anim", "inanim"} <= g else "anim" if "anim" in g else "inanim" if "inanim" in g else ""

    def without_accusative(lemma):
        return {(e["flexia"], e["gramcode"]) for e in flexia[lemma["f"]]["endings"] if "acc" not in grammems(e["gramcode"])}

    def has_both_accusatives(lemma):
        endings = flexia[lemma["f"]]["endings"]
        for number in ("sg", "pl"):
            def forms(case):
                return {e["flexia"] for e in endings if {case, number} <= grammems(e["gramcode"])}
            acc, nom, gen = forms("acc"), forms("nom"), forms("gen")
            if acc & nom and acc & gen and nom != gen:
                return True
        return False

    removed, report = set(), []
    for word, indices in sorted(by_lemma.items()):
        lemmas = [data["lemmas"][i] for i in indices]
        animate = [i for i in indices if animacy(data["lemmas"][i]) == "anim"]
        inanimate = [i for i in indices if animacy(data["lemmas"][i]) == "inanim"]
        pair = next(((a, b) for a in animate for b in inanimate
                     if without_accusative(data["lemmas"][a]) == without_accusative(data["lemmas"][b])), None)
        index = wiktionary[word.replace("Ё", "Е")]
        if pair:
            a, b = (data["lemmas"][i] for i in pair)
            model = [dict(e) for e in flexia[a["f"]]["endings"]]
            stress = list(accents[a["a"]]) if a["a"] < len(accents) else None
            b_stress = accents[b["a"]] if b["a"] < len(accents) else None
            present = {(e["flexia"], e["gramcode"]) for e in model}
            for k, e in enumerate(flexia[b["f"]]["endings"]):
                if "acc" in grammems(e["gramcode"]) and (e["flexia"], e["gramcode"]) not in present:
                    model.append(dict(e))
                    if stress is not None:
                        stress.append(b_stress[k] if b_stress else 255)
            flexia.append({"endings": model})
            a["f"] = len(flexia) - 1
            if stress is not None:
                accents.append(stress)
                a["a"] = len(accents) - 1
            a["t"] = both
            removed.add(pair[1])
            report.append((word, "merged", index))
        elif word in ADD_INANIMATE and [animacy(lemma) for lemma in lemmas] == ["anim"]:
            lemma = lemmas[0]
            model = [dict(e) for e in flexia[lemma["f"]]["endings"]]
            stress = list(accents[lemma["a"]]) if lemma["a"] < len(accents) else None
            present = {(e["flexia"], e["gramcode"]) for e in model}
            for e in list(model):
                g = grammems(e["gramcode"])
                if "acc" not in g:
                    continue
                # the inanimate accusative is the nominative in the plural and in the masculine singular of the 2nd
                # declension; `собаку`, `мужчину` (-а/-я) do not depend on the animacy
                if "sg" in g and not ("mas" in g and not lemma["l"].endswith(("А", "Я"))):
                    continue
                need = (g & {"sg", "pl", "mas", "fem", "neu"}) | {"nom"}
                for k, nom in enumerate(list(model)):
                    if need <= grammems(nom["gramcode"]) and (nom["flexia"], e["gramcode"]) not in present:
                        model.append({"flexia": nom["flexia"], "gramcode": e["gramcode"]})
                        present.add((nom["flexia"], e["gramcode"]))
                        if stress is not None:
                            stress.append(stress[k])
            flexia.append({"endings": model})
            lemma["f"] = len(flexia) - 1
            if stress is not None:
                accents.append(stress)
                lemma["a"] = len(accents) - 1
            lemma["t"] = both
            report.append((word, "inanimate accusative added", index))
        else:
            for lemma in lemmas:
                if animacy(lemma) in ("anim", "inanim") and has_both_accusatives(lemma):
                    lemma["t"] = both
                    report.append((word, "anim,inanim", index))
                    break
            else:
                kinds = ",".join(sorted(animacy(lemma) or "?" for lemma in lemmas))
                report.append((word, f"not changed ({kinds})", index))
    data["lemmas"] = [lemma for i, lemma in enumerate(data["lemmas"]) if i not in removed]
    if not args.dry_run:
        with open(args.output, "w") as outp:
            json.dump(data, outp, ensure_ascii=False)
    with open(args.report, "w") as outp:
        outp.write("lemma\taction\twiktionary index\n")
        for row in report:
            outp.write("\t".join(row) + "\n")
    for row in report:
        print("\t".join(row))
    print(f"{sum(1 for r in report if r[1] == 'inanimate accusative added')} got the inanimate accusative, "
          f"{sum(1 for r in report if r[1] == 'merged')} merged, "
          f"{sum(1 for r in report if r[1] == 'anim,inanim')} got anim,inanim, {len(removed)} lemmas removed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--nouns", default="result/nouns.jsonl")
    parser.add_argument("--report", default="result/double_animacy.tsv")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    main()
