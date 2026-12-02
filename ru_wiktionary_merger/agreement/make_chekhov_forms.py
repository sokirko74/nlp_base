"""
The word forms of 21 stories of Chekhov (`chekhov_forms.tsv`, lowercase, `ё` is `е`, with frequencies), the text
of `measure_agreement.py`. The pages are those of az.lib.ru (`STORIES`), downloaded into a folder:
    for f in $(python make_chekhov_forms.py --list); do curl -s -o pages/$f.html http://az.lib.ru/c/chehow_a_p/$f.shtml; done
    python make_chekhov_forms.py --pages pages --output chekhov_forms.tsv
The text of a page is between the marks of the work, without the header (the edition, OCR) and the notes of the
edition (`ПРИМЕЧАНИЯ`, `Впервые -- ...`), they are not Chekhov's.
"""
import argparse
import html
import os
import re
from collections import Counter

STORIES = ["text_1883_smert_chinovnika", "text_1883_tolsty_i_tonky", "text_1884_hameleon", "text_1886_vanka",
           "text_1887_kashtanka", "text_1888_spat_hochetsya", "text_1888_step", "text_1891_poprygunia",
           "text_1891_duel", "text_1892_palata", "text_1895_anna_na_shee", "text_1896_dom_s_mezoninom",
           "text_1897_muzhiki", "text_1898_chelovek_v_futlyare", "text_1898_o_lubvi", "text_1898_ionych",
           "text_1899_dama_s_sobachkoy", "text_1899_dushechka", "text_1900_v_ovrage", "text_1902_arhierey",
           "text_1903_nevesta"]
HEADER = re.compile(r"OCR|Наука|НАУКА|ИЗДАТЕЛЬСТВО|МОСКВА|Том |Сочинения|собрание|Чехов|^\d{4}$")
WORD = re.compile(r"[А-Яа-яЁё]+(?:-[А-Яа-яЁё]+)*")


def page_text(path: str) -> str:
    t = open(path, encoding="cp1251", errors="replace").read()
    i = t.find("Собственно произведение")
    j = t.find("<!-----", t.find("\n", i))
    body = re.sub(r"<[^>]+>", "\n", t[t.find("\n", i):j])
    lines = [html.unescape(l).replace("\xa0", " ").replace("\xad", "").strip() for l in body.split("\n")]
    lines = [l for l in lines if l]
    head = max([k for k, l in enumerate(lines[:12]) if HEADER.search(l)], default=-1)
    end = next((k for k, l in enumerate(lines) if l.upper() in ("ПРИМЕЧАНИЯ", "КОММЕНТАРИИ", "ПРИМЕЧАНИЕ")), len(lines))
    first = next((k for k, l in enumerate(lines) if l.startswith("Впервые --")), len(lines))
    if first < end:
        end = first - 1 if lines[first - 1].isupper() else first
    return "\n".join(lines[head + 1:end])


def main():
    if args.list:
        print("\n".join(STORIES))
        return
    counts = Counter()
    for story in STORIES:
        text = page_text(os.path.join(args.pages, story + ".html"))
        counts.update(w.lower().replace("ё", "е") for w in WORD.findall(text))
    with open(args.output, "w") as outp:
        for word, count in sorted(counts.items(), key=lambda x: (-x[1], x[0])):
            outp.write(f"{word}\t{count}\n")
    print(sum(counts.values()), "tokens", len(counts), "forms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--list", action="store_true", help="print the names of the pages")
    parser.add_argument("--pages", help="the folder of the downloaded pages")
    parser.add_argument("--output", default="chekhov_forms.tsv")
    args = parser.parse_args()
    main()
