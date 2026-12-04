"""
The new lemmas of `add_wiki_lemmas.py` whose flexia model is new (aot before the addition has no model with the same
endings and grammatical codes) and has fewer than `--min-lemmas` (10) lemmas: these lemmas are not added (2026-12-04,
a new model needs at least 10 examples). Two passes:
    python add_wiki_lemmas.py; slf_convert --to-mrd --slf result/new_lemmas.slf ...; slf_convert --pack ...
    python rare_flexia_lemmas.py --before tmp/morphs_before_new_lemmas.json
    (restore tmp/morphs_before_new_lemmas.json)
    python add_wiki_lemmas.py --aot tmp/morphs_before_new_lemmas.json --exclude result/rare_flexia_lemmas.tsv; slf_convert ...
The output (`result/rare_flexia_lemmas.tsv`): lemma, part of speech, the number of lemmas of the model, the model.
"""
import argparse
import json
from collections import defaultdict


def endings(model: dict) -> frozenset:
    return frozenset((e["flexia"], e["gramcode"], e.get("prefix", "")) for e in model["endings"])


def main():
    before = {endings(m) for m in json.load(open(args.before))["flexia_models"]}
    data = json.load(open(args.after))
    codes = json.load(open(args.gramtab))["gramcodes"]
    by_model = defaultdict(list)
    for lemma in data["lemmas"]:
        model = data["flexia_models"][lemma["f"]]
        if endings(model) not in before:
            by_model[lemma["f"]].append(lemma["l"])
    count = 0
    with open(args.output, "w") as outp:
        outp.write("lemma\tpos\tmodel lemmas\tmodel\n")
        for model, lemmas in sorted(by_model.items()):
            if len(lemmas) < args.min_lemmas:
                pos = codes[data["flexia_models"][model]["endings"][0]["gramcode"][:2]]["p"]
                for lemma in lemmas:
                    outp.write(f"{lemma}\t{pos}\t{len(lemmas)}\t{model}\n")
                    count += 1
    kept = {m: l for m, l in by_model.items() if len(l) >= args.min_lemmas}
    print(f"{len(by_model)} new models, {len(kept)} with {sum(map(len, kept.values()))} lemmas kept, "
          f"{count} lemmas of {len(by_model) - len(kept)} rare models excluded")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--before", default="tmp/morphs_before_new_lemmas.json")
    parser.add_argument("--after", default="../data/Russian/morphs.json")
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--min-lemmas", type=int, default=10)
    parser.add_argument("--output", default="result/rare_flexia_lemmas.tsv")
    args = parser.parse_args()
    main()
