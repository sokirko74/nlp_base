"""
Fills the field `wiki` of the flexia models of aot (`CFlexiaModel::m_WiktionaryMorphTemplate`, the templates
separated by `;`): the Wiktionary inflection templates of the lemmas of the model, the template contains the index
of Zaliznyak (`сущ ru m ina 1a`). A flexia model has no stress, so the templates that differ by the stress letter
are all listed (`сущ ru m ina 1a;сущ ru m ina 1b;сущ ru m ina 1c`). MorphoWizard::pack keeps a model with `wiki` even if
no lemma uses it.

The unchangeable words get the template of their part of speech (`conj ru`, `adv ru`, `prep ru`: no index, the
template says what the model describes), the pronouns and numerals their templates with an index (`мест ru 1a-н`,
`числ ru п 1a`). The articles of a lemma are those of its kind: a surname of aot (type grammem `surname`) is compared with the
surname articles, a model with `name` with the articles of personal names (`proper_type`), other nouns with the
other noun articles, adjectives and verbs with theirs. A template is written in the canonical form: `{{сущ-ru|..|м 1a}}`
gives `сущ ru m ina 1a` (м, мо, ж, жо, с, со), `{{прил-ru|украи́нский|3aX~}}` gives `прил ru 3aX~`; the marks that are not a part of the declension type are dropped
(`÷`, `Р2`, `П2`), the symbols that cp1251 lacks (MorphWizard reads morphs.json in cp1251) are written in ASCII:
`①` -> `(1)`, `′` -> `'`. A noun template whose animacy contradicts the model (the accusative plural of the model
is the nominative or the genitive) or whose gender the model lacks, an indeclinable template (`0`) of a declined model, a verb template whose aspect
(`СВ`) contradicts the tense of the model (the present or the future), a template without the index (`Фам ru` has no
parameters, the template chooses the declension by the ending) are not written, nor is a template of fewer than `--min-lemmas` lemmas (of half of the lemmas of a model of less than 6 lemmas);
they are in the report with the reason. A template written before is kept if no template is found now. A model with `wiki` = `{{нет}}` (written by hand: Wiktionary has no such
template, the field `comments` says what template is missing) is not changed. A template of a lemma that contradicts the model is taken for
a homonym if another template of the lemma fits (`метр` the unit and `метр` the master); the lemmas with no fitting
template are kept in `flexia_wiki_contradictions.tsv` (lemma, pos, model, reason, template): the candidates for the decisions on animacy,
gender and aspect.
"""
import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict

GENDERS = {"м": "m ina", "мо": "m a", "ж": "f ina", "жо": "f a", "с": "n ina", "со": "n a"}
PERSONAL_NAME_TYPES = {"личное имя", "личное", "имя", "личное имя, фамилия"}
ASCII = {"①": "(1)", "②": "(2)", "③": "(3)", "➀": "(1)", "➁": "(2)", "′": "'", "₂": "2", "−": "-"}
TEMPLATE_GENDERS = {"m": {"mas"}, "f": {"fem"}, "n": {"neu"}, "mf": {"mas", "fem"}}
# written by hand: Wiktionary has no template of the model (`comments` says which one is missing)
NO_TEMPLATE = "{{нет}}"
# the templates whose index is a parameter that was not resolved
BARE_TEMPLATES = {"Фам ru", "Фам", "прил-ru", "гл-ru", "сущ-ru", "сущ ru", "мест ru", "числ ru", "сущ-таблица"}
SOURCES = {"N": ["nouns", "surnames"], "A": ["adjectives"], "V": ["verbs"], "INFINITIVE": ["verbs"],
           "ADV": ["other"], "PRED": ["other"], "INT": ["other"], "PREP": ["other"], "PARTICLE": ["other"],
           "CONJ": ["other"], "INP": ["other"], "PRON": ["other"], "PA": ["other", "adjectives"], "NUM": ["other"],
           "ORD_NUM": ["adjectives", "other"], "ADJ_SHORT": ["adjectives"]}
