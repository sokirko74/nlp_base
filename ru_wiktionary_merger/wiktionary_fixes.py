"""
Fills the columns `wiktionary_fix` (what to change in the Wiktionary article) and `wiktionary_status` (edited, patrolled:
set by hand) of `compare_decisions.tsv` for the decisions `wiki_error`; a fix already given is kept.

The fixes are derived from the template of the article (`tmp/articles.jsonl`) and the comment of the decision:
- the aspect of a verb (`verb_aspects.tsv`): the template with or without `СВ` (`гл ru 4c-т-сяСВ` -> `гл ru 4c-т-ся`,
  `вводиться`), the parameter `2в=1` of a biaspectual verb (`мобилизовать`: `гл ru 2a` and `2в=1`) added or removed;
- the imperative (`imperatives.tsv`): the variant of the template `-ь`, `-и` or `-г` (`гл ru 4a-гСВ` -> `гл ru 4a-ьСВ`,
  `вклинить`) for the form of aot; a stem of `гл ru 1a` without the vowel (`основа=обка́рмлив`) gets it;
- a present passive participle of an intransitive verb (`стекаемый`): the parameter `НП=1`;
- otherwise `проверить: ...` with the comment.
Decisions whose Wiktionary form is the participle that aot has as a separate adjective (`уважаемый`, `УВАЖАЕМЫЙ A`) are
not errors of Wiktionary: their reason becomes `aot_adjective`.
"""
import argparse
import csv
import json
import re
from collections import Counter, defaultdict

COLUMNS = ["lemma", "pos", "reason", "differences", "comment", "wiktionary_fix", "wiktionary_status"]
IMPERATIVE_VARIANTS = {"ь", "и", "г"}


def read_templates(path: str):
    """lemma in upper case -> [(title, homonym, template, stems)]"""
    result = defaultdict(list)
    names = set()
    for line in open(path):
        article = json.loads(line)
        template = (article["morpho"].get("template") or "").strip()
        names.add(template)
        result[article["title"].upper().replace("Ё", "Е")].append(
            (article["title"], article.get("homonym"), template, article["morpho"].get("stems", {}),
             article["morpho"].get("info", {})))
    return result, names


def call(template: str) -> str:
    return "{{" + template + "}}"


def with_variant(template: str, variant: str) -> str:
    """`гл ru 4a-т-иСВ`, `ь` -> `гл ru 4a-т-ьСВ`; the variant goes before `-ся`"""
    perfective = template.endswith("СВ")
    body = template[:-2] if perfective else template
    parts = body.split("-")
    head, options = parts[0], [p for p in parts[1:] if p not in IMPERATIVE_VARIANTS]
    if options and options[-1] == "ся":
        options = options[:-1] + [variant, "ся"]
    else:
        options.append(variant)
    return "-".join([head] + options) + ("СВ" if perfective else "")


def main():
    articles, templates = read_templates(args.articles)
    with open(args.decisions) as inp:
        rows = list(csv.DictReader(inp, delimiter="\t", quoting=csv.QUOTE_NONE))
    counts = Counter()
    for row in rows:
        for column in COLUMNS:
            row.setdefault(column, "")
            if row[column] is None:
                row[column] = ""
        if row["reason"] != "wiki_error":
            continue
        comment = row["comment"]
        if "aot has the form:" in comment and " A" in comment:
            row["reason"] = "aot_adjective"
            counts["aot_adjective"] += 1
            continue
        if row["wiktionary_fix"]:
            counts["fix kept"] += 1
            continue
        candidates = [a for a in articles.get(row["lemma"], []) if a[2].startswith("гл ")]
        fix = ""
        if "verb_aspects.tsv" in comment and len(candidates) >= 1:
            # the aspect: `СВ` at the end of the template name, a biaspectual verb has the parameter `2в=1`
            target = re.search(r"Flibusta(?: contexts)?: ([a-z,]+)", comment)
            target = target.group(1) if target else ""
            fixes = []
            for title, homonym, template, _, info in candidates:
                both = info.get("2в") == "1"
                base = template[:-2] if template.endswith("СВ") else template
                changes = []
                if target == "imperf,perf":
                    if template != base:
                        changes.append(f"{call(template)} → {call(base)}")
                    if not both:
                        changes.append("добавить |2в=1")
                elif target == "imperf":
                    if template != base:
                        changes.append(f"{call(template)} → {call(base)}")
                    if both:
                        changes.append("убрать |2в=1")
                elif target == "perf":
                    if template == base:
                        changes.append(f"{call(template)} → {call(base + 'СВ')}")
                    if both:
                        changes.append("убрать |2в=1")
                if changes and (template == base or base in templates) and (base + "СВ" in templates or target != "perf"):
                    fixes.append(f"{title}{' (' + homonym + ')' if homonym else ''}: " + ", ".join(changes))
            fix = "; ".join(fixes) if len(fixes) == 1 else ""
        elif "imperatives.tsv" in comment and len(candidates) == 1:
            title, homonym, template, stems, _ = candidates[0]
            aot_form = re.search(r"against (\S+)", comment)
            aot_form = aot_form.group(1) if aot_form else ""
            stem = stems.get("основа", "")
            if template.startswith("гл ru 1a") and stem and not stem.rstrip("́").endswith(("а", "я", "е")):
                fix = f"{title}: основа={stem} → основа={stem}а (гласная перед -ть)"
            elif aot_form:
                ending = aot_form.removesuffix("сь").removesuffix("ся")
                variant = "ь" if ending.endswith("ь") else "и" if ending.endswith("и") else "г" if ending.endswith("й") \
                    else ""
                new = with_variant(template, variant) if variant else ""
                if new and new != template and new in templates:
                    fix = f"{title}: {call(template)} → {call(new)} (повелительное {aot_form})"
        elif "errors of speech, an intransitive verb" in comment and len(candidates) == 1:
            title, homonym, template, _, _ = candidates[0]
            fix = f"{title}: добавить |НП=1 в {call(template)} (непереходный: нет страдательного причастия)"
        if not fix:
            fix = "проверить: " + re.sub(r"\s*\([a-z_]+\.tsv\)$", "", comment)
            counts["to check"] += 1
        else:
            counts["fix"] += 1
        row["wiktionary_fix"] = fix
    with open(args.decisions, "w") as outp:
        outp.write("\t".join(COLUMNS) + "\n")
        for row in rows:
            outp.write("\t".join(row[c] for c in COLUMNS) + "\n")
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--decisions", default="compare_decisions.tsv")
    parser.add_argument("--articles", default="tmp/articles.jsonl")
    args = parser.parse_args()
    main()
