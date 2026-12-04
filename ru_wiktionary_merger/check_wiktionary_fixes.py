"""
Checks the `wiktionary_fix` of the `wiki_error` decisions that change the name of an inflection template
(`загородиться: {{гл ru 4c-т-ся}} → {{гл ru 4c-т-сяСВ}}`): the template of the article, with its parameters, gets the
new name and is expanded with `wikitextprocessor` (the database of `expand_morpho.py`), as MediaWiki would render the
page after the edit. The fix is good if the expanded table has every personal form and imperative of aot for a verb,
every form for a noun (the animacy: `тягач`, accusative `тягачи`), for this lemma (the decision says aot is right). A template variant may read its parameters differently: `4c-т-сяСВ` takes the
alternated stem from `основа1` and the stressed one from `основа2`, `4c-т-ся` the other way round, so renaming the
template alone gives `загоро́ду́сь`.

The report is `result/wiktionary_fixes_check.tsv`: lemma, status (`ok`, `missing`, `no template`), the forms of aot
missing in the expanded table, the new call.
"""
import argparse
import json
import re
import unicodedata

from decisions import read_decisions
from compare_with_aot import TDictionary, read_gramtab, AOT_FOLDER

TEMPLATE_CALL = re.compile(r"\{\{\s*((?:гл|сущ|прил) ru[^|}]*)((?:\|[^{}]*(?:\{\{[^{}]*\}\}[^{}]*)*)*)\}\}", re.S)


def plain(text: str) -> str:
    text = unicodedata.normalize("NFD", text)
    return unicodedata.normalize("NFC", "".join(ch for ch in text if not unicodedata.combining(ch))).replace("ё", "е")


def main():
    from wikitextprocessor import Wtp
    from expand_morpho import DB_PATH
    wtp = Wtp(db_path=DB_PATH, lang_code="ru", project="wiktionary")
    rows = [r for r in read_decisions() if r["reason"] == "wiki_error" and "→ {{" in r["wiktionary_fix"]]
    titles = {r["lemma"].lower() for r in rows}
    pages = {}
    for line in open("tmp/cache/pages.jsonl"):
        page = json.loads(line)
        if page.get("title") in titles:
            pages[page["title"]] = re.sub(r"<!--.*?-->", "", page["text"], flags=re.S)
    gramtab = read_gramtab(AOT_FOLDER)
    aot = TDictionary(AOT_FOLDER, gramtab)
    aot_forms = {}
    for i, lemma in enumerate(aot.lemmas):
        if lemma["l"].lower() in titles:
            # a verb: the personal forms and the imperative; a noun or an adjective: all forms; the obsolete forms
            # of aot and the inclusive imperative (`демобилизуемте`, `образуемтесь`) are not asked of Wiktionary
            obsolete = {form for form, _ in aot.lines(i, arch_only=True)}
            forms = {form.lower() for form, annotation in aot.lines(i) if form not in obsolete
                     and not form.endswith(("МТЕ", "МТЕСЬ")) and (
                         annotation.startswith(("N ", "A ")) or
                         annotation.startswith("V ") and any(g in annotation for g in ("pres", "fut", "imp")))}
            aot_forms.setdefault(lemma["l"].lower(), set()).update(forms)
    with open(args.report, "w") as outp:
        outp.write("lemma\tstatus\tmissing forms of aot\tnew call\n")
        for row in rows:
            title = row["lemma"].lower()
            new_template = re.search(r"→ \{\{([^}]*)\}\}", row["wiktionary_fix"]).group(1).strip()
            match = TEMPLATE_CALL.search(pages.get(title, ""))
            if not match:
                outp.write(f"{row['lemma']}\tno template\t\t\n")
                continue
            # a fix with its own parameters (`{{гл ru 4c-т-сяСВ|основа=загород|основа1=загорож|основа2=загоро́д}}`)
            # replaces them, otherwise the parameters of the article are kept
            call = "{{" + (new_template if "|" in new_template else new_template + match.group(2)) + "}}"
            wtp.start_page(title)
            expanded = plain(re.sub(r"<[^>]+>", " ", wtp.expand(call, timeout=60))).lower()
            words = set(re.findall(r"[а-я-]+", expanded))
            missing = sorted(plain(f) for f in aot_forms.get(title.replace("ё", "е"), set()) if plain(f) not in words)
            status = "ok" if not missing else "missing"
            flat_call = re.sub(r"\s+", " ", call)
            outp.write(f"{row['lemma']}\t{status}\t{', '.join(missing)}\t{flat_call}\n")
            print(row["lemma"], status, ", ".join(missing[:6]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="result/wiktionary_fixes_check.tsv")
    args = parser.parse_args()
    main()