# the templates of the parts of speech that are not inflected or have their own tables: the template of an
# unchangeable word has no index (`conj ru`), it says what the model describes; `мест ru 1a-н`, `числ ru п 1a` have one
POS_TEMPLATES = {"ADV": ("adv ru",), "PRED": ("predic ru",), "INT": ("interj ru", "onomatop ru"),
                 "PREP": ("prep ru",), "PARTICLE": ("part ru",), "CONJ": ("conj ru",), "INP": ("intro ru",),
                 "PRON": ("мест ru", "падежи ru"), "PA": ("мест ru", "прил ru"),
                 "NUM": ("числ ru", "числ-", "падежи ru"), "ORD_NUM": ("прил ru", "числ ru"), "ADJ_SHORT": ("прил ru",)}


def canonical(morpho: dict):
    template = morpho.get("template", "")
    if template == "сущ-ru":
        index = (morpho.get("alternate") or {}).get("index") or morpho.get("info", {}).get("2", "")
        words = index.split()
        if not words or words[0] not in GENDERS:
            return None
        template = "сущ ru " + GENDERS[words[0]] + " " + " ".join(words[1:])
    elif template == "прил-ru":
        # `{{прил-ru|украи́нский|3aX~}}`: the index is the second parameter
        index = (morpho.get("alternate") or {}).get("index") or morpho.get("info", {}).get("2", "")
        if not index.strip():
            return None
        template = "прил ru " + index.strip()
    template = unicodedata.normalize("NFD", template)
    template = "".join(ASCII.get(ch, ch) for ch in template if not unicodedata.combining(ch))
    template = unicodedata.normalize("NFC", template)
    template = re.sub(r"\s+(?:Р|П)[2₂]\b", "", template).replace("÷", "")
    template = re.sub(r"\s+", " ", template).strip()
    try:
        template.encode("cp1251")
    except UnicodeEncodeError:
        return None
    return template or None


