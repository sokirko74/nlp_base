"""
Checks the `wiktionary_fix` of the `wiki_error` decisions that change the name of an inflection template
(`загородиться: {{гл ru 4c-т-ся}} → {{гл ru 4c-т-сяСВ}}`): the template of the article, with its parameters, gets the
new name and is expanded with `wikitextprocessor` (the database of `expand_morpho.py`), as MediaWiki would render the
page after the edit. The fix is good if the expanded table has every personal form and imperative of aot for a verb,
every form for a noun (the animacy: `тягач`, accusative `тягачи`), for this lemma (the decision says aot is right). A template variant may read its parameters differently: `4c-т-сяСВ` takes the
alternated stem from `основа1` and the stressed one from `основа2`, `4c-т-ся` the other way round, so renaming the
template alone gives `загоро́ду́сь`.

Also the fixes of a parameter (`добавить |2в=1`, `добавить |НП=1`) are checked. With `--write` the fix of a decision
not sent yet becomes the whole new template with all parameters of the article, one per line, ready to be pasted
(`загородиться: заменить шаблон на {{гл ru 4c-т-сяСВ |основа=... }}`), the short fix stays in parentheses.

A form with `й` after a consonant is broken (`закли́нйся`: `{{гл ru 4a-сяСВ}}` without the mark of the imperative
`-ь`). The report is `result/wiktionary_fixes_check.tsv`: lemma, status (`ok`, `missing`, `broken`, `no template`), the forms of aot
missing in the expanded table, the new call.
"""
import argparse
import json
import re
import unicodedata

from decisions import read_decisions, write_decisions
from compare_with_aot import TDictionary, read_gramtab, AOT_FOLDER

TEMPLATE_CALL = re.compile(r"\{\{\s*((?:гл|сущ|прил) ru[^|}]*)((?:\|[^{}]*(?:\{\{[^{}]*\}\}[^{}]*)*)*)\}\}", re.S)


FULL_MARK = ": заменить шаблон на\n"
BROKEN_FORM = re.compile(r"[бвгджзклмнпрстфхцчшщ]й")
# `добавить |2в=1`, `добавить |НП=1`, `|2в= → |2в=1`
REMOVED_PARAMETER = re.compile(r"(?:снять|убрать)\s*\|([^=|\s]+)")
PARAMETER_FIX = re.compile(r"(?:добавить|→)\s*\|([^=|\s]+)\s*=\s*([^\s,;()|]*)")


def split_parameters(text: str):
    """`|основа=загород |слоги={{по-слогам|за|го}}` -> [(основа, загород), (слоги, {{по-слогам|за|го}})]"""
    parts, depth, current = [], 0, ""
    for i, ch in enumerate(text):
        if text.startswith("{{", i):
            depth += 1
        elif text.startswith("}}", i) and depth:
            depth -= 1
        if ch == "|" and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += ch
    parts.append(current)
    result = []
    for part in parts[1:]:
        key, sep, value = part.partition("=")
        result.append((key.strip(), value.strip()) if sep else ("", part.strip()))
    return result


def full_call(name: str, parameters: str, fix: str) -> str:
    """
    The template of the article after the fix, with all its parameters, one per line as in the articles: the name
    of the template from `→ {{...}}`, the parameters of the fix (in its template or `добавить |2в=1`) replace or
    are added to those of the article.
    """
    params = split_parameters(parameters)
    new = re.search(r"→ \{\{([^}|]*)((?:\|[^}]*)?)\}\}", fix)
    changes = []
    if new:
        name = new.group(1).strip()
        changes += [(k, v) for k, v in split_parameters(new.group(2)) if k]
    changes += [(m.group(1), m.group(2)) for m in PARAMETER_FIX.finditer(fix)]
    for key, value in changes:
        if any(k == key for k, _ in params):
            params = [(k, value if k == key else v) for k, v in params]
        else:
            params.append((key, value))
    # `снять |безличный=1`: the parameter is removed
    removed = {m.group(1) for m in REMOVED_PARAMETER.finditer(fix)}
    params = [(k, v) for k, v in params if k not in removed]
    lines = [f"|{k}={v}" if k else f"|{v}" for k, v in params]
    return "{{" + name + ("\n" + "\n".join(lines) if lines else "") + "\n}}"


def plain(text: str) -> str:
    # only the stress marks are removed: the breve of `й` stays
    text = unicodedata.normalize("NFD", text)
    return unicodedata.normalize("NFC", "".join(ch for ch in text if ch not in "\u0301\u0300")).replace("ё", "е")


def main():
    from wikitextprocessor import Wtp
    from expand_morpho import DB_PATH
    wtp = Wtp(db_path=DB_PATH, lang_code="ru", project="wiktionary")
    all_rows = read_decisions()
    # the fixes `проверить: ...` are checked too, but not written
    rows = [r for r in all_rows if r["reason"] == "wiki_error"
            and ("→ {{" in r["wiktionary_fix"] or FULL_MARK in r["wiktionary_fix"]
                 or REMOVED_PARAMETER.search(r["wiktionary_fix"])
                 or PARAMETER_FIX.search(r["wiktionary_fix"]))]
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
            fix = row["wiktionary_fix"]
            if FULL_MARK in fix:
                call = fix.split(FULL_MARK, 1)[1].rsplit("\n(", 1)[0]
            else:
                match = TEMPLATE_CALL.search(pages.get(title, ""))
                if not match:
                    outp.write(f"{row['lemma']}\tno template\t\t\n")
                    continue
                call = full_call(match.group(1).strip(), match.group(2), fix)
                if args.write and not row["wiktionary_status"] and not fix.startswith("проверить"):
                    # the whole template, ready to be pasted; the short fix stays as a note
                    short = fix.split(": ", 1)[1] if fix.startswith(title + ": ") else fix
                    row["wiktionary_fix"] = f"{title}{FULL_MARK}{call}\n({short})"
            wtp.start_page(title)
            expanded = plain(re.sub(r"<[^>]+>", " ", wtp.expand(call, timeout=60))).lower()
            words = set(re.findall(r"[а-я-]+", expanded))
            missing = sorted(plain(f) for f in aot_forms.get(title.replace("ё", "е"), set()) if plain(f) not in words)
            # a broken form of the template: `й` after a consonant (`закли́нйся` of `{{гл ru 4a-сяСВ}}` without the mark
            # of the imperative; the mark `-ь` gives `закли́нься`)
            broken = sorted(w for w in words if BROKEN_FORM.search(w))
            status = "broken" if broken else "ok" if not missing else "missing"
            missing = broken + missing
            flat_call = re.sub(r"\s+", " ", call)
            outp.write(f"{row['lemma']}\t{status}\t{', '.join(missing)}\t{flat_call}\n")
            print(row["lemma"], status, ", ".join(missing[:6]))
    if args.write:
        write_decisions(all_rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="result/wiktionary_fixes_check.tsv")
    parser.add_argument("--write", action="store_true",
                        help="write the whole new template into `wiktionary_fix` of the decisions not sent yet")
    args = parser.parse_args()
    main()
