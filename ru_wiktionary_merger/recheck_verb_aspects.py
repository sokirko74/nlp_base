"""
Rechecks the decisions of `verb_aspects.tsv` that leave a verb perfective only against Wiktionary (Wiktionary gives
the imperfective or both aspects, the decision keeps the perfective of aot; or Wiktionary and the decision are
perfective and aot was biaspectual). The old decisions used the frames `стал/начал + infinitive` and the past gerund;
the forms that only an imperfective verb has were not counted (2026-12-08: `дезорганизуя` 270, `дезорганизующий`
874 in Flibusta, the decision `perf` was wrong). Counted in the corpus (ddc on migalka:17000), made of the 3rd person
plural of Wiktionary (`дезорганизуют`):
- the present active participle (`дезорганизующ...`): a perfective verb has none, the main evidence;
- the present gerund (`дезорганизуя`): an old perfective gerund can look the same (`увидя`), a weaker evidence;
- the number of books among 40 random contexts of the participle and the gerund.
The report is `result/aspect_recheck.tsv`, sorted by the participles; `sent` is the status of the decision of
`compare_decisions.json` (a fix sent to Wiktionary).
"""
import argparse
import csv
import json
import re
import unicodedata
import urllib.parse
import urllib.request

from decisions import read_decisions

DDC = "http://migalka:17000/run_query"


def ddc(query, **kw):
    data = urllib.parse.urlencode(dict(query=query, timeout=120, **kw)).encode()
    return urllib.request.urlopen(DDC, data, timeout=300).read().decode("utf-8", "replace")


def count(query) -> int:
    try:
        return json.loads(ddc(f"count({query})", format="json"))["counts_"][0][0]
    except Exception:
        return 0


def books(query, limit=40):
    """the files of `limit` random hits: `f.fb2-361575-365133/363684.xml.gz`"""
    try:
        raw = ddc(query + " #random", format="text", start=0, limit=limit)
    except Exception:
        return 0, []
    files, examples = set(), []
    for line in raw.split("\n"):
        if "###" not in line:
            continue
        files.add(line.split("###")[0].strip())
        context = re.sub(r"\s+", " ", line.split("###")[-1]).strip()
        m = context.find("&&")
        if len(examples) < 2:
            examples.append(context[max(0, m - 60): m + 50])
    return len(files), examples


def plain(form: str) -> str:
    return unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", form)
                                                 if c not in "́̀")).lower().replace("ё", "е")


def imperfective_forms(third_plural: str):
    """`дезорганизуют` -> the participle regex `^дезорганизующ`, the gerund `дезорганизуя`; `-ся` verbs too"""
    reflexive = third_plural.endswith("ся")
    base = third_plural[:-2] if reflexive else third_plural
    if not re.search(r"[ую]т$|[ая]т$", base):
        return None, None
    stem = base[:-2]
    vowel = base[-2]
    participle = f"/^{stem}{vowel}щ[а-я]*{'с[яь]' if reflexive else ''}$/i"
    gerund_vowel = "а" if stem[-1:] in "жшчщ" else "я"
    gerund = stem + gerund_vowel + ("сь" if reflexive else "")
    return participle, gerund


def main():
    rows = [r for r in csv.DictReader((l for l in open(args.aspects) if not l.startswith("#")), delimiter="\t")]
    selected = []
    for r in rows:
        final = r["aot"] if r["decision"] == "keep" else r["decision"]
        if final == "perf" and ("imperf" in r["wiktionary"] or "imperf" in r["aot"]):
            selected.append(r)
    third = {}
    want = {r["lemma"].lower() for r in selected}
    for line in open(args.verbs):
        article = json.loads(line)
        title = plain(article["title"])
        if title in want and title not in third:
            forms = article.get("generated_forms", {}).get("npst-pl-3") or []
            if forms:
                third[title] = plain(forms[0])
    status = {d["lemma"]: (d["reason"], d["wiktionary_status"]) for d in read_decisions()
              if "aspect" in d.get("comment", "")}
    result = []
    for r in selected:
        lemma = r["lemma"].lower()
        participle, gerund = imperfective_forms(third.get(lemma, ""))
        if participle is None:
            result.append([r["lemma"], r["wiktionary"], r["aot"], r["decision"], "", "", "", "", "no 3pl", ""])
            continue
        n_participle, n_gerund = count(participle), count(f"@{gerund}")
        if not participle.endswith("с[яь]$/i"):
            # the reflexive participles (`дезорганизующийся`) are of the reflexive verb
            n_participle -= count(participle.replace("[а-я]*$/i", "[а-я]*с[яь]$/i"))
        n_books, examples = books(f"{participle} || @{gerund}") if n_participle + n_gerund else (0, [])
        reason, sent = status.get(r["lemma"], ("", ""))
        result.append([r["lemma"], r["wiktionary"], r["aot"], r["decision"], str(n_participle), str(n_gerund),
                       str(n_books), f"{reason} {sent}".strip(), third.get(lemma, ""), " | ".join(examples)])
        print(r["lemma"], n_participle, n_gerund, n_books, flush=True)
    result.sort(key=lambda x: -int(x[4] or 0))
    with open(args.report, "w") as outp:
        outp.write("lemma\twiktionary\taot\tdecision\tpres participles\tpres gerund\tbooks of 40\tdecision in "
                   "compare_decisions\t3pl\texamples\n")
        for row in result:
            outp.write("\t".join(row) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--aspects", default="verb_aspects.tsv")
    parser.add_argument("--verbs", default="result/verbs.jsonl")
    parser.add_argument("--report", default="result/aspect_recheck.tsv")
    args = parser.parse_args()
    main()