def main():
    data = json.load(open(args.input))
    codes = json.load(open(args.gramtab))["gramcodes"]
    flexia = data["flexia_models"]
    articles = defaultdict(list)
    for pos, sources in SOURCES.items():
        for source in sources:
            for line in open(f"result/{source}.jsonl"):
                article = json.loads(line)
                template = canonical(article["morpho"])
                if template and (pos not in POS_TEMPLATES or template.startswith(POS_TEMPLATES[pos])):
                    key = (article["title"].upper().replace("Ё", "Е"), pos)
                    kind = "surname" if source == "surnames" else \
                        "name" if article["morpho"].get("proper_type") in PERSONAL_NAME_TYPES else "other"
                    articles[key].append((kind, template))

    def grammems(code):
        return codes[code]["g"]

    by_model = defaultdict(list)
    for lemma in data["lemmas"]:
        if "n" not in lemma:
            by_model[lemma["f"]].append(lemma)
    models = sorted(by_model, key=lambda m: -len(by_model[m]))
    if args.top:
        models = models[:args.top]
    report, contradictions = [], []
    for model in models:
        endings = flexia[model]["endings"]
        if flexia[model].get("wiki", "").startswith(NO_TEMPLATE):
            report.append((str(model), "", str(len(by_model[model])), flexia[model]["wiki"], "by hand"))
            continue
        pos = codes[endings[0]["gramcode"][:2]]["p"]
        has_name = any("name" in grammems(e["gramcode"][:2]) for e in endings)

        def ending(*need):
            return next((e["flexia"] for e in endings if all(g in grammems(e["gramcode"][:2]) for g in need)
                         and "patr" not in grammems(e["gramcode"][:2])), None)

        animacy = None
        if pos == "N":
            acc, nom, gen = ending("acc", "pl"), ending("nom", "pl"), ending("gen", "pl")
            if acc is not None and nom != gen:
                animacy = "a" if acc == gen else "ina" if acc == nom else None
        # the patronymics of a name are not its declension: АБАСАЛИ is indeclinable (`сущ ru m a 0`), АБАСАЛИЕВИЧ is not
        declined = len({e["flexia"] for e in endings if "patr" not in grammems(e["gramcode"][:2])}) > 1
        genders = {g for e in endings for g in grammems(e["gramcode"][:2]) if g in ("mas", "fem", "neu")}
        # the gender of an indeclinable template (`сущ ru m a 0`) is the gender of the word, the patronymics of a name
        # are not counted (АБАСАЛИ, `Абасалиевна`); the letter of a declined template is the declension: `сущ ru f a
        # 1a |род=муж` of the masculine names in -а (Абдулла, Иона)
        name_genders = {g for e in endings if "patr" not in grammems(e["gramcode"][:2])
                        for g in grammems(e["gramcode"][:2]) if g in ("mas", "fem", "neu")}
        # the aspect of a verb model: the present is imperfective, the future perfective (both: biaspectual)
        tenses = {g for e in endings if codes[e["gramcode"][:2]]["p"] == "V" for g in grammems(e["gramcode"][:2])
                  if g in ("pres", "fut")}
        def contradiction(template: str):
            words = template.split()
            noun = words[:2] == ["сущ", "ru"]
            if animacy and noun and len(words) > 3 and words[3] in ("a", "ina") and words[3] != animacy:
                return "animacy"
            model_genders = name_genders if words[-1].startswith("0") else genders
            if noun and len(words) > 2 and words[2] in TEMPLATE_GENDERS and model_genders \
                    and not TEMPLATE_GENDERS[words[2]] <= model_genders:
                return "gender"
            if noun and declined and words[-1].startswith("0"):
                return "indeclinable"
            if words[:2] == ["гл", "ru"] and len(tenses) == 1 and ("СВ" in template) != (tenses == {"fut"}):
                return "aspect"
            return None

        counts, bare = Counter(), Counter()
        for lemma in by_model[model]:
            surname = bool(lemma.get("t")) and "surname" in grammems(lemma["t"])
            kind = "surname" if surname else "name" if has_name else "other"
            templates = sorted({t for k, t in articles.get((lemma["l"], pos), []) if k == kind})
            bare.update(t for t in templates if t in BARE_TEMPLATES)
            templates = [t for t in templates if t not in BARE_TEMPLATES]
            fitting = [t for t in templates if contradiction(t) is None]
            if fitting:
                # the other templates are of homonyms (`метр` the unit and `метр` the master)
                counts.update(fitting)
            else:
                for template in templates:
                    contradictions.append((lemma["l"], pos, str(model), contradiction(template), template))
        # a small model: a template of half of its lemmas is enough
        threshold = min(args.min_lemmas, max(1, len(by_model[model]) // 2))
        written, rejected = [], [f"{t} ({c}, no index)" for t, c in bare.most_common()]
        for template, count in counts.most_common():
            if count < threshold:
                rejected.append(f"{template} ({count})")
            else:
                written.append(template)
        # a template found before (pack merges the templates of equal models) is kept if nothing is found now
        if written:
            flexia[model]["wiki"] = ";".join(written)
        elif flexia[model].get("wiki"):
            written = flexia[model]["wiki"].split(";")
            rejected.insert(0, "kept")
        report.append((str(model), pos, str(len(by_model[model])), ";".join(written), ", ".join(rejected[:20])))
    with open(args.output, "w") as outp:
        json.dump(data, outp, ensure_ascii=False)
    with open(args.report, "w") as outp:
        outp.write("model\tpos\tlemmas\twiki\tnot written\n")
        for row in report:
            outp.write("\t".join(row) + "\n")
    with open(args.contradictions, "w") as outp:
        outp.write("lemma\tpos\tmodel\treason\ttemplate\n")
        for row in sorted(contradictions, key=lambda r: (r[3], r[4], r[0])):
            outp.write("\t".join(row) + "\n")
    print(f"{sum(1 for row in report if row[3])} of {len(report)} models got wiki, "
          f"{len(contradictions)} contradictions: {dict(Counter(r[3] for r in contradictions))}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--gramtab", default="../data/Russian/gramtab.json")
    parser.add_argument("--top", type=int, default=0, help="the models with the most lemmas, 0: all models")
    parser.add_argument("--min-lemmas", type=int, default=3)
    parser.add_argument("--report", default="result/flexia_wiki.tsv")
    parser.add_argument("--contradictions", default="flexia_wiki_contradictions.tsv")
    args = parser.parse_args()
    main()
