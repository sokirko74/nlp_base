"""
The adverbs of Wiktionary (`{{adv ru}}`) whose form is a form of another lemma of aot and that aot has no adverb for:
`деловито`, `машинально`, `брезгливо` were the short adjectives only, `одичало` the verb and the short adjective,
`закрыто` the short participle. The load of Wiktionary left them out by the filter of aot homonyms (decision
`aot homonym`); the first version of the Russian National Corpus marks them as adverbs (2011 words, 2026-12-08).
Not added: a comparative (`раньше`, `ближе`: a form of the adjective in aot), the function words (`только`, `нечего`,
`поди`), the forms of nouns (`ножками`, `парами`). The stress is that of `{{по-слогам|...}}` of the article, else that of the homonym of aot (the short adjective
first: `деловито` ДЕЛОВИ'ТО).

    venv/bin/python add_homonym_adverbs.py  # -> result/homonym_adverbs.slf
"""
import argparse
import json
import os
import re
import subprocess
import tempfile
from collections import defaultdict

# the parts of speech of aot a new adverb may be a homonym of
ALLOWED = [{"КР_ПРИЛ"}, {"КР_ПРИЛ", "ПРЕДК"}, {"Г", "КР_ПРИЛ"}, {"Г"}, {"КР_ПРИЛ", "КР_ПРИЧАСТИЕ"}, {"КР_ПРИЧАСТИЕ"},
           {"КР_ПРИЛ", "П"}, {"КР_ПРИЛ", "С"}]
ACUTE, GRAVE = "́", "̀"


def russian_section(text):
    i = text.find("{{-ru-}}")
    if i < 0:
        return ""
    j = text.find("\n= {{-", i + 5)
    return text[i:j if j > 0 else None]


def stressed(ru, word):
    """`де|ло|ви́|то` -> `делови'то`; the word without a stress mark if none"""
    m = re.search(r"\{\{по-слогам\|([^}]*)\}\}", ru)
    if not m:
        return word
    s = m.group(1).replace("|", "").replace(".", "").replace(GRAVE, "")
    if s.replace(ACUTE, "").replace("ё", "е") != word.replace("ё", "е"):
        return word
    return re.sub("'+", "'", s.replace(ACUTE, "'"))


def aot_parts_of_speech(words, testlem):
    with tempfile.TemporaryDirectory() as tmp:
        inp, out = os.path.join(tmp, "in.txt"), os.path.join(tmp, "out.txt")
        open(inp, "w").write("\n".join(words) + "\n")
        subprocess.run([testlem, "--input", inp, "--output", out, "--language", "Russian", "--echo", "--no-ids",
                        "--sort"], check=True, capture_output=True)
        result, found, accent, word = defaultdict(set), {}, {}, None
        for line in open(out):
            line = line.rstrip("\n")
            if not line:
                continue
            if not line.startswith("\t"):
                word, line = line.split("\t", 1)
            fields = line.strip().split(" ")
            if len(fields) >= 3:
                result[word].add(fields[2])
                found[word] = found.get(word, False) or fields[0] == "+"
                if fields[2] == "П" and len(fields) > 4 and "сравн" in fields[4]:
                    result[word].add("сравн")
                if "'" in fields[-1] and (word not in accent or fields[2] == "КР_ПРИЛ"):
                    accent[word] = fields[-1].lower()
        return result, found, accent


def main():
    adverbs = {}
    for line in open(args.pages):
        page = json.loads(line)
        title = page.get("title", "")
        if not re.fullmatch(r"[а-яё-]+", title):
            continue
        ru = russian_section(page["text"])
        if re.search(r"\{\{adv ru", ru):
            adverbs[title.replace("ё", "е")] = stressed(ru, title)
    pos, found, accent = aot_parts_of_speech(sorted(adverbs), args.testlem)
    added = []
    for word in sorted(adverbs):
        p = pos.get(word, set())
        if not found.get(word) or "Н" in p or "сравн" in p:
            continue
        if p in ALLOWED or (p == {"С"} and word.endswith("ски")):
            added.append(word)
            # the stress of the homonym of aot (the short adjective first) if the article has none
            if "'" not in adverbs[word] and "ё" not in adverbs[word] and word in accent \
                    and accent[word].replace("'", "") == word:
                adverbs[word] = accent[word]
    with open(args.output, "w") as out:
        for word in added:
            out.write(f"=====\n// homonym adverb {word} {{{{adv ru}}}}\n{adverbs[word]} ADV\n")
    print(f"{len(adverbs)} adverbs of Wiktionary, {len(added)} added to {args.output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pages", default="tmp/cache/pages.jsonl")
    parser.add_argument("--testlem", default=os.path.expanduser("~/proj/RML/build/Source/nlp_base/test_lem/TestLem"))
    parser.add_argument("--output", default="result/homonym_adverbs.slf")
    args = parser.parse_args()
    main()
