"""
Removes the superlatives in -ейший/-айший of aot that the corpus does not have (`зеркальнейший`, `хозяйственнейший`,
`фиолетовейший`, `рыхлейший`).

aot has the synthetic superlative (`A superl`: `богатейший`, `наиподробнейший`) for 522 adjectives, Wiktionary gives
it for none, so its silence is not a voice. The decisions are in `superl_only_aot.tsv`; the voices: aot, the frequency
of the superlative forms without homographs in the ddc server on migalka (Flibusta with >= 3 ratings, the books of
Russian writers with a Wikipedia article, Wikipedia; `простейшие`, the organisms, and the title `Светлейший` are not
counted), the contexts of the forms with the frequency 1-4, as for the comparatives of aot only.
- remove (13): no form in the corpus: `зеркальнейший`, `непререкаемейший`, `добровольнейший`, `хозяйственнейший`,
  `загорелейший`, `бурейший`, `неграмотнейший`, `вихрастейший`, `задумчивейший`, `досрочнейший`, `худощавейший`,
  `рыхлейший`, `фиолетовейший`;
- keep: the frequency >= 5 (485: `богатейший`, `милейший` 23620, `правейший`: `правейший кадет` of the memoirs that
  a smaller corpus did not have), the contexts show the superlative (24: `первобытный, животнейший ужас`,
  `озорнейший гоголевский рассказ`, `родственнейшею из душ`).
All superlative forms of such an adjective are removed, also those with `наи-`.

The result should be saved by `slf_convert --to-mrd` with an empty slf file.
"""
import argparse
import json
from collections import Counter


def main():
    with open(args.input) as inp:
        data = json.load(inp)
    codes = json.load(open(args.gramtab))["gramcodes"]
    removed = set()
    for line in open(args.decisions):
        parts = line.rstrip("\n").split("\t")
        if not line.startswith(("#", "lemma\t")) and parts[3] == "remove":
            removed.add(parts[0])
    flexia, accents = data["flexia_models"], data["accent_models"]

    def is_superlative(gramcode: str) -> bool:
        value = codes[gramcode[:2]]
        return value["p"] == "A" and "superl" in value["g"]

    counts = Counter()
    report = []
    for lemma in data["lemmas"]:
        if lemma["l"] not in removed or "n" in lemma:
            continue
        endings = flexia[lemma["f"]]["endings"]
        if codes[endings[0]["gramcode"][:2]]["p"] != "A":
            continue
        pairs = list(zip(endings, accents[lemma["a"]]))
        kept = [(e, a) for e, a in pairs if not is_superlative(e["gramcode"])]
        if len(kept) == len(pairs):
            continue
        base = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
        model = {"endings": [e for e, _ in kept]}
        if model in flexia:
            lemma["f"] = flexia.index(model)
        else:
            lemma["f"] = len(flexia)
            flexia.append(model)
        accent_model = [a for _, a in kept]
        if accent_model in accents:
            lemma["a"] = accents.index(accent_model)
        else:
            lemma["a"] = len(accents)
            accents.append(accent_model)
        counts["adjectives"] += 1
        counts["forms"] += len(pairs) - len(kept)
        removed_forms = sorted({e.get("prefix", "") + base + e["flexia"] for e, _ in pairs
                                if is_superlative(e["gramcode"])})
        report.append((lemma["l"], " ".join(removed_forms)))
    counts["decisions not applied"] = len(removed - {r[0] for r in report})
    with open(args.output, "w") as outp:
        json.dump(data, outp, ensure_ascii=False)
    with open(args.report, "w") as outp:
        outp.write("lemma\tremoved forms\n")
        for row in report:
            outp.write("\t".join(row) + "\n")
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--decisions", default="superl_only_aot.tsv")
    parser.add_argument("--report", default="result/aot_superlatives_removed.tsv")
    args = parser.parse_args()
    main()
