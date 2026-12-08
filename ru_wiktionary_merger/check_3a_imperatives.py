"""
The imperative of the verbs of type 3a (`-нуть`, the stress on the stem). Wiktionary has two variants of the template:
`гл ru 3a...` gives `-и` (`крикни`), `гл ru 3a-г...` gives `-ь` (`сунь`). The letter `г` is not explained by
Wiktionary; by the data it marks a vowel before `-нуть` (117 articles of `3a-г` have a vowel, 4 a consonant; 620
of `3a` a consonant, 66 a vowel): a stressed stem with one consonant before the ending makes `-ь` (Zaliznyak). The
70 exceptions (a vowel with `3a`, a consonant with `3a-г`) are checked: the imperative of the expanded template of the
article, the imperative of aot, the corpus counts of both variants (ddc on migalka:17000), the decisions of
`compare_decisions.json`. The report is `result/3a_imperatives.tsv`.
"""
import json
import re
import unicodedata
import urllib.parse
import urllib.request

from decisions import read_decisions

DDC = "http://migalka:17000/run_query"
VOWELS = set("аеёиоуыэюя")


def ddc_count(query) -> int:
    data = urllib.parse.urlencode(dict(query=f"count({query})", timeout=120, format="json")).encode()
    try:
        return json.loads(urllib.request.urlopen(DDC, data, timeout=300).read().decode())["counts_"][0][0]
    except Exception:
        return 0


def plain(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    return unicodedata.normalize("NFC", "".join(c for c in s if c not in "́̀")).lower()


def main():
    from wikitextprocessor import Wtp
    from expand_morpho import DB_PATH
    wtp = Wtp(db_path=DB_PATH, lang_code="ru", project="wiktionary")
    articles = []
    for line in open("tmp/cache/pages.jsonl"):
        page = json.loads(line)
        text = page.get("text", "")
        if "{{гл ru 3a" not in text or "{{-ru-}}" not in text:
            continue
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        m = re.search(r"\{\{гл ru (3a[^|}\n]*)\s*((?:\|[^{}]*(?:\{\{[^{}]*\}\}[^{}]*)*)*)\}\}", text)
        if not m:
            continue
        name = m.group(1).strip()
        stem = re.search(r"основа\s*=\s*([^|\n}]*)", m.group(2))
        if not stem:
            continue
        s = plain(stem.group(1).strip())
        if not s.endswith("н"):
            continue
        vowel = s[-2:-1] in VOWELS
        if vowel == ("-г" in name):
            continue
        articles.append((page["title"], name, m.group(0)))
    decisions = {d["lemma"]: d for d in read_decisions()}
    data = json.load(open("../data/Russian/morphs.json"))
    codes = json.load(open("../data/Russian/gramtab.json"))["gramcodes"]
    aot = {}
    for lemma in data["lemmas"]:
        endings = data["flexia_models"][lemma["f"]]["endings"]
        stem = lemma["l"][:len(lemma["l"]) - len(endings[0]["flexia"])]
        imp = [stem + e["flexia"] for e in endings
               if {"imp", "2p", "sg"} <= set(codes[e["gramcode"]]["g"]) and "arch" not in codes[e["gramcode"]]["g"]]
        if imp:
            aot.setdefault(lemma["l"].lower(), set()).update(f.lower() for f in imp)
    rows = []
    for title, name, call in articles:
        wtp.start_page(title)
        expanded = plain(re.sub(r"<[^>]+>", " ", wtp.expand(call, timeout=60)))
        words = set(re.findall(r"[а-яё-]+", expanded))
        reflexive = title.endswith("ся")
        root = title[:-5] if reflexive else title[:-3]  # `всунуть` -> `всун`, `насунуться` -> `насун`
        suffix = "ся" if reflexive else ""
        variants = {"и": root + ("ись" if reflexive else "и"), "ь": root + "ь" + suffix}
        variants_pl = {"и": root + "ите" + ("сь" if reflexive else ""), "ь": root + "ьте" + ("сь" if reflexive else "")}
        template = "ь" if variants["ь"] in words else "и" if variants["и"] in words else "?"
        aot_forms = aot.get(title.replace("ё", "е"), set()) | aot.get(title, set())
        aot_kind = ",".join(sorted(k for k, v in variants.items() if v.replace("ё", "е") in {f.replace("ё", "е") for f in aot_forms})) or "-"
        counts = {k: ddc_count(f"@{v}") + ddc_count(f"@{variants_pl[k]}") for k, v in variants.items()}
        d = decisions.get(title.upper().replace("Ё", "Е")) or decisions.get(title.upper())
        decision = f"{d['reason']}: {d['wiktionary_fix'][:60]}" if d and "imperative" in d.get("comment", "") else ""
        rows.append((title, name, template, aot_kind, str(counts["ь"]), str(counts["и"]), variants["ь"], variants["и"],
                     decision.replace("\n", " ")))
        print(*rows[-1][:8], flush=True)
    with open("result/3a_imperatives.tsv", "w") as outp:
        outp.write("verb\ttemplate\ttemplate imperative\taot imperative\tcorpus -ь(те)\tcorpus -и(те)\t-ь\t-и\tdecision\n")
        for row in rows:
            outp.write("\t".join(row) + "\n")


if __name__ == "__main__":
    main()
