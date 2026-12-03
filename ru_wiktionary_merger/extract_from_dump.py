"""
Extracts morphological data from the Russian pages cached by `cache_dump.py`
(the cache is built first if it is missing).
The inflection templates themselves are expanded by `expand_morpho.py`; here only the redirects of templates are
extracted (the part of speech of an article is found by the name of its template). Articles and template redirects
can be re-extracted separately:
    python extract_from_dump.py --templates
"""
from multiprocessing import Pool, cpu_count
from timeit import default_timer as timer
from typing import List
import argparse
import json
import pathlib
import re

import wikitextparser as wtp

from config import DUMP_PATH
from constants import WRITE_PATHS, BROKEN_ARTICLES, CACHE_PATH
from cache_dump import cache_dump
from src.utils.wiki import add_participle_of, find_ru_section, parse_ru_section, clean_template_name


HEADER = re.compile(r"^(=+)[^=].*?(=+)\s*$")
MORPHO_SECTION = "Морфологические и синтаксические свойства"


def keep_morpho_sections(text: str) -> str:
    """
    Parsing the whole section is slow, while only the morphological sections are needed.
    Keeps them and the headers of levels 1 and 2 (homonyms are level 2 sections).
    """
    result = []
    morpho_level = None
    for line in text.splitlines():
        header = HEADER.match(line)
        if header:
            level = min(len(header.group(1)), len(header.group(2)))
            if morpho_level and level <= morpho_level:
                morpho_level = None
            if MORPHO_SECTION in line:
                morpho_level = level
            if level <= 2 or morpho_level:
                result.append(line)
        elif morpho_level:
            result.append(line)
    return "\n".join(result)


MORPHO_HEADER = re.compile(r"^=+\s*" + MORPHO_SECTION + r"\s*=+\s*$", re.M)
# the first definition of a personal name: `# мужское имя`, `# женское [[имя]] греческого происхождения`
# also `# [[женское имя]]`, `# Распространённое мужское имя`, `# мужское и женское имя`, and the hypocoristic names
# `# {{гипокор.|ru|Василий}}` (`Вася`)
NAME_DEFINITION = re.compile(r"^#\s*(?:\{\{[^}]*\}\}\s*)?(?:\[\[)?(?:[А-Яа-яЁё]+\s+){0,2}(?:мужское|женское)\s+(?:\[\[)?имя\b"
                             r"|^#\s*\{\{(?:гипокор|уменьш|ласк|уничиж)\.?\|ru\|", re.M)


def name_by_definition(text: str, morpho_index: int) -> bool:
    """
    Whether the first definition after the morphological section number `morpho_index` (from 1) is a personal name.
    """
    starts = [m.end() for m in MORPHO_HEADER.finditer(text)]
    if morpho_index > len(starts):
        return False
    end = starts[morpho_index] if morpho_index < len(starts) else len(text)
    definitions = [line for line in text[starts[morpho_index - 1]:end].splitlines() if re.match(r"#\s*[^#:*\s]", line)]
    return bool(definitions) and bool(NAME_DEFINITION.match(definitions[0]))


def process_article(page: dict) -> List[dict]:
    """
    Parses the Russian section of an article; homonyms give several results.
    """
    if page["title"] in BROKEN_ARTICLES:
        return []
    wiki_data = find_ru_section(wtp.parse(keep_morpho_sections(page["text"])))
    if not wiki_data:
        return []
    result = []
    for parsed_wiki_data in parse_ru_section(wiki_data):
        parsed_wiki_data["id"] = page["id"]
        parsed_wiki_data["title"] = page["title"]
        parsed_wiki_data["type"] = "article"
        parsed_wiki_data["is_proper"] = page["is_proper"]
        parsed_wiki_data["is_obscene"] = page["is_obscene"]
        parsed_wiki_data["has_homonyms"] = page["has_homonyms"]
        morpho_index = parsed_wiki_data.pop("morpho_index")
        # `{{собств.}}` without `тип=` or the text `Имя собственное.`: a personal name by the first definition
        if page["is_proper"] and not parsed_wiki_data["morpho"].get("proper_type") \
                and name_by_definition(page["text"], morpho_index):
            parsed_wiki_data["morpho"]["proper_type"] = "личное имя"
            parsed_wiki_data["morpho"]["proper_type_source"] = "definition"
        if str(parsed_wiki_data["morpho"].get("template", "")).startswith("прич ru"):
            # the definition is not in the morphological section, it is looked for in the whole text
            add_participle_of(parsed_wiki_data["morpho"], page["text"])
        result.append(parsed_wiki_data)
    return result


def process_template(page: dict) -> List[dict]:
    """
    Template redirects are aliases for the names of templates.
    """
    return [{"id": page["id"],
             "title": clean_template_name(page["title"]),
             "redirect_title": clean_template_name(page["redirect_title"]),
             "type": "template_redirect"}]


def process_page(page: dict) -> List[dict]:
    if page["type"] == "article":
        return process_article(page)
    return process_template(page)


def read_cache(path: str, types: set):
    with open(path) as file:
        for line in file:
            page = json.loads(line)
            if page["type"] in types:
                yield page


def parse_args():
    arg_parser = argparse.ArgumentParser()
    arg_parser.add_argument("--articles", action="store_true", help="extract articles only")
    arg_parser.add_argument("--templates", action="store_true", help="extract the redirects of templates only")
    arg_parser.add_argument("--rebuild-cache", action="store_true", help="read the dump again")
    arg_parser.add_argument("--processes", type=int, default=cpu_count())
    return arg_parser.parse_args()


if __name__ == "__main__":
    start = timer()
    args = parse_args()
    if args.rebuild_cache or not pathlib.Path(CACHE_PATH).exists():
        cache_dump(DUMP_PATH, pathlib.Path(CACHE_PATH))

    stages = []
    if args.articles or not args.templates:
        stages.append("article")
    if args.templates or not args.articles:
        stages.append("template_redirect")

    # only the files of the selected stages are rewritten
    outputs = {stage: open(WRITE_PATHS[stage], "w") for stage in stages}
    with Pool(args.processes) as pool:
        results = pool.imap_unordered(process_page, read_cache(CACHE_PATH, set(stages)), chunksize=200)
        for index, records in enumerate(results):
            if index % 10000 == 0:
                print("\r" + f"Processed {index} pages...", end="")
            for record in records:
                outputs[record["type"]].write(json.dumps(record, ensure_ascii=False) + "\n")
    for file in outputs.values():
        file.close()

    print("\n" + f"Time elapsed: {timer() - start:.1f}")
