# ru_wiktionary_merger

Generates Russian paradigms from a dump of ru.wiktionary, exports them to the slf format of MorphWizard and compares
them with the Russian dictionary of aot.ru (`../data/Russian`), to merge them into it.

It is based on [RuWiktionaryParser](https://github.com/slowwavesleep/RuWiktionaryParser) by Aleksei Dorkin
(MIT license, see [LICENSE](LICENSE)), the history of that repository is kept. The original project parsed the
articles and generated nouns by its own evaluation of the inflection templates; here the templates and Lua modules are
expanded by `wikitextprocessor` the way MediaWiki renders the page, all parts of speech are taken from the rendered
tables, and the slf export and the comparison with aot.ru were added.

Use a virtual environment: `python -m venv venv; venv/bin/pip install -r requirements.txt` (on Debian/Ubuntu `venv`
needs the package `python3-venv`). Checked with Python 3.14.

## Data extraction
The input is the pages-articles dump of ru.wiktionary (`ruwiktionary-{date}-pages-articles.xml.bz2`, see
[the dumps](https://dumps.wikimedia.org/backup-index.html)), it is not unpacked; its path is set in
[config.yml](config.yml).

### Cache the dump
```
python cache_dump.py
```
Reads the dump once (about 5 minutes, `lbzip2` is used if installed) and stores the Russian
pages in `tmp/cache/pages.jsonl`: the Russian section of each article, Russian templates and
template redirects, and a few templates they call (`EXTRA_TEMPLATES`). The XML namespace version of the dump does not
matter.

### Extract the articles
```
python extract_from_dump.py                # articles and template redirects, about 3 minutes
python extract_from_dump.py --templates    # template redirects only, seconds
python extract_from_dump.py --articles     # articles only
```
Works with the cache (builds it first if it is missing, `--rebuild-cache` reads the dump again). Writes
`tmp/articles.jsonl`: the inflection template of the morphological section of each article with its parameters
(`morpho`), the morpheme segmentation (`segments`), proper names and obscene words are marked, the kind of a proper name is `morpho.proper_type`: the parameter `тип` of
`{{собств.|тип=личное имя}}` (`личное имя` 21235 articles, `отчество` 264), or `личное имя` with
`proper_type_source: definition` if the template has no `тип` (`{{собств.}}`, the text `Имя собственное.`) and the
first definition is `мужское имя` / `женское имя` (1022: `Абрам`, `Августа`); homonyms (several
morphological sections on one page) give separate articles with a `homonym` label taken from the section header
(`I`, `II`, ...). `tmp/template_redirects.jsonl` gives the template a redirect points to: the part of speech of an
article is found by the name of its template.

#### An article
```
{
  "morpho": {
    "template": "сущ ru m ina 1a",
    "stems": {
      "основа": "перево́д"
    },
    "alternate": {},
    "forms": {},
    "info": {
      "слоги": "{{по-слогам|пе|ре|во́д}}"
    }
  },
  "segments": {
    "1": "пере-",
    "2": "вод",
    "и": "т"
  },
  "id": 3941,
  "title": "перевод",
  "type": "article",
  "is_proper": false,
  "is_obscene": false,
  "has_homonyms": false
}
```

## Expanded templates
```
python expand_morpho.py --load
python expand_morpho.py --processes 8
```
The inflection template of every article (`{{прил-ru|то́чный|1*a/c'}}`, `{{сущ ru m a 1a|...}}`) is expanded with
`wikitextprocessor` the way MediaWiki renders the page: it runs the Lua modules (`Модуль:inflection/ru/...`) and the
parser functions of the templates of the dump, so the result is the table of the page and the line
`Сравнительная степень — точне́е, точне́й`, that the dump does not have. `--load` puts the templates and modules of
the dump into `tmp/wtp_ru.db` (a minute), the second command writes `tmp/expanded.jsonl` (`id`, `title`, `homonym`,
`template`, `expanded`; 460 thousand templates, about 45 minutes in 8 processes). The template is chosen as in
`extract_from_dump.py`. MediaWiki joins the spaces of a template name (`{{прил ru  1*a|...}}`), `wikitextprocessor`
does not, the name is normalized before the expansion (also the invisible marks of the text direction of
`{{мест ru 1a-в\u200e|...}}`). An interrupted run is continued by `--resume`, a run apart
from the terminal: `setsid nohup python expand_morpho.py --processes 8 --resume >> tmp/expand_morpho.log 2>&1 &`.

## Generating word forms
```
python generate_wordforms.py --pos noun --output-articles result/nouns.jsonl --failures result/noun_failures.tsv
python generate_wordforms.py --pos adj --output-articles result/adjectives.jsonl --failures result/adj_failures.tsv
python generate_wordforms.py --pos verb --output-articles result/verbs.jsonl --failures result/verb_failures.tsv
python generate_wordforms.py --pos other --output-articles result/other.jsonl --failures result/other_failures.tsv
python generate_wordforms.py --pos surname --output-articles result/surnames.jsonl --failures result/surname_failures.tsv
```
The forms are taken from the templates expanded by `expand_morpho.py` (`--expanded`, `tmp/expanded.jsonl`), the
tables are parsed by `src/rendered.py`. Each form is a list of variants (`то́чной`, `то́чною`, separated by `<br>`,
commas, `/`, `//`); the stress marks are kept, the export drops them. Latin letters with a stress mark
(`пальмитáтный`) are replaced by Cyrillic ones. The marks of the templates are kept in `form_marks` (form name ->
form -> marks): `assumed` (`*` "данная форма предположительна или малоупотребима": the short forms of the indices
with ✕, ⊠, −, `{{incorrect|е́дче}}`), `difficult` (`*` "образование данной формы затруднительно"), `irregular`
(△, `{{особ.ф.|бли́же}}`), `label:<title>` (`разг. ловче́й`: `label:разговорное`), `module` (adjectives, see below).
The failures file lists the articles whose forms could not be built, with the reason and a link, and the warnings.
Errors of the articles are kept as the page shows them.

### Nouns
The wiki table of the cases (`nom-sg` ... `prp-pl`) and the grey rows `Разд.` (the partitive, the second genitive of
aot: `ле́су`), `М.` (the locative, the second prepositional of aot: `(в) лесу́`, `в та́зе и в тазу́` without the
prepositions and the usual form) and `Зв.` (the vocative: `дру́же`, `Тань`) as `prt-sg`, `loc-sg`, `voc-sg`; `Прит.`,
`Сч.`, `Превр.` are not used. The grammems are taken from the line under the table (`morpho.rendered_grammems`): the
animacy, the gender (`общий род` is `mas,fem`, `мужской или средний род` of `евро` is `mas`; without the line the
categories of the page), `формы ед. ч. не используются` (plurale tantum, also the parameter `pt=1`), `формы мн. ч. не
используются` or `предположительны` (sing_tant, also `st=1`), `несклоняемое`. The forms marked as `assumed` or
`difficult` are not generated. Not generated: articles without an index (51 thousand, `сущ ru m ina`: the page shows no
table). Compound words (`автомобиль-цементовоз`) and `полчаса` have forms, but no gender for the export.

### Adjectives
The HTML table `прил` with `rowspan`/`colspan` and the line `Сравнительная степень — ...` under it (`comp`). The forms
marked as `assumed` or `difficult` are not generated. A table of a substantivized adjective with one row `В.` gets
the animacy from the genitive (`блаже́нненького`), a broken table of a plural only adjective (`хлора́нтовые` in the
column `жен. р.`) is moved to the plural. A comparative in parentheses is dropped (`(образуются супплетивно)`), italic
labels between the forms are separators (`деше́вле ''и'' подеше́вле`). Indeclinable adjectives (`прил ru 0`) get the
lemma in all full forms and `"indeclinable": true`; `прил ru` without an index and comparatives with an article of
their own (`прил ru сравн`) are failures.

The Lua module of `прил-ru` (4253 articles) builds the comparative and the short forms of every adjective without
`~` or ✕ in the index, also of relative ones (`гиперзвукове́е`, `кружко́вы`); unless the article gives them
(`степень=`, `srt-sg-m=`) they get the mark `module`, and `compare_with_aot.py` does not count them as a difference if
aot does not have them. Errors of the articles: `степень=1` in `прил-ru` is shown as `1` (`взаимозависимый`, a
warning, no comparative), `{{{основа1}}}` instead of the short masculine form (107 articles, a warning). Not an error: `степень` of `хороший`
gives `лучший` as the comparative, aot has it as the superlative (`convention` in `compare_decisions.json`).

### Verbs
The sections of the table: `Настоящее время`, `Будущее время`, `Настоящее/будущее время` (`npst-sg-1` ...
`npst-pl-3`: the present for imperfective verbs, the future for perfective ones), `Прошедшее время` (`pst-sg-m`,
`pst-sg-f`, `pst-sg-n`, `pst-pl`: the rows `м. р.`, `ж. р.`, `с. р.`, the plural cell with `rowspan`),
`Повелительное наклонение` (`imp-sg-2`, `imp-pl-2`, `imp-pl-1`), `Причастия`, `Деепричастия` (`ger-prs`, `ger-pst`);
the analytic future (`бу́ду/бу́дешь… бежа́ть`) is not used, the infinitive `inf` is the title. Parentheses separate
variants too (`ту́хнул (ту́х)`), a mark belongs to its variant (`расплетя́сь, *расплётшись`). The aspect (`aspect`:
`pf`, `impf`, `both`), the transitivity (`transitive`) and `impersonal` are taken from the line under the table; an
imperfective verb without the present forms is `frequentative` (`хаживать`). The forms marked as `assumed`
(`бежи́мый`) are not generated, the forms marked as `difficult` (`моги́`) are generated and listed in `difficult`.
The table of `быть` (`гл ru ^a/c`, `morfotable`) has the tenses as columns and the pronouns as rows (`morfotable` of
`src/rendered.py`): `prs-sg-1` ... and `fut-sg-1` ... (`есть`, `бу́ду`), the past by the genders of the cell, the
participles and gerunds in HTML rows; the variants with a footnote (`есмь`, `еси́`, `суть`, `бу́ди`, `су́щий`) are not
used.

The participles of the table are declined by `decline_participle` (`src/verbs.py`), since the table gives only their
initial forms: `ptcp-prs-act-`, `ptcp-pst-act-`, `ptcp-prs-pass-`, `ptcp-pst-pass-` followed by an adjective form
name (`nom-sg-m`, ..., `srt-sg-f` for the short forms of passive participles). The shape is checked without the stress
marks (`тя́нутый` in the cell of the present passive participle is a past one), a participle without the stem of a
template without parameters (`нный` of `запутешествовать`) is dropped.

Participles with an article of their own (`агитированный`, `{{прич ru -нн|основа=агити́рова}}`, 64607 articles) are
linked to the verb by the definition `{{прич.|агитировать}}`: `extract_from_dump.py` stores it in `morpho.participle_of`
(the definition is looked for in the whole text, the morphological section does not contain it). A participle that is in
the table of some verb (the table links to them: `засыпанный` of the perfective `засыпать`) is skipped. The others are
added to the verb (`participle_articles`) if it is the only verb with this title: the table of an imperfective verb
`гл ru 2a` has the past passive participle only with the parameter `ПричСтрадПрош`. The failures file lists the rest:
the verb is not found or has homonyms, a passive participle of an intransitive verb, a present participle of a
perfective or frequentative one, the first two letters differ from the verb (`неимеющийся` of `иметься`).

### Other parts of speech
Each article gets `pos`: `adv`, `pred`, `particle`, `prep`, `conj`, `intrj`, `par` (parenthetical words), `ono`
(onomatopoeia) by the header templates `adv ru`, `predic ru`, ... (`INVARIABLE_TEMPLATES`), their only form is
`inv`; adverbs and predicatives may have `comp`, the line of the page (`Сравнительная степень — [[ближе]].`, a
difficult one is kept: `зя́бче`); `also` keeps another part of speech of the word (`{{adv ru|или=частица}}`).

Pronouns (`pron`), numerals (`num`) and possessive adjectives with the pronominal declension (`padj`, `мамин`)
have templates `мест ru ...`, `числ ...`, `Мс-...` or a table in the article itself (`{{падежи ru 1|nom=он|...}}`,
then the part of speech is taken from the next header template, `section_templates`; `падежи ru 1` is a pronoun:
`себя`, which is `PRON` with the case only, as in aot). An article without a part of speech goes to the failures file;
an article whose table is the table of another word (`оне` with the table of `он`) is a failure too. The table (`case_table`): an
HTML table `прил` gives the names of adjectives (`этот`, `Лизин`), a wiki table is converted to HTML (`rowspan`,
`colspan`), the rows are found by their labels (`Им.`, `Род.`, `Вн.`, `одуш.`, `неод.`, also in cells `|`: `двое`;
`В. (одуш./неодуш.)` of `один` has both forms in a cell), the columns by their headers (`ед. ч.` -> `nom-sg`, `муж.,
ср.` -> `nom-m`, `nom-n`, `ед. ч. м.` -> `nom-sg-m`, `форма` -> `nom`); `(н)его́` is `его́` and `него́`, analytic
forms are dropped (`о ко́м`, `ко̀й (предлог) ко́м`). Pronouns with a header and no table: `который-то` is declined as
`который` with the particle, `такой-сякой` as both words; the others get the only form `inv` and `no_table`. The page
of `чей-то` has the error `чье́й чье́ю-то`.

Abbreviations (`{{abbrev|роль=существительного мужского рода единственного числа}}`) are `abbr` with the only
form `inv`; `abbr_pos`, `gender`, `number` are taken from `роль`.

### Surnames
The table `Фам-блок`: the columns `м.`, `ж.`, `мн. ч.` (`nom-sg-m`, `nom-sg-f`, `nom-pl`) or the singular and the plural
of each gender. A surname with the header `{{Фам ru|основа=Хво́рост}}` has no table on the page: the template is chosen
by its ending (`src/surnames.py`: `-ов`, `-ин` like `Иванов`, a consonant like `Хворост`, `-о`, `-их` indeclinable,
...), its call `{{Фам ru m 1a|основа=Хво́рост}}` is expanded by `wikitextprocessor` (the database of `expand_morpho.py`),
both parts of a double surname are declined; the template is stored in `morpho.guessed_template`.

## Export to slf and the comparison with aot.ru
```
python export_slf.py
mkdir -p result/mrd
cp ../data/Russian/gramtab.json result/mrd/
echo '{"MRD_FILE": "morphs.json", "LANG": "RUSSIAN", "USERS": ["wiktionary"]}' > result/mrd/project.mwz
echo '{"flexia_models": [], "accent_models": [], "sessions": [], "prefix_sets": [], "lemmas": []}' > result/mrd/morphs.json
slf_convert --to-mrd --slf result/wiktionary.slf --mwz result/mrd/project.mwz --user wiktionary
python compare_with_aot.py
```
`export_slf.py` writes all paradigms of `result/*.jsonl` to `result/wiktionary.slf`, the slf format of MorphWizard
(`src/slf.py`), a homonym whose paradigm is a part of the paradigm of another homonym (`снос 1`, `снос 2` with the
second genitive `сносу`) is not written, aot has one lemma for them; homonyms of a verb that differ by participles
only are one paradigm with the participles of both (`ебать 1` with `ебаный`, `ебать 2` with `ебомый`, 41 cases); an
equal paradigm of another article is written once (`хуяка 1` with a masculine template gives `хуяк`); a paradigm is a list of lines `form POS grammems` with the Latin names of the Russian gramtab of aot.ru
(`N mas,sg,nom`, `PARTICIPLE pres,act,mas,sg,acc,anim`), the lemma first, the animacy of nouns and the aspect and
transitivity of verbs are in `$type_grm`. The forms are named as in aot: the non-past of a perfective verb is the
future, a biaspectual verb has both, a surname is one paradigm of both genders (`N mas,fem,pl,nom` for the plural),
an indeclinable word is one form (`N mas,0`, `A 0,anim,inanim`), a pronoun-adjective is `PA`, an ordinal numeral is
`ORD_NUM`. The forms of a personal name (`proper_type`) get the grammem `name` as in aot (`N fem,name,sg,nom`,
the vocative `Маш` is `N fem,name,sg,voc,conv`), but not an indeclinable name of the common gender: the gramtab has
no such code. The comparatives of adverbs are not exported, in aot they are forms of adjectives. Stress marks are lost.

The slf file is loaded into a dictionary of MorphWizard (`result/mrd/`: `project.mwz`, `gramtab.json` of aot.ru,
`morphs.json`) by the C++ utility `slf_convert` of nlp_base (`--to-slf` writes a dictionary back to slf). The dictionary
is created by the commands above, an empty one each time, since `--to-mrd` adds paradigms to it. `slf_convert` is
built with nlp_base (`build/Source/nlp_base/slf_convert/slf_convert`).

The full run on the dump of 2026-11-01: `cache_dump.py` takes about 5 minutes, `extract_from_dump.py` 3 minutes,
`expand_morpho.py` about 45 minutes in 8 processes, `generate_wordforms.py` under a minute for each part of speech, `slf_convert --to-mrd` 2 minutes (245915 paradigms), `compare_with_aot.py` 40 seconds.

`compare_with_aot.py` compares `result/mrd/morphs.json` with `nlp_base/data/Russian/morphs.json`, `ё` is compared
as `е`. Paradigms are matched by the lemma and the POS of the lemma (homonyms by the number of shared forms), the
results are in `result/compare/`:
- `summary.tsv`: pairs, equal pairs, lemmas of one dictionary only, by POS;
- `categories.tsv`: kinds of differing forms, e.g. `ADJ_SHORT: only aot`, `N 2: only aot` (the second genitive);
- `groups.tsv`: pairs with the same differences, written as endings after the common stem, with the Wiktionary
  templates and examples;
- `pairs.tsv`: the differences of each pair;
- `only_wiki.tsv`, `only_aot.tsv`: unmatched lemmas, for a Wiktionary lemma the aot lemmas sharing its forms;
- `type_grammems.tsv`: differences of `$type_grm`;
- `accepted.tsv`: the pairs with a decision in `compare_decisions.json`, they are not in the groups.

`compare_decisions.json` is the list of reviewed differences (a JSON list of objects, `indent=4`, read and
written by `decisions.py`: `lemma`, `pos`, `reason`, `differences` as in `pairs.tsv`, an optional `comment` on what exactly is wrong, `wiktionary_fix`: what to change in the Wiktionary
article for a `wiki_error`, `wiktionary_status`: set by hand when the article is edited or patrolled). A decision holds for these exact differences, if they change, the pair comes up again.
The grammem `arch` is removed before the comparison, so a form added to aot as obsolete is not a difference.
The patronymics of aot (`patr`: `Абакарович` in the paradigm of `Абакар`) are not compared, Wiktionary gives them
in separate articles. With `name` and without the patronymics the equal noun pairs went from 70134 to 71656.
The comparatives with `по-` of aot (`покраснее`, `A compar,2`) are not a difference if the Wiktionary article gives none
of them: only 306 of 2843 adjectives with a comparative have them, the other articles do not mention them; the form is
normative (a softened comparative, it is formed of any synthetic one), aot is kept.
Reasons:
- `wiki_no_form`: aot has the second genitive, the optional parameter `Р` of the article is empty, aot is kept;
- `wiki_error`: the form of Wiktionary is wrong for this category (`блинов` in the parameter `Р`), it is not added;
- `wiki_doubtful`: the form is doubtful, it is not added until it is checked in a corpus;
- `convention`: the dictionaries classify the form differently and both are right (`лучший` is the superlative of
  ХОРОШИЙ in aot and the comparative in Wiktionary; Ushakov: "сравн. к хороший");
- `aot_adjective`: the participle of Wiktionary (`уважаемый` of `уважать`) is a separate adjective in aot
  (`УВАЖАЕМЫЙ A`), not an error of Wiktionary.

`python wiktionary_fixes.py` fills `wiktionary_fix` of the `wiki_error` decisions that have none, from the template of
the article and the comment: the aspect (`{{гл ru 4c-т-сяСВ}} → {{гл ru 4c-т-ся}}` for `вводиться`; a biaspectual verb
has `|2в=1`: `мобилизовать`), the imperative (the variant `-ь`, `-и`, `-г` of the template: `{{гл ru 4a-гСВ}} →
{{гл ru 4a-ьСВ}}` for `вклинить`; a stem of `гл ru 1a` without its vowel: `основа=обка́рмлив`), an intransitive verb
with a passive participle (`добавить |НП=1`: `стекать`), otherwise `проверить: ...`. The template names are checked
against the templates of the dump; edit one article and look at the preview before the next ones of the same kind.

`python check_wiktionary_fixes.py` checks the fixes that change the inflection template: the template of the article
with its parameters (or the parameters of the fix) gets the new name and is expanded with `wikitextprocessor`, as the
page would be rendered after the edit; the expanded table must have every personal form and imperative of aot for a
verb, every form for a noun (`result/wiktionary_fixes_check.tsv`; the obsolete forms and the inclusive imperative
`-емте` are not asked). Renaming the template alone is not always enough: `{{гл ru 4c-т-ся}}` → `{{гл ru 4c-т-сяСВ}}`
gave `загоро́ду́сь`, the variant `СВ` takes the alternated stem from `основа1` and the stressed one from `основа2`
(`находиться`, `рассердиться`), the fix of `загородиться`, `отгородиться` swaps them. 2026-12-04: 108 of 112 fixes are
right; `апаш` was written with the template of the adjective homonym, `гравировка` has a misprint `основа1=грвиро́вок`
too; `заклиниться` (the imperative) is to be checked.
`python check_wiktionary_fixes.py --write` writes the fix of a decision not sent yet as the whole new template, with
all parameters of the article, one per line, ready to be pasted into the article (the user asked for it 2026-12-04):
`загородиться: заменить шаблон на` + the template + the short fix in parentheses; the fixes of a parameter
(`добавить |2в=1`, `добавить |НП=1`) too. 126 fixes are written so, 147 of 150 checked give the forms of aot (left:
`выпучиться`, `распределитель` above, `здравствовать` lacks `здрасте`, a colloquial form of aot).
A form of the expanded table with `й` after a consonant is broken: `{{гл ru 4a-сяСВ}}` without the mark of the
imperative gave `закли́нйся`; the fix of `заклиниться` is `{{гл ru 4a-ь-сяСВ}}` (`закли́нься`, as the article has
now). The stress marks are removed before the comparison, the breve of `й` is kept.

## The plural of nouns with sing_tant
```
python add_sing_tant_plurals.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
In aot.ru `sing_tant` (дфст, de facto singularia tantum) means that the plural exists but is rarely used: the rule
`Rule_DeadPlurals` of MAPost removes the plural readings of such a word if the context is not plural (`из Москвы` is
genitive singular only). So a paradigm with `sing_tant` should have the plural, as `АБАДАН` has, but 8206 nouns had
`sing_tant` and no plural forms: 2220 toponyms (`МОСКВА`, `ИТАЛИЯ`) and 5986 other nouns (`ФТОРИРОВАНИЕ`,
`АГРОПРОМЫШЛЕННОСТЬ`). The plural is used in Flibusta: `по Парижам`, `в разных Италиях`, `двух павших Римов`,
`с повизгиваниями`, `в сингулярностях`. The script takes the plural from the Wiktionary dictionary (`result/mrd`): a
paradigm with the same lemma and the same singular forms (one of them may have more: the second prepositional of aot,
`Италиею` of Wiktionary); the stem is shortened if the plural has a fleeting vowel (`Авдеевка` -> `Авдеевок`), the
stress of the new forms is unknown, `sing_tant` is kept. The first run (`--toponyms-only`) added the plural to 658
toponyms, the second one to 2363 other nouns. `sing_tant` is removed if the plural is frequent in Flibusta
(`sing_tant_plurals_flibusta.tsv`: the dative, instrumental and prepositional plural that are not forms of other words
of aot, the sum >= 20; 17 nouns: `объятье` with `в объятьях` 5572, `пицца`, `мехмастерская`, `целеуказание`). `ЛЕТО`
is excluded: `лета`, `лет` are the plural of `ГОД` in aot, the plural of `ЛЕТО` would double `двадцать лет`. The list of
the added forms is `result/sing_tant_plurals.tsv`; 5128 nouns have no such paradigm in Wiktionary, 51 have several
different ones.

## Obscene words
```
python add_obscene_words.py
slf_convert --to-mrd --slf result/obscene.slf --mwz ../data/Russian/project.mwz --user guest
```
A word is obscene if all meanings of its article have the mark `{{обсц.|ru}}` (`is_obscene` of `src/utils/wiki.py`,
683 articles: `пиздец`, `ебать`, `долбоёб`); an article with an obscene meaning among others (`банан`, `палка`) is an
ordinary word, its obscene meaning is not a morphological difference. The flag `is_obscene` of the cache was computed
by the marks `{off}` and `{offensive}` before (`агрегат`, `банан`), `cache_dump.py` computes it this way now; it is
not used to filter articles. The script writes the paradigms of the export (`result/wiktionary.slf`) of these
articles whose lemma with its part of speech is not in aot.ru (the interjection `ебать` is not the verb), `slf_convert
--to-mrd` adds them to aot: 680 paradigms, 2 lemmas were in aot (`хуй`, `пизда`), 46 articles have no paradigm (forms
with an article of their own: `спизженный`, `проебав`; failures: `еть`, `выёбистый`). Articles that differ by `ё` only
(`ёбаный` and `ебаный`) are one lemma: a paradigm that is a part of another one if `ё` is `е` is dropped. The stress of the added words is
unknown (the slf export loses it).

```
python mark_obscene.py
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The obscene words are marked by the type grammem `obsc` (обсц, `rObscene` of `agramtab/RusGramTab.h`): the script
adds it to the type grammems of the lemmas of aot.ru equal to the titles of the obscene articles (682 lemmas, also
`хуй`, `пизда` that were in aot), the codes of the new combinations of type grammems (`inanim,obsc`, ...) are added to
`gramtab.json`. The lemmatizer shows `ПИЗДЕЦ С обсц,но`.

## Adverbs по-...ски
```
python add_po_ski_adverbs.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json --user guest
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
Adjectives in -ский/-цкий had in aot.ru the fictitious short form `ADJ_SHORT pl` in -и (`абакански`): the lemmatizer
found it after the hyphen of an unknown `по-абакански`, so the word was predicted as a short adjective. The script removes
this form where it is the only short form (11244 adjectives, `крутобоки` is kept) and adds the adverbs as lemmas: 524
adverbs of Wiktionary and 702 words of the Flibusta corpus (`po_ski_flibusta.tsv`, the ddc query
`count(/^по-.+[сц]ки$/i) #by[$w]`) with the frequency >= 3 whose adjective (`абаканский`, `морской`) is in aot.ru or in
Wiktionary; a frequent misspelling without such an adjective (`по-джентельменски`, 210) is not added. The stress is taken
from the adjective or from the Wiktionary article. The list of the added adverbs is `result/po_ski_added.tsv`.

An unknown `по-...ски` is predicted as an adverb by the prediction base: the lemmatizer (`Lemmatizers.cpp`) does not
predict a hyphenated word by a known suffix inside its last part (`по-абакански` -> `кански` of `Канск`).
After the change of the dictionary the dependent dictionaries are rebuilt: `cmake --build . --target morph_gen_on_Russian BinDicts`.

## Obsolete gerunds
```
python mark_arch_gerunds.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The gerunds of perfective verbs in -я/-ясь/-а/-ась (`вдохновя`, `вооружась`, `вспомня`) next to the gerunds in
-в/-вшись get the gramcode `Fs` (ADV_PARTICIPLE act,past,arch), 2728 forms; `вспомня` was marked as present. Wiktionary
gives only `вдохновив`, in the Flibusta corpus the forms in -я are 4.3% of the gerunds of these verbs, 2153 of them do not
occur at all (`arch_gerunds_flibusta.tsv`). Not changed: the verbs without a gerund in -в (`придя`), 531 forms that
Wiktionary gives (`возвратясь`) and 37 forms frequent in Flibusta (the share >= 20%, the frequency >= 5: `скрепя`,
`очертя`, `воротясь`). The list of the changed forms is `result/arch_gerunds.tsv`.
`compare_with_aot.py` does not count an obsolete form of aot that Wiktionary does not give as a difference.

## Obsolete inclusive imperative
```
python mark_arch_inclusive_imperative.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The inclusive imperative in -мте/-мтесь (`напишемте`) that does not occur in the Flibusta corpus
(`inclusive_imperative_flibusta.tsv`, the ddc query `count(/мте(сь)?$/i) #by[$w]`, 320 words) gets the new gramcode `Mt`
(V act,imp,1p,pl,arch) of `gramtab.json`: 14710 of 14836 forms. The forms of the corpus are kept: `пойдемте` (33464),
`идемте` (18989), `пройдемте`, `споемте`, `выпьемте`, 126 forms. The forms are regular and are not removed. The forms
without -те (`сделаем`) coincide with the future and are not changed. The list of the changed forms is
`result/arch_inclusive_imperative.tsv`.

The inclusive imperative that neither Wiktionary gives nor Flibusta has as a form in -те is removed
(`prune_inclusive_imperative.py`, run after `mark_arch_inclusive_imperative.py`): 1329 verbs, mostly biaspectual ones
(`организуем`), whose Wiktionary table `гл ru 2a` has no cell for it. Before that the contexts with "!" were looked for
in Flibusta (the form before "!" without "мы"), the 149 verbs that have them were reviewed by hand: 52 verbs keep the
imperative (`– Атакуем ! – отрепетовал Левшин`, `Ребята , все выбегаем !`), the others are promises (`Сейчас
организуем !`), performatives (`Обещаем !`), `давай` + the form or other words. The decisions are in
`inclusive_imperative_reviewed.tsv`. The forms without -те stay in the paradigm as the future.

## Comparatives equal to the forms of the adjective
```
python prune_own_homonym_comparatives.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
aot.ru gave a comparative to adjectives with a soft stem or a stem in a sibilant or ц, and the comparative forms were
the neuter and the feminine forms of the adjective itself: `последний` had `последнее`, `последней` (`A compar`) and
`попоследнее`, `попоследней` (`A compar,2`), so did `будущий`, `ведущий`, `верхний` (658 adjectives, -щий 346, -ний
123, -чий 69, -жий 49, -ший 39, -цый 23). Their frequency in a corpus is meaningless, the forms are the forms of the
adjective. The comparatives are removed (615 adjectives), unless the Wiktionary paradigm has a comparative (43:
`свежий`, `горячий`, `древний`, to be reviewed). `поздний` with `позже` is not touched.

The short forms of these adjectives were mostly fictitious too (`будущ`, `последня`, `ведущ`; Wiktionary builds them
by the template as well). The short forms m+f+pl were counted in lowercase in the Flibusta corpus (the neuter in -е is
mostly an adverb: `умоляюще` 12024 against `умоляющ` 1); the short forms are kept if they are >= 1% of the nominative
and >= 10 and their contexts (5 per form) show short forms: `похож`, `схож`, `вхож`, `свеж`, `могуч`, `всемогущ`; 10
adjectives above the threshold are noise (`кари` = карри, `сидячи` is a gerund, `будня` of `будень`), 14 below the
threshold were checked and kept (`рыж`, `общи`, `подходяща`, `погож`). The decisions are in
`own_homonym_short_forms.tsv`, 114 adjectives keep the short forms, 484 lose them, 4284 forms are removed in all
(`result/own_homonym_comparatives.tsv`). The lines of `Dicts/Morph/Russian/HomonymFixList.txt` of RML with the removed readings
(`вещей`, `вещи` of `вещий`, `будни` of `будний`) are deleted, otherwise `StatDatBin` fails. The comparison: equal
adjective pairs 8146 -> 8404, `A compar: only aot` 9295 -> 8885.

The frequency list of the Flibusta word forms (`ddc_stats ... Token dump-freq` of the 4 parts, lowercase, without the
words with a stress mark or U+2011) is `~/data/flibusta/wordfreq.tsv`; it has no case, so the counts of rare forms were
taken from the ddc server (`@form`, case sensitive).

## Adverbs in -е
```
python add_adverbs_in_e.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The short forms removed above included the neuter in -е (`умоляюще`), which is mostly an adverb in the corpus, and aot
had no such adverb. Of the 478 forms in -е, 82 are added as adverbs (`adverbs_in_e.tsv`, the voices of each one):
42 have an adverb article of Wiktionary and occur in Flibusta (`умоляюще` 11831, `негодующе`, `скучающе`, `ликующе`,
`невидяще`, `подобающе`), 4 have only the Wiktionary article (`горне`, `веще`, `настояще`, `предвесенне`: the long tail,
the corpus has other words or nothing), 36 have no article, but their contexts in Flibusta (lowercase, frequency >= 5)
show the adverb (`шипяще процедила`, `тянуще завыла сирена`, `было очень как-то домашне`). `непригоже` is also PRED, as
in Wiktionary. Not added: forms whose contexts show other words (`суще` of `суще­ство`, `колюще` of `колюще-режущий`,
`последне`, `следующе` are misprints) and forms with the frequency < 5 and no Wiktionary article (363). The stress is
taken from the Wiktionary article or from the adjective (the same vowel from the end of the word); the list of the
added lemmas is `result/adverbs_in_e_added.tsv`.

## Comparatives of aot only
```
python prune_aot_comparatives.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
After the comparatives of Wiktionary were taken from the rendered pages, 8121 adjectives had a comparative in aot only
(`A compar: only aot`); most of them are relative adjectives that aot gave a comparative by the template
(`абажурнее`, `черешковее`, `выхухольнее`). The voices, in `compar_only_aot.tsv`:
- Wiktionary: an explicit no (`~` in the index, "Сравнительная степень не образуется", 64), a hidden yes (`степень=` is
  given, but `прил ru 1*a` with an empty `тип` does not show it, 409: often a copied default, `золотовалютнее`),
  silence (the parameter is empty) with the type `качественное`, `относительное` or none; the type is a weak voice
  (`ответственнее` 443 is `относительное`);
- Flibusta: the frequency of the comparatives without `по-` in `~/data/flibusta/wordfreq.tsv`; a form of another word is
  not counted (`клубней` of `клубень`, `колоколен`), a comparative of another word is (`подробнее`, `меньше` of МАЛО);
- Claude: 5 Flibusta contexts of each form with the frequency 1-4 (the comparative cues `чем`, `ещё`, `гораздо`,
  `некуда`, `кто из них`, a neighbouring comparative were found automatically, the 213 lemmas without a cue were read,
  40 with a cue were checked: 2 errors); the meaning of the adjectives with the frequency 0 and a Wiktionary yes.

Kept (1821): Flibusta >= 5 (923; `пологий` has `положе` 135 against the explicit no), Flibusta 1-4 and Wiktionary
yes (150), the contexts show a comparative (664: `бывалее меня`, `захолустнее которой`, `желторотее не бывает`),
Flibusta 0, a hidden Wiktionary yes and a qualitative adjective (47: `постыднее`, `эгоцентричнее`), Wiktionary gives
the comparative on the page (37: `лимоннее`, `коммунальнее`; aot has `-ней` too, so the pair differed). Removed (6300):
Flibusta 0 and Wiktionary no or silent (5915), Flibusta 0, a hidden Wiktionary yes and a relative adjective (272:
`золотовалютнее`, `тоннельнее`), the contexts show other words (113: misprints `безлопастнее`, nouns `кандальней`,
`сводней`, `гарней` is Ukrainian). All comparative forms of such an adjective are removed, also those with `по-`:
25281 forms of 6301 paradigms (`result/aot_comparatives_removed.tsv`). The comparison: equal adjective pairs
9738 -> 14450, `A compar: only aot` 7922 -> 1622.

## Short forms of aot only
```
python prune_aot_short_forms.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
python add_adverbs_in_e.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json \
    --decisions adverbs_in_o.tsv --report result/adverbs_in_o_added.tsv
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
2164 adjectives had short forms in aot, and their Wiktionary paradigm had none of the differing ones (`ADJ_SHORT:
only aot`); most of them are relative adjectives that aot gave short forms by the template (`абиетинов`, `ранговы`).
The voices, in `short_only_aot.tsv`:
- Wiktionary: the table has short forms (`1*a` shows them by default), they are marked `*` (assumed or difficult), or
  the table has none; the type `качественное` or `относительное`;
- Flibusta: the frequency of the short forms m, f, pl in lowercase from the ddc server (case sensitive: `Малахитова`,
  `Туева` are surnames; the neuter is mostly an adverb and is not counted; a form of another word is not counted);
- Claude: 5 contexts of each form (the predicative cues `был`, `стал`, `очень`, `слишком`, a pronoun before the form
  and a punctuation mark after it were found automatically; the 204 lemmas without a cue and the 125 with a weak one
  were read, 40 with a strong one were checked); the meaning of the qualitative adjectives without corpus evidence.

Kept (782): the Wiktionary table gives short forms (251: `авизна`, its masculine is missing: the difference is a
`different` one), the short forms are forms of a verb too (207: `загорел`, `утомлена`, `устал`: the corpus does not tell
them apart), the contexts show short forms (320: `гиблы`, `узкогруд`, `половозрел`, `термостоек`, `ночь была черна и
безлунна`), a qualitative adjective (4: `бестолков`, `брав`). Removed (1382): Flibusta 0, Wiktionary has no short
forms (1224), a relative adjective typed as qualitative (29: `асбестов`, `таможен`), the contexts show other words
(129: surnames, nouns `круторог`, `мохноног`, the genitive plural `берцов`, `квинтов`, folk forms `шкатулка
малахитова`, Ukrainian text). All short forms of such an adjective are removed: 5059 forms
(`result/aot_short_forms_removed.tsv`).

The neuter short form is often an adverb that aot has nowhere else: 91 of them are added as adverbs
(`adverbs_in_o.tsv`, the voices of each one, `result/adverbs_in_o_added.tsv`): 34 have an adverb article of
Wiktionary and occur in Flibusta (`небывало` 1552, `образцово`, `спокойненько`, `внепланово`, `фиолетово` is also PRED),
4 have only the article (the long tail), 53 occur >= 5 times and their contexts show the adverb (`упреждающе
зарычал`, `пробно крутанула`, `широченно улыбнулся`, `тысячеголосо разнеслось`, `средневеково выглядит`). Not added:
the first parts of compounds split by the tokenizer (`ремонтно – восстановительные`, `торгово – промышленной`), folk
forms (`чрево китово`), nouns (`палево`), misprints. The lines of `HomonymFixList.txt` with the removed readings (`дюймов`,
`прессов`, `споров` as short forms) are deleted. The comparison: equal adjective pairs 14450 -> 15777,
`ADJ_SHORT: only aot` 1765 -> 383.

## Composite forms of adjectives
```
python add_composite_forms.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The first part of a compound adjective (`ракетно-космический`, `русско-японский`, `сине-бело-красный`) is a very
productive form of the adjective. It is a form of the paradigm with the new grammem `compos` (композ, `rComposite` of
`agramtab/RusGramTab.h`), written with the hyphen at the end: `ракетно- A compos`. `add_composite_forms.py` gives it to
all 41726 adjectives in -ый, -ой, -ий by the rule (the stem + `о`; after a soft consonant or a sibilant + `е`:
`сине-`, `рабоче-`; `-ический` -> `-ико-`: `химико-`) and adds irregular forms with a truncated stem frequent in
Flibusta (`англо-` and `английско-`, `франко-`, `австро-`, `греко-`, `финно-`, `медико-`, `юго-`, `северо-`).

The lemmatizer (`predict_hyphen_word` of `lemmatizer_base_lib/Lemmatizers.cpp`) looks for `first_part + "-"`; if it is
found, the analyses of the second part get the first part as written: the lemma of `ракетно-космической` is
РАКЕТНО-КОСМИЧЕСКИЙ (before: РАКЕТНЫЙ-КОСМИЧЕСКИЙ, the lemma of the neuter short form `ракетно` replaced the part), a
word of three parts is analysed recursively (`сине-бело-красный`, before also СИН-БЕЛО-КРАСНЫЙ). The form never equals
a word of a text without the hyphen, so it does not add homonyms; a word with a suspended hyphen (`ракетно- и
космической`) is analysed as the composite form. The neuter short forms are no longer needed for compounds: 1382
relative adjectives lost them (see "Short forms of aot only"), 39 thousand words of Flibusta (`русско-японской`,
`немецко-фашистских`) never had them. `compare_with_aot.py` skips the composite forms, Wiktionary does not give them.
The expected lemmas of `PredictTestRussian` (`ЗАПАДНО-СИБИРСКИЙ`, `ФИНАНСОВО-ЭКОНОМИЧЕСКИЙ`) and of the syntax test
(`МОГУЧЕ-ДЕЙСТВЕННЫЙ`) are changed accordingly.

## Short forms of Wiktionary only
```
python add_wiki_short_forms.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
1755 adjectives had no short form in aot, while their Wiktionary paradigm had short forms not marked as assumed or
difficult (`ADJ_SHORT: only wiki`). The voices, in `short_only_wiki.tsv`: Wiktionary (`editor`: the article gives
`краткая=` or the forms, 412; `template`: the template shows them by default, `прил ru 1*a`, 1342; `module`: the Lua
module of `прил-ru`, 1), the lowercase Flibusta frequency of the forms m, f, pl from the ddc server, the contexts
(read as for "Short forms of aot only"). Added (255; `всякий` is PA in aot and is not changed): the contexts show
short forms (`непредсказуем` 5991, `низковат`, `традиционен`, `боеготов`, `пафосен`, `неподъемен`, `вариативен`,
`коррупционен`, `многофакторна`, `полумертв`, `политкорректен`). Not added: no corpus evidence (1386: one voice of
Wiktionary, mostly the default of the template, `резервуарен`, `газокислороден`), the contexts show other words (80:
folk full forms of soft stems `дальня родственница`, `прежни годы`, `с рання`, Ukrainian text, broken words
`сенти­ментален`, `недолжен` for `не должен`), the forms are forms of a verb too (33: `организован`). The forms and
their stress are taken from the Wiktionary paradigm, 1020 forms (`result/wiki_short_forms_added.tsv`; the stress is
unknown for 52 forms with two stress marks, `то́чны́`). The comparison: equal adjective pairs 15777 -> 15999,
`ADJ_SHORT: only wiki` 1755 -> 1500.

## Words added by hand
```
python add_manual_words.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The substantives БЫВШИЙ, БЫВШАЯ (N anim, declined as ВЕДУЩИЙ, ВЕДУЩАЯ; `мой бывший опять звонил`: 10-20% of
`бывший`/`бывшая` after a possessive pronoun in Flibusta, Wiktionary has the meaning `{{субст.}}`), the form ВСЯК of
the substantive pronoun and of the pronoun-adjective ВСЯКИЙ (`всяк норовит` 87%, `всяк человек` 13% of 200 contexts).
The note ДО (N neu,0, as РЕ: aot had `ре`, `ми`, `фа`, `соль`, `ля`, `си`, but not the homonym of the preposition); the
Mapost rule `Rule_DO` (`Source/synan/MAPostLib`, the test `TestMapost/test/Russian/do.txt`) removes the note before a
genitive or a number (`до 5 часов`, `до вечера`), it stays in `ноту до`, `до мажор`, `в до миноре`; `HomonymFixList.txt`
gives the preposition the weight 10000 and the note 1.
The childish noun КАКА (`ка́ка`, as БЯКА inanim; aot had only the indeclinable name `Кака`): its forms `как` and `какой`
are homonyms of the most frequent words, the Mapost rule `Rule_KAK` (the test `TestMapost/test/Russian/kak.txt`)
removes the noun from `какой` always and from `как` unless a number or a word of quantity is before it (`много как`,
`несколько как`); `каку`, `каки`, `каке` keep it.

## Past gerunds of imperfective verbs in -овать
```
python add_imperf_gerunds.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
781 imperfective verbs in -овать/-евать and ФАВОРИЗИРОВАТЬ had only the gerund in -вши in aot (`мотивировавши`), and
Wiktionary gives -овав for 764 of them (`ADV_PARTICIPLE act past: different`). The past gerund of an imperfective verb
is rare in Flibusta (`читав` 33 against `прочитав` 15040, `агитировав` 0); the forms in -овав of these verbs occur 1080
times, mostly of verbs that are biaspectual in Wiktionary (`мотивировав` 442). The decisions are in
`imperf_gerunds.tsv`: added (45) the forms with at least two different gerund contexts (`отказался, мотивировав это
тем`, `ни разу не пробовав`, `игнорировав вопрос`, `не мудрствовав лукаво`); not added: no form in Flibusta (664,
one voice of Wiktionary), one gerund context (43), other words (30: broken perfectives `по газовав`, typos `он
чувствовав голод`, broken participles `существовав ших`). The new form takes the gramcode and the stress of the form in
-вши (`result/imperf_gerunds_added.tsv`).

## Aspect of verbs
```
python set_verb_aspects.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The aspect of 659 verbs differs in aot and Wiktionary (`verb_aspects.tsv`). Wiktionary takes the aspect from the
template and the template is often wrong (`вводиться` has `гл ru 4c-т-сяСВ`, `возмечтать` has `гл ru 1a` without
`СВ`). Two Flibusta tests, calibrated on 112 verbs where aot and Wiktionary agree: the imperfective frame `будет /
начал / стал / перестал / продолжал` + the infinitive (imperfective verbs: the median 9.5% of the infinitive,
perfective: 0.2%) and the past gerund in -в/-вшись (imperfective: 0, perfective: 21%, biaspectual: 3.1% and 2.8%).
The contexts of the 92 verbs where Flibusta differs from aot were read: the modal `надо / можно будет` takes
perfectives (`надо будет поспрашивать`) and rare imperfective uses of biaspectual verbs are real (`земля перестала
родить`). Changed 60 verbs (`result/verb_aspects_changed.tsv`): imperfective 20 (`афишировать`, `дегустировать`,
`лоббировать`, `дуться`, `продюсировать`), biaspectual 30 (`анонсировать`, `мотивировать`, `делегировать`,
`клонировать`, `разминировать`), perfective 10 (`купиться`, `повскакивать`, `воспрепятствовать`, `подкорректировать`).
Kept 599: Flibusta agrees with aot (116, errors of Wiktionary), no evidence (451), the contexts show the aspect of aot
(32: `рапортовав, что сбил`, `родить`, `реорганизовать`). The paradigm follows the aspect (pres/fut personal forms,
the present participles and gerund); the new present participles and gerunds are those Wiktionary gives, with its
stress (`нанося́щийся`). The comparison: equal verb pairs 26279 -> 26318.

## Imperative in -и / -ь
```
python fix_imperatives.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The imperative of the 2nd person singular differs in aot and Wiktionary for 397 verbs (`imperatives.tsv`), mostly -и
/ -ь (`всунь` / `всуни`). The voices are the lowercase Flibusta frequencies of the singular and plural forms without
homographs (`голуби` is a noun, `выволочь` an infinitive, `вывесите` the future). Changed 11 verbs
(`result/imperatives_changed.tsv`): the form of Wiktionary replaces that of aot (`приструни` 85 against `приструнь` 1,
`лыбься` 115, `скинься` 23, `пригуби` 29, `вытянись` 17, `стопори`, `угоразди`) or is added (`пополощи` next to
`пополоскай`). Kept: Flibusta prefers aot (60: `всунь` 69 against `всуни` 0, `восполни`, `высиди`), errors of
Wiktionary (23: `вклинй`, `впялйся` with й after a consonant, `вороши` for `наворошить`, `раскрутись` for
`раскутиться`), no clear majority (56), no form in Flibusta (244), homographs only (3). The kept pairs whose only
difference is the imperative are in `compare_decisions.json` (54 wiki_error, 169 wiki_doubtful). The comparison:
`V act imp: different` 1243 -> 1010.

## Past passive participles of Wiktionary only
```
python add_wiki_participles.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The verbs whose Wiktionary paradigm has the past passive participle and whose aot paradigm has none (525). 29 of
them are not differences of aot: the table of an imperfective verb gives the participle of the perfective one
(`пройденный` of `проходить` is `ПРОЙТИ` in aot, `побеждённый` of `побеждать`), or aot has it as an adjective
(`примкнутый`, `желанный`). The others (496) are in `participles_only_wiki.tsv`; the voices: Wiktionary, the frequency
of the participle forms without homographs in Flibusta + Wikipedia (the ddc server on migalka searches both), the
contexts. Added 75 verbs, 2325 forms (`result/wiki_participles_added.tsv`): `с блеском отпраздновано`, `обидчик покаран`,
`пнутый скоморох`, `закурил стрельнутую сигарету`, `был зашикан`, `по сусекам скребён`; ЗАЩЕКОТАТЬ, ПОЩЕКОТАТЬ, ХВАТИТЬ
are not applied: two aot verbs without the participle. Not added: no form in the corpus (302), one use (42), other
words in the contexts or fewer than two participle uses (42: `вран`, `снована` for `основана`), forms of other words
(22: `бешен` of `бешеный`, `ждан`, `минут`: the participles must not add homonyms of other words), the participle of
another verb (7: `сверженный` of `свергнуть` in the table of `сверзить`), adjectives (`шибанутый`, `долбанутый`). The
short form `-нут` of a verb in `-нуть` is also its future (`толкнут`), as in 454 of 455 aot verbs in `-нуть` with the
participle. The forms and gramcodes come from `result/mrd`, the stress from `result/verbs.jsonl` (the slf of
Wiktionary has no stress marks; ё is stressed: `напылённый`); 399 forms of participles of separate articles without
stress (`артикулированн|ый`) have the stress unknown. The comparison: `PARTICIPLE pass past: only wiki` 521 -> 454,
equal verb pairs 26328 -> 26379.

## Past passive participles of aot only
```
python remove_aot_participles.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The verbs whose aot paradigm has the past passive participle and whose Wiktionary paradigm has none (368,
`participles_only_aot.tsv`). The silence of Wiktionary is a voice only if the verb is intransitive there: the table of
an imperfective verb `гл ru 2a` shows no past passive participle without `ПричСтрадПрош`. Removed the participles of 36
verbs, 1116 forms (`result/aot_participles_removed.tsv`): Wiktionary gives the verb as intransitive, the corpus
(Flibusta + Wikipedia) has no form (29: `понабреханный`, `превалированный`, `диффундированный`, `сигналенный`,
`съязвленный`) or only other words (7: `отчаленный крик` for `отчаянный`, `повранном поясе` for `повреждённом`, `удружена
левица` in Serbian), and the verb has no transitive use (Claude; the list was confirmed by the user). Kept: Wiktionary has
the form in another article (26: `концентрированный`), the table hides it (185: `маскированный`, `листованный`), the
corpus has the participle (54: `отёсанный` 1618, `нафаршированный`; 26 with one or two uses: `болтанные яичницы`, `был
матерно отлаян`), a transitive use (27: `отбурить скважину`, `щепать лучину`), doubtful (14: `воскликнуть`,
`рапортовать`). The kept pairs of both halves whose only difference is the participle are in `compare_decisions.json`
(132 wiki_no_form, 307 wiki_doubtful, 7 wiki_error). The comparison: `PARTICIPLE pass past: only aot` 365 -> 200, `only
wiki` 454 -> 140 (the accepted pairs included), equal verb pairs 26379 -> 26398.

## Superlatives of aot only
```
python prune_aot_superlatives.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
aot has the synthetic superlative (`A superl`: `богатейший`, `наиподробнейший`) for 522 adjectives, Wiktionary gives
it for none: its silence is not a voice. The decisions are in `superl_only_aot.tsv`, as for the comparatives of aot
only: the frequency of the forms without homographs in the ddc server on migalka (`простейшие`, the title `Светлейший`
are not counted), the contexts of the forms with the frequency 1-4. The corpus matters: with the Flibusta books of >= 14
ratings 65 adjectives had no form, with the books of >= 3 ratings, the books of Russian writers with a Wikipedia
article (`правейший кадет`, `правейший меньшевик` of the memoirs and the history of the revolution) and Wikipedia only
13. Removed the superlatives of these 13 adjectives, 351 forms (`result/aot_superlatives_removed.tsv`):
`зеркальнейший`, `хозяйственнейший`, `добровольнейший`, `фиолетовейший`, `рыхлейший`. Kept: the frequency >= 5 (485:
`милейший` 23620), the contexts show the superlative (24: `первобытный, животнейший ужас`, `озорнейший гоголевский
рассказ`, `родственнейшею из душ`). 249 kept pairs whose only difference is the superlative are in
`compare_decisions.json` (wiki_no_form). The comparison: `A superl: only aot` 521 -> 259, equal adjective pairs 15999 ->
16006.

## Present passive participles of Wiktionary only
```
python add_wiki_participles.py --tense pres --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The verbs whose Wiktionary paradigm has the present passive participle and whose aot paradigm has none (399,
`participles_pres_only_wiki.tsv`). 14 of them are adjectives of aot (`уважаемый`, `слышимый`, `гонимый`). The short
masculine form is also the 1st person plural of the verb (`несом`, `чешем`), as in all aot verbs with the participle:
this homonymy within the paradigm is allowed, a form of another word is not (10: `зовом`, `пасом`, `гнётом`). Added 67
verbs (68 decisions; ПОДЁРГИВАТЬ has two imperfective aot homonyms), 2077 forms (`result/wiki_pres_participles_added.tsv`), the contexts show the participle of a transitive verb:
`несомый на крыльях удачи`, `колеблемые лёгким волнением`, `оброки, платимые натурой`, `дискутируемой поправки`,
`стерегомый белыми собаками`, `протестуемый мною вексель`, the bookish `чтомыми о спасении`, `ратуемы лукавыми
помыслами`; of two aot homonyms the imperfective one gets it (`избегать`). Not added: no form in the corpus (236),
fewer than two participle uses (27), other words (20: the verb `лицезреем`, Ukrainian `кажемо`, nouns `трясом`, misprints
`невередимым`), errors of speech of intransitive verbs (24, Claude: `стекаемой жидкостью`, `не иссякаемый голод`,
`срабатываемых ловушек`, `простаиваемых квартир`). The skipped pairs whose only difference is the participle are in
`compare_decisions.json` (172 wiki_doubtful, 23 wiki_error). The comparison: `PARTICIPLE pass pres: only wiki` 343 ->
101, equal verb pairs 26398 -> 26421.

## Comparatives of aot restored
```
git show 34ea8df^:data/Russian/morphs.json > old_morphs.json
python restore_aot_comparatives.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json \
    --old old_morphs.json --freq FREQ.tsv
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
`prune_aot_comparatives.py` removed the comparatives of 6301 adjectives with "no form in Flibusta" while the ddc server
had only the Flibusta books with >= 14 ratings (3.3e9 tokens). With the full corpus (Flibusta with >= 3 ratings, the
books of Russian writers with a Wikipedia article, Wikipedia) 1235 of them have the comparative: the user decided to
restore all of them, 4956 forms with their gramcodes and stress from the dictionary before the removal, also those with
`по-` (`restored_comparatives.tsv`: 370 with >= 5 uses, `безыскусственнее` 28, `фосфорнее`, `коряжистее`; 865 with 1-4,
`"Термит" стал еще ракетнее`, `червивее`, `фарфоровее`). FREQ.tsv: the lowercase counts (`ddc_freq_lower.py`) of the
comparatives without `по-`; a form of another word of aot is not counted. 5059 adjectives stay without a comparative,
6 had two old adjectives. The canon of `test_lem/test/Russian/test.txt` has the comparative of РАКЕТНЫЙ again. 1118
restored pairs whose only difference is the comparative are in `compare_decisions.json` (wiki_no_form). The comparison:
equal adjective pairs 16006 -> 14887, `A compar: only aot` 1738.

## Short forms of aot restored
```
git show 23a94bb^:data/Russian/morphs.json > old_morphs.json
python restore_aot_short_forms.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json --old old_morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
`prune_aot_short_forms.py` removed the short forms of 1382 adjectives with the small corpus. In the full corpus 409 of
them have a form m, f or pl (lowercase, not a form of another word of aot), but unlike the comparatives the counts are
mostly other words, so the contexts were read (`restored_short_forms.tsv`): 100 show a predicative short form and get
their 378 short forms back with the gramcodes and stress of the dictionary before the removal (`полковник был молод,
широкоплеч, бритоголов`, `эмали атмосферостойки`, `язык совершенно суконен`, `воздух был цветочен и прян`, `земля
обетованна`); 309 are other words: folk full forms of an attribute (`батистовы рукава`, `шкатулка малахитова`), nouns
(`внучат`, `мотострелков` 3402, `бомбов`), names (`айвов`, the German `ist` 19586), broken words. A form with a fleeting
vowel shortens the stem of the paradigm (`суконен` of `сукон|ный`); the first run of `restore_aot_comparatives.py`
lost `недороже` this way, it was added. 75 restored pairs whose only difference is the short forms are in
`compare_decisions.json` (wiki_no_form). The comparison: equal adjective pairs 14887 -> 14810.

## Past passive participles of aot restored
```
git show d999b79^:data/Russian/morphs.json > old_morphs.json
python restore_aot_participles.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json --old old_morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The 36 verbs whose participles `remove_aot_participles.py` removed were rechecked with the full corpus: 16 have forms,
the contexts were read. The corpus contains the dictionary of Ushakov (`ПОДОВРАННЫЙ, подовранная…`), another voice.
Restored (the rows `restore` of `participles_only_aot.tsv`, 155 forms): БУНТОВАТЬ (`в защиту бунтованного солдата` of
Solzhenitsyn), ПРИЛГАТЬ (`столько прилгано`, `истинный мир только прилган к нему`, Ushakov), СМАКЛАЧИТЬ (`пепельницу,
смаклаченную умельцем-матросом`, Ushakov), ПОДОВРАТЬ (`искусно подовранные шорки`, Ushakov), ПОДРУЛИТЬ (Ushakov:
`подрулённый (авиац.)`). The others stay removed: misprints (`отчаленный крик` for `отчаянный`, `повранном поясе` for
`повреждённом`, `дворец подовран` for `подорван`), Serbian `удружена`, nouns (`шушукан`), a short adjective (`ветерок
прислужен`, Капнист), single errors (`превалированное`).

## Short forms of Wiktionary only, rechecked
The 1386 adjectives of `short_only_wiki.tsv` with "flibusta 0" (the small corpus) were rechecked with the full corpus
(Flibusta with >= 3 ratings, the books of Russian writers with a Wikipedia article, Wikipedia): 347 have a form m, f or
pl (lowercase, not a form of another word of aot), their distinct contexts were read (a text reprinted in several
editions is one context). Added 167 adjectives, 661 forms (`add_wiki_short_forms.py --report
result/wiki_short_forms_added2.tsv`), at least two distinct predicative contexts, mostly of science and technology:
`гидроксид мышьяка амфотерен`, `множества дизъюнктны`, `точка и прямая инцидентны`, `токсины термолабильны`, `квантовая
физика нелокальна`, `Аннушка была домоседлива`, `жених был беден, нечиновен`. Not added (180): pre-reform broken
words (`акающ-ія`, `близлежащ-ій`), folk full forms of an attribute (`тутошни казаки`, `чужедальня сторонушка`), nouns
(`горнична`), broken words (`компьютерны-ми`), one context. 1039 still have no form. The comparison: `ADJ_SHORT: only
wiki` 1500 -> 1333, equal adjective pairs 14810 -> 14966.

## Past gerunds of imperfective verbs in -овать, rechecked
The 707 verbs of `imperf_gerunds.tsv` without the gerund in -овав in the small corpus (664 with no form, 43 with one
context) were rechecked with the full corpus: 234 have the form, their distinct contexts were read. Added 93 more
(`add_imperf_gerunds.py --report result/imperf_gerunds_added2.tsv`), at least two distinct gerund contexts, bookish and
church (`властвовав над Литвою`, `царствовав двадцать четыре года`, `много мужествовав и дерзость имев`, `чествовав
послов`) and modern (`дважды ассистировав партнёрам`, `первенствовав на этапе`, `шантажировав декана`). Not added (141):
broken participles (`агитировав-шие`, `господствовав-ший`), broken prefixes (`про-анализировав`, `по-рисовав`), misprints
of the past (`Полиция бездействовав`, `Махно лютовав`), Ukrainian `колдовав`, fewer than two gerund uses. The comparison:
`ADV_PARTICIPLE act past: different` 1334 -> 1242, equal verb pairs 26417 -> 26480.

## Past passive participles of Wiktionary only, rechecked
The 344 verbs of `participles_only_wiki.tsv` rejected with the small corpus (302 with no form, 42 with one use) were
rechecked with the full corpus: 140 have a form that is not a form of another word of aot, their distinct contexts were
read. Added 51 (`add_wiki_participles.py --decisions participles_only_wiki.tsv --report result/participles_added2.tsv`),
at least two distinct participle contexts: `исковыренная пулями стена`, `разлакомлен успехом`, `власть окончательно
пошатнута`, `сколько платьев было перемеряно`, `земля не сеяна, не скорожена`, `как шилом кольнутый`, `шугнутый кот`. Not
added (87): nouns in the old spelling (`созерцаніе`, `лобзанія`, `лепетаніе`), broken prefixes (`провоз-глашен`,
`при-стыженный`, `от-кровенен`), misprints of other words (`пложено` for `положено`, `тужен` for `нужен`, `подождан` for
`подождал`, `умчан`), dictionaries only (`мездрённый`, `оплытый`), Church Slavonic, fewer than two uses. The decisions of
ЗАДЕВАТЬ and ПРОБЕГАТЬ are not applied: aot has two verbs (`задевать ключи` and `задевать плечом`), the participle is
of the perfective one. 11 participles have no stress in Wiktionary (`исковыренный`, `рванутый`, `стерпленный`). The
comparison: `PARTICIPLE pass past: only wiki` is now 133, equal verb pairs 26480 -> 26517.

## Imperatives, rechecked
The 300 verbs of `imperatives.tsv` left with aot for the small corpus (244 with no form, 56 with no clear majority)
were rechecked with the full corpus: 174 have a form, the contexts of the 89 where the form of Wiktionary occurs were
read. The forms in -ите of perfective verbs are mostly the future (`вы напроказите`, `привадите`, `раззадоритесь`), and
many forms are homographs (`рознь`, `отжили`, `выволочь`, `волчья сыть`, `знахари`, the Ukrainian `прикраси`), so only
clear imperative contexts count. Applied with `fix_imperatives.py --report result/imperatives_changed2.tsv`:
- wiki (9): the form of Wiktionary replaces that of aot (`мантуль, вкалывай`, `ну, мыкни`, `ну, вызверись на меня`,
  `выметись из кабинета`, `лучше сахари`, `гробани их`, `раззявься`, `прокудахтай`, `обмашите меня ветками`);
- add (14): both forms are used (`не стебись` and `не стебайся`, `выцыгань` and `выцыгани`, `перепоясайся` and
  `перепояшься`, `волокись` and `волочись`, `хлестайся` and `хлещись`, `переполощи` as `полощи`).
Wiktionary gives `сахари` / `сахарьте`, the plural is `сахарите`. `реорганизуй` of РЕОРГАНИЗОВЫВАТЬ is an error of
Wiktionary (the imperative of реорганизовать). The others stay with aot. Equal verb pairs 26517 -> 26522.

## Aspect of verbs, rechecked
The 451 verbs of `verb_aspects.tsv` without evidence in the small corpus were rechecked with the full corpus (the
frame and gerund tests of `set_verb_aspects.py`): 181 have at least two hits of a test, 88 of them agree with
Wiktionary against aot or give a third aspect; their contexts were read. The absence of the gerund counts for the
imperfective only with >= 100 uses of the infinitive (the biaspectual verbs have the gerund in about 3% of them).
Changed 24 (`set_verb_aspects.py --report result/verb_aspects_changed2.tsv`):
- imperf (7): `некуда будет деваться` (no gerund of 105206), `буду довозить`, `начал реплицироваться`, `стал
  тампонировать`, `продолжала корреспондировать`, `стал пастушить`, `не стал досниматься`;
- imperf,perf (17): verbs in -ировать with both tests (`начал легитимировать` and `легитимировав собственную
  династию`, `стали политизировать` and `полностью его политизировав`, `будут этапировать` and `тайно этапировав`,
  `будет капитализировать рост`, `стал проповедать`), the perfectives in -ся that are also passives of aot
  (`нарубавшись пиццы`, `перезанимавшись магией`, `едва не прирезавшись`, `прободавшись взглядами`).
Kept: the modal frames of perfectives (`надо будет походатайствовать`, `легко будет исходатайствовать`, `обмишурить`),
the impersonal `будет несдобровать`, the imperfective gerund `задорясь`, the broken `счас-тлив` for ТЛИТЬ, and 270
verbs with no evidence. Equal verb pairs 26522 -> 26537.

## Aspect of verbs: the decisions without contexts, rechecked
```
python set_verb_aspects.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json \
    --decisions <the rechecked rows> --report result/verb_aspects_changed3.tsv
```
116 verbs of `verb_aspects.tsv` were kept as aot with the reason `flibusta agrees with aot` by the tests of the small
corpus alone, their contexts were not read, and their Wiktionary articles got a `wiki_error` fix (`ассоциироваться:
убрать |2в=1`). With the full corpus the gerunds (where Wiktionary gives the perfective and aot not) and the frames
(where Wiktionary gives the imperfective and aot not) were read. 31 verbs are biaspectual (`imperf,perf`), with at
least two contexts:
- the perfective of 21 (aot had imperf): `ассоциировавшись с ЕС`, `заранее акционировав`, `дважды ассистировав`,
  `окончательно дестабилизировавшись`, `предварительно информировав охранку`, `манкировав занятиями`,
  `рекомендовавшись анархистом`, `содействовав победе`, `саботировав подписание`, `использовавшись в Дарданелльской
  операции`; the gerunds of duration are imperfective and were not counted: `царствовав 80 лет`, `в течение века
  сопутствовав`, `долго скандировав`, `периодически провоцировав`;
- the imperfective of 10 (aot had perf): `стали легализоваться`, `продолжали дезинформировать`, `начали
  демобилизоваться`, `продолжали иммигрировать`, `стал инкрустировать`, `стал инспирировать слухи`, `продолжал
  молвить`, `стали организоваться коммуны`, `стал преобразовать Элладу`, `перестал усовершенствовать`; the modal frames
  are perfective and were not counted: `надо будет дочитать`, `во что бы то ни стало воссоединиться`, `для начала
  уделить`.
22 `wiki_error` fixes of `compare_decisions.json` were removed (none was sent: `дезинформировать: {{гл ru 2a}} →
{{гл ru 2aСВ}}, убрать |2в=1` would spoil a right article); `легализоваться` (imperf in Wiktionary) got the fix
`добавить |2в=1`. The others are kept: the perfective verbs whose frames are modal, the verbs without the gerund
(`стенографировать`, `патентовать`), one context (`координировав`). Equal verb pairs 26552 -> 26576.
The gerund test misses the perfective of the verbs in -ироваться/-ировать: the perfective shows in the past, which
does not show the aspect by its form (`фрагмент хромосомы дублировался, хромосома стала больше`), and the gerund in
-вшись is rare. So the past of the 16 verbs kept imperfective was read: `дублироваться` (the example above) and
`асфальтировать` (`ее вновь асфальтировали, были выровнены тротуары`, `к деревне подвели газ, асфальтировали улицы`)
are biaspectual, the `wiki_error` fix of `дублироваться` was removed; the others are imperfective in the past: a
process (`сосредоточенно стенографировал`, `калибровал снаряжение`), a state (`коррелировала с`), the general fact
(`портреты гравировал Эмиль Жиру`, `когда я патентовал изобретения`). `асфальтировав` of Wiktionary has no use in
the corpus and is not added.

## Animacy of nouns
```
python set_noun_animacy.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
```
The accusative plural of 356 common nouns differs in aot and Wiktionary, of 249 as the animacy (154 animate in
Wiktionary only, 95 in aot only), the others differ in the stem (`-ки / -ок`). The corpus test (`noun_animacy.tsv`,
295 nouns with one paradigm and different nominative and genitive plural): the accusative after `на / про / через /
за`, the nominative plural is inanimate (`на фотки`), the genitive plural is animate (`охота на буйволов`); the
contexts were read. Changed 34:
- anim (27): `охота на буйволов`, `на дзеренов`, `на глиптодонтов`, `работал на браминов`, `атаки на суфиев`, `через
  туроператоров`, `за социал-демократов`, `делились на эвпатридов`, `на барристеров`, `на гаулейтеров`;
- inanim (7): `на фотки`, `на кабинки`, `на фотороботы`, `на теги`, `на риффы`, `на чокеры`, `влиять на базофилы`;
  aot had `фотка` with `inanim` and the accusative `фоток`.
The accusative plural and the accusative singular of the masculine nouns take the form of the genitive (anim) or the
nominative (inanim), the type grammems get the animacy. Not changed: `риелтор` (the count of `на риелтора` is the
singular), `пупочка` (`на пупочек` is of `пупочек`), the nouns with fewer than 3 uses (157) or a corpus that agrees with
aot (`двойка`, `гулянка`, `коммуникатор` animate in Wiktionary) or shows both (`лобстер`, `полтергейст`). Equal noun pairs
69842 -> 69876.

## Plural of nouns of aot only
```
python prune_aot_plurals.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
```
419 common nouns have no plural in Wiktionary and the full plural in aot (`актинизм`, `гафний`, `Каунас`, `бремя`).
`plurals_only_aot.tsv`: 372 with one aot paradigm, the lowercase corpus frequency of the plural forms that are not forms
of other words (`аджики` is also the genitive singular). Removed the plural of 108 nouns (660 forms): corpus 0 (71:
chemical elements, cities, `антимилитаризм`, `бесснежье`, `вегетарианство`, `бремя`) and 37 of 59 with 1-4 uses whose
contexts show other words or one use (`последний из рода ртутей`, `германиев` the people, `Тереки` the name, `отделов
с кожгалантерей`, `глутаматных натриев`). Kept: 22 with plurals in the contexts (`агробизнесы могут запатентовывать`,
`Версали и Петергофы`, `без смотрин, без пропоев`, `одну из десяти тысяч полусмертей`, `свои Ждановы, Мурмански`), the
212 with >= 5 uses (many of them are homonyms in Wiktionary: `зуб`, `колено`, `лист` have another article with the
plural), 29 with homographs only (`будущее`, `сахар`). The type grammem `sing_tant` is not changed (aot has it for 25144
nouns with the plural). Equal noun pairs 69876 -> 69970.

## Variant plural forms of aot only
```
python remove_aot_plural_variants.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
```
302 common nouns have plural forms in aot that Wiktionary does not give; for 120 with one aot paradigm the forms are
new words (`адресы`, `свеч`, `костьми`; for 113 only the gramcodes differ, 69 have several paradigms). The decisions
are in `plural_variants_only_aot.tsv`: the lowercase corpus frequency of the forms that are not forms of other words,
the contexts of 1-10 uses were read. Removed the forms of 23 nouns: corpus 0 (14: `велокресл`, `видеомонтажов`,
`бугульм`, `радиоэх`) and contexts of other words (`Москв.` and `Лапт.` are abbreviations, `Сердцев` a surname, `Дубен`
another town, `оттопок` another word). `видеомонтажов`, `строймонтажов`, `шефмонтажов` are replaced by the forms of
Wiktionary (`видеомонтажей`); the genitive plural of 13 towns and of `лапта`, `радиоэхо` is left without a form, as in
Wiktionary, whose index marks it as difficult (`ж 1a÷` of `Вязьма`, Zaliznyak's `затрудн.`). Kept 97: the forms of the
contexts (`военных спецев`, `все поедут в пионерлагери`, `из Коломн и Калуг`), the frequent ones that Wiktionary lacks
(`иг` 17881, `свеч` 17010, `прожекторы`, `князи`, `костьми`, `гроздей`, `адресы`), homographs only (`сот`, `чек`).
Equal noun pairs 69970 -> 69989.

## Instrumental singular in -ою/-ею
```
python add_instrumental_variants.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
```
Wiktionary gives the instrumental singular in -ою/-ею of the feminine nouns, aot lacks it for 148 toponyms
(`Абхазиею`, `Австриею`, `Россиею`) and 9 common nouns (`сковородою`, `геоэкологиею`). The forms are added (they do not
make homonyms) with the stress on the vowel of the form in -ой/-ей; the toponyms with the gramcode `Bb` (N
fem,sg,ins,arch), the common nouns with the gramcode of the form in -ой/-ей, as the other common nouns of aot (`армиею`,
`кошкою`). Not changed: the surnames of both genders (`Бульба`, `Вайда`, 55). Equal noun pairs 69989 -> 70129.

## Past gerunds and active participles of the verbs in -нуть and -зти/-сти
```
python add_wiki_verb_forms.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
```
249 verbs with the past in -к/-п/-х/-з (`взмок`, `привёз`, `затрясся`) have different past gerunds or active participles
in aot and Wiktionary: Wiktionary gives `взмокнувший` and `утопший` that aot lacks, aot gives `взмокнув`, `повиснув`
that Wiktionary lacks, Wiktionary gives `привёзши`, `затрясшись` next to `привезя`. The decisions are in
`nut_verbs.tsv` (the lowercase corpus frequency of the forms that are not forms of other words; the contexts of the
gerunds of Wiktionary and of 1-4 participles were read). Added to 115 verbs (2560 forms):
- 22 gerunds: `не довёзши до границы`, `привёзши икону`, `затрясшись от возмущения`, `потрясши свет`, `отрясши прах
  от ног`, `утрясши все вопросы`, `погрязнувши в ереси`; not `мокши` (the Moksha), `Липши`, `пахши`, `сохши` (names);
- 96 participles with >= 5 uses or two contexts: `утопший`, `привядший`, `разверзнувшийся`, `повиснувший`,
  `выдохнувшийся`, `навязнувшие в зубах`, `с отерпнувшими ногами`.
The stress is that of `result/verbs.jsonl`; it lists only the nominative of a participle, the other forms take the same
vowel, and the forms in -нувш- without stress in Wiktionary take the stressed vowel of the infinitive of aot. The
gerunds of aot that Wiktionary lacks are kept (188: `повиснув` 19196, `привыкнув` 14835; 7 with corpus 0 have too few
uses of the other gerund to remove them). Equal verb pairs 26537 -> 26552.

## Rare homonyms of frequent words
```
python add_rare_homonyms.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The words of Wiktionary that are homonyms of very frequent words and are found in the corpus (`Эдгар По`, `река По`
and the preposition `по`) are added to the dictionary, but they should not reach the syntax: the frequent homonym gets
the weight 100000 in `Dicts/Morph/Russian/HomonymFixList.txt` of RML (the homonyms not listed there have the weight 1), and the Mapost
rule `Rule_DeleteRareHomonyms` (`Source/synan/MAPostLib`, the test `TestMapost/test/Russian/rare_homonyms.txt`)
removes a homonym whose weight is 100000 times less than the weight of another homonym of the word, before all other
rules. The weights up to 10000 keep their old meaning (synan removes 1:1000 in `DeleteHomOneToThousand` and prefers
the 1:50 variants). This is a crutch until a contextual disambiguation. The decisions are in `rare_homonyms.tsv`: the
new lemma takes the flexia and type models of a model lemma, the stress of all forms, the HomonymFixList line (the script
checks it is there) and the corpus evidence:
- По: the surname (as ДЮМА, `Эдгар По`, `Эдгара По` 13142) and the river (as МИССИСИПИ, `реки По` 2172).
- Но: the Japanese theatre (as КАБУКИ, `театр Но`, `маски театра но` 1067) and the Korean surname (as ДЮМА,
  `президент Но Му Хён`, `Но Му` 307); HomonymFixList gives 100000 to both the conjunction and the interjection НО.
- Или: the river (as МИССИСИПИ, `в долине реки Или` 1406; also the town Ely, `собор в Или`); HomonymFixList gives 100000 to
  both the conjunction and the particle ИЛИ.
  Then the surname Или (as ДЮМА) and the settlement Или (as АБА) of Wiktionary, by the rule for indeclinable homonyms
  (`или`, 419 tokens of Chekhov).
- Ли: the surname (as ДЮМА, `Брюс Ли` 2010, `генерал Ли` 3180, `Ли Куан Ю` 1154); HomonymFixList gives 100000 to the
  particle and the conjunction ЛИ, so the first name ЛИ of aot is removed by Mapost too.
- Не: the Chinese and Burmese surname (as ДЮМА, `маршал Не Жунчжэнь` 116, `генерал Не Вин`, `генерала Не` 257);
  and the communes Не of Italy and France (as АБА, the model of aot for indeclinable toponyms: `N mas,sg,0`,
  Wiktionary has no number, `compare_decisions.json`, convention). The first difference of the agreement on Chekhov
  (`не`, 2950 tokens): 31.11% -> 29.20%.
The indeclinable homonyms of frequent words are added without a corpus check (the user decided 2026-12-02), the
corpus counts are only a comment; the letter names are not added (2026-12-01).
- The indeclinable nouns of Wiktionary in the differing forms of Chekhov (2026-12-03): `они` (the Japanese demons, as
  АГУТИ and АГЛИ), `ли` (the Chinese measure, the Confucian ritual, as АВИЗО), the names `Руки` (as АЙРИС), `Буду`,
  `Боли` (as ВИЗАВИ), `Купи` (as МОНСЕРРАТ, the only indeclinable masculine name of aot without patronymics), `дама`
  (the silk fabric, the people дамара, as АВЕНЮ; the HomonymFixList line `ДАМА ДАМА С од,` gives 100000 to the animate
  `дама` only, both have the lemma ДАМА), `изо` (`кружок изо`), `обо` (a heap of stones, as АВИЗО), the river `Зале`
  (as ААРЕ). Chekhov: 28.93% -> 28.52%.
- The abbreviations of Wiktionary that are homonyms of frequent words (the user decided 2026-12-03): НА, ПО, ТО, СО, ДО,
  ВО, БОГ, ПРИ, ПРО, ОБ, НАД, АХ, КО, СТО, ТА, СПИ, ЗИМ (as КБ: `N mas,abbr,0`, inanim), КТО (feminine, as БД), with
  the surnames На, Во (as ДЮМА) and the noun ко (as АВИЗО). `export_slf.py` gives the abbreviation nouns of Wiktionary
  `inanim`, as aot does. Where `HomonymFixList.txt` already had a group of weights (`до`, `то`, `при`), all its weights were
  multiplied by 100000, so the old ratios hold (synan removes 1:1000, the note ДО stays 1:10000) and the new
  abbreviation is 1:100000; a homonym with the same lemma and part of speech is told by its grammems (`БОГ БОГ С ед,`).
  `add_rare_homonyms.py` accepts the weights >= 100000. Chekhov: 28.52% -> 27.87%.
- The obsolete short forms `о́на`, `о́но`, `о́ны` of ОНЫЙ (Wiktionary `srt`), added by `add_manual_words.py`; ОНА, ОНО МС
  get the weight 100000. All rare words and forms of Wiktionary that are homonyms of frequent ones are added this way
  (the user decided 2026-12-03), until a contextual disambiguation replaces the crutch.

## Wiktionary templates of flexia models
```
python fill_flexia_wiki.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The field `wiki` of a flexia model (`CFlexiaModel::m_WiktionaryMorphTemplate`, the templates separated by `;`) lists
the Wiktionary inflection templates of the lemmas of the model; the template contains the index of Zaliznyak, a model
has no stress, so the templates that differ by the stress letter are all listed: the model of `взгляд` has
`сущ ru m ina 1a;сущ ru m ina 1b;сущ ru m ina 1c;...`. `MorphoWizard::pack` keeps a model with `wiki` even if no
lemma uses it and joins the templates of equal models. The templates are canonical (`{{сущ-ru|..|м 1a}}` is written
`сущ ru m ina 1a`), in cp1251 (`①` is `(1)`), with at least 3 lemmas (half of the lemmas of a model of less than 6);
`{{прил-ru|украи́нский|3aX~}}` is written `прил ru 3aX~`; `{{Фам ru}}` without parameters (1146 surnames) has no index,
the template chooses the declension by the ending and the page shows no table, it is not written. A template that contradicts the model (the
animacy of a noun, the gender, an indeclinable template of a declined model, the aspect of a verb against the present
or the future of the model) is taken for a homonym if another template of the lemma fits (`метр` the unit and `метр`
the master, `заходить` imperfective and perfective). The unchangeable words get the template of their part of speech, without an index (`conj ru`, `adv ru`, `prep ru`,
`part ru`, `interj ru`, `predic ru`, `intro ru`), the pronouns and numerals their templates (`мест ru п1a`,
`мест ru кто`, `числ ru п 1a`, `числ ru дцать`, `падежи ru 1`). Result: 2705 of 3433 used models got `wiki`, they
have 98% of the nouns, 97% of the adjectives and 98% of the verbs, all models of conjunctions, prepositions,
particles and interjections.
The dictionary was then packed (`slf_convert --pack --mwz ../data/Russian/project.mwz`): the flexia models 4519 -> 3439
(the unused ones left by the previous steps, the models with `wiki` are kept), the accent models 2539 -> 2137, the
paradigms are the same; the numbers of the models changed, `flexia_wiki_contradictions.tsv` was written again.
The 1491 lemmas with no fitting template are kept in `flexia_wiki_contradictions.tsv` (lemma, pos, model, reason,
template): animacy 670 (`шпингалет`, `манекен`, `двояшка`), gender 404 (`кабуки`: `n` in Wiktionary, `mas` in aot),
aspect 288 (`дезинформировать`, `позеленить`), indeclinable 129; they are the candidates for the next decisions.
`result/flexia_wiki.tsv` gives for each model the written templates and the others with the number of lemmas.

## Prefixed lemmas
```
python set_prefixed_models.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
A lemma of aot may have a prefix set (`АДАПТАЦИЯ` with `РЕ` is `реадаптация`, 60 lemmas). `реадаптация` and
`дезактивизация` were singularia tantum (`sing_tant`, the model of `агропромхимия`), Wiktionary gives them the plural
(`сущ ru f ina 7a`), the corpus has `реадаптаций`, `реадаптациям`, `реадаптациями`; they take the flexia model, the
accent model and the type grammems of `адаптация`, `активизация`. Other prefixed lemmas lack forms of the lemma
without prefixes too: the adjectives (`псевдоабдоминальный`, `безаварийный`) lack the short forms and the comparatives,
which is right for relative adjectives; the nouns `ультраакустика` and `вневедомственность` are to be checked.

## Agreement on a text
```
python measure_agreement.py
```
How fast the differences go down: the dictionary of aot (`Dicts/Morph/Russian`, rebuild `BinDicts` first) and a
dictionary built from Wiktionary only (`result/mrd` of `export_slf.py`: the participles are in the paradigms of verbs,
the personal names have `name`) analyze the word forms of a fixed text with the same lemmatizer (TestLem, without
Mapost). The text is `agreement/chekhov_forms.tsv`: 21 stories of Chekhov from az.lib.ru, 154519 tokens, 27099 word
forms (`agreement/make_chekhov_forms.py` makes it from the pages; the notes of the edition are cut). A word form is
`equal`, `explained` (the differing lemmas have decisions in `compare_decisions.json`), `aot_more`, `wiki_more`,
`mixed`, `only_aot`, `only_wiki` (the other dictionary predicts it) or `unknown`; the grammems that Wiktionary never
has (`арх`, `вопр`, `указат`, `безл`, the type grammems but the animacy, the aspect, the transitivity and `фам`) are
dropped. Each run appends a line to `chekhov_metrics.tsv`: the share of the differing tokens and word forms; the
differing forms are in `result/agreement_chekhov_forms.tsv`. The baseline (2026-12-02): 31.11% of the tokens and
18.99% of the forms differ; `equal` 56.95% of the tokens, `explained` 10.85% (и, он, а, я: letters, conventions),
`wiki_more` 17.75% (не, на, она: the proper names and abbreviations of Wiktionary), `mixed` 7.35% (что, как, все),
`aot_more` 4.96% (это, из, нее), `only_aot` 0.79%, `only_wiki` 0.26%, `unknown` 1.09%.
The second number is the difference after the choice of one reading (`differ_tokens_after_choice`): an ideal
disambiguation chooses the right reading, the dictionaries agree on it if they have a common reading, so a form
differs only if it is in one dictionary or has no common reading (the rare homonyms, `По` the surname, do not count);
the forms are in `result/agreement_chekhov_forms_after_choice.tsv`. On 2026-12-03 it was 3.43% against 27.07% of all
readings: the real differences of a text are a few frequent words and conventions.

The pronoun-adjectives of Wiktionary: `такой`, `какой`, `каждый`, `другой`, `всякий`, `любой`, `иной`, `некоторый`,
`самый`, `данный` and 13 others have the declension template of an adjective (`{{прил ru 3b}}`), but the article says
the part of speech in its text: `Местоименное прилагательное`, `Местоимение, определительное`. `extract_from_dump.py`
marks them (`morpho.pronoun_adjective`, 23 articles), `export_slf.py` writes them as `PA`, as aot does. Chekhov:
27.07% -> 26.40%, after the choice 3.43% -> 2.64%.

`человек` has no inflection template (they are in comments), its declension is a wiki table written by hand, with
three plural columns: `обычное` (`люди`), `причисл.` (`пять челове́к`, `челове́кам`), `устар./шутл.` (`челове́ки`).
`extract_from_dump.py` keeps such a table (`template: сущ-таблица`, `morpho.table`; it is the only article),
`noun_table` reads the case of a `td` cell, the columns but the obsolete ones and drops the marks `{{^|△}}`. The
paradigm is that of aot; aot got the vocative `челове́че` of the table (`add_manual_words.py`). `люди` of Wiktionary is
also a separate lemma, aot has it in ЧЕЛОВЕК (`compare_decisions.json`, convention). Chekhov: 26.40% -> 26.03%, after
the choice 2.64% -> 2.26%.

Since 2026-12-03 a word that one dictionary predicts is compared by its readings too (the user's proposal): the
surname `Лаевский` of aot is among the predicted readings of Wiktionary, so it does not differ after the choice; it is
`only_aot` only if the readings differ. After the choice: 2.26% -> 1.92% (the earlier lines of `chekhov_metrics.tsv`
used the older definition).

Names and patronymics: a patronymic of aot is a form of the name (`Ивановны`: ИВАН, `отч,жр,рд,ед`; `Иваныч`:
`разг,отч`), Wiktionary has it as a lemma (ИВАНОВНА, ИВАНЫЧ); `measure_agreement.py` gives the patronymic of aot the
lemma of the nominative patronymic of the paradigm with the longest common prefix (`Ё` is `Е`: ФЁДОР, `Фёдоровна`).
The first definition of a personal name is found in more forms (`extract_from_dump.py`): `# [[женское имя]]`
(`Ольга`), `# Распространённое мужское имя` (`Анисим`), `# мужское и женское имя`, `# {{гипокор.|ru|Василий}}`
(`Вася`): 21797 names instead of 20370. Chekhov: 25.97% -> 25.53%, after the choice 1.92% -> 1.44%. Left: `Андреич`,
`Мойсеич` (no article in Wiktionary), `Вася` (Wiktionary: also Василиса, of both genders).

## Transitivity of verbs
```
python set_verb_transitivity.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The transitivity of a verb (the type grammems `trans`, `intrans`) differs in aot and Wiktionary in 138 word forms of
Chekhov (501 tokens), in both directions. The decisions are in `verb_transitivity.tsv`, by two corpus tests read in
contexts: the passive participles (`крикнутое слово`) and the direct object in the accusative without a preposition
(`отвечать урок`); the quoted speech (`крикнуть ура`), the accusative of time or distance (`бежать марафон`) are not
objects. The first six verbs:
- `крикнуть`, `отвечать` are transitive as in Wiktionary (`лозунги, крикнутые на митингах`, `грязное слово, крикнутое
  соседкой`; `отвечать урок` 889, `отвечаемые уроки`), aot is changed;
- `пахнуть`, `здравствовать` are intransitive (no object in 18 contexts, no passive participle): `wiki_error`
  `добавить |НП=1` in `compare_decisions.json`;
- `бежать` (`бежать марафон` 1004: the accusative of distance) and `служить` (`служить литургию, молебен` 9833: a
  direct object, Wiktionary lacks the meaning) are `wiki_doubtful`, not sent.
The decisions on the type grammems have the differences `type: <aot> / <wiki>`: they match no pair of
`pairs.tsv` (the type grammems are compared in `type_grammems.tsv`) and do not accept other differences of the pair.
Chekhov: 25.53% -> 25.37%, after the choice 1.44% -> 1.28%.

The impersonal verbs: the article says `безличный` (`хотеться`: «Глагол, несовершенный вид, непереходный,
безличный»), `generate_wordforms.py` marks it (`impersonal`), and `export_slf.py` writes such a verb (147) as aot
does: `INFINITIVE impers`, `V impers,pres` / `V impers,fut` (`хочется`), `V impers,past` (`хотелось`), the other
personal forms are dropped. aot gives the transitivity of impersonal verbs inconsistently (ХОТЕТЬСЯ none,
ЗАХОТЕТЬСЯ `нп`), `measure_agreement.py` does not compare it for them. Now visible: the verbs impersonal in one
dictionary only, in both directions: in aot only `вечереть`, `мечтаться`, `поламывать`; in Wiktionary only
`стемнеть`, `недоставать`, `приспичить`. `вот`: aot has a predicative and a particle, Wiktionary
an adverb and a parenthetical word, a convention in `compare_decisions.json` for the four parts of speech. Chekhov:
25.37% -> 25.11%, after the choice 1.28% -> 1.03%; equal verb pairs 26577 -> 26610.

## Impersonal verbs
```
python set_impersonal_verbs.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
Wiktionary calls 147 verbs impersonal (`|безличный=1`), 34 of them are personal in aot. The decisions are in
`impersonal_verbs.tsv` (the user decided 2026-12-04 to follow Wiktionary): the impersonal lemma of aot has the
infinitive `INFINITIVE impers`, the 3rd person singular `V impers,pres` / `V impers,fut`, the neuter of the past
`V impers,past`, the forms and the stress of the impersonal article, the aspect as the type grammems.
- converted (11): the personal lemma becomes impersonal, the corpus has almost no personal forms (the plural, the
  feminine of the past, the 3rd person plural): `пуржить`, `снежить`, `тошниться`, `заблагорассудиться`;
- personal (19): a personal verb with an impersonal meaning (`дует из окна`, `его рвало`, `сдаётся мне`) keeps the
  personal lemma only: its impersonal uses are forms of the personal paradigm (`рвало` is the neuter of the past), an
  impersonal homonym would repeat them with another gramcode (added and taken back 2026-12-04, the user decided);
  the evidence: Wiktionary has a personal article too (`рвать` 1 and 2, `сдаваться` I and II, `спешиться`), or the
  corpus has personal forms (`в его словах сквозила ирония` 29883, `рана засаднила`, `борода стемнела`);
- `везти`, `повезти`, `хватать`, `хватить` have both lemmas in aot already.
`сквозить` is a `wiki_error`: the article is impersonal (`|безличный=1`), the verb is personal; the fix removes the
parameter and adds the alternated stem of `сквожу́` (`{{гл ru 4b-т|основа1=сквож}}`), the impersonal meaning is
marked `{{безл.|ru}}` in the definition, as in `дуть`.
The other way, 43 verbs are impersonal in aot only; the personal forms were counted in the corpus: up to 10 uses
(19 verbs: `свечереть`, `недомогаться`, `сидеться`, `познабливать`, `дрематься`) are `wiki_error`
`добавить |безличный=1`, written as whole templates by `check_wiktionary_fixes.py --write`; 11-49 uses are
`wiki_doubtful` (`холоднеть`: `руки холоднели` is personal); 50 and more (`мниться` 1475: `мнились призраки`,
`надлежать`, `мечтаться`, `вечереть`) are personal too, aot lacks the personal lemma (not decided yet).

## New lemmas of Wiktionary
```
python export_slf.py --stress --output result/wiktionary_stress.slf
cp ../data/Russian/morphs.json tmp/morphs_before_new_lemmas.json
python add_wiki_lemmas.py --aot tmp/morphs_before_new_lemmas.json
slf_convert --to-mrd --slf result/new_lemmas.slf --mwz ../data/Russian/project.mwz --user guest
slf_convert --pack --mwz ../data/Russian/project.mwz
python rare_flexia_lemmas.py --before tmp/morphs_before_new_lemmas.json
cp tmp/morphs_before_new_lemmas.json ../data/Russian/morphs.json
python add_wiki_lemmas.py --aot tmp/morphs_before_new_lemmas.json --exclude result/rare_flexia_lemmas.tsv
slf_convert --to-mrd --slf result/new_lemmas.slf ...; slf_convert --pack ...
python fill_flexia_wiki.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --to-mrd --slf empty.slf --mwz ../data/Russian/project.mwz --user guest
```
The lemmas of Wiktionary that aot lacks (the spelling and the group of the part of speech), with the stress of
Wiktionary (`export_slf.py --stress`). Not added (`result/new_lemmas.tsv`): a form among the 10000 most frequent word
forms of Flibusta (770), a form of a lemma of aot (12107: `пятью` and `горой` the adverbs, `потерпевший` the noun,
`расположенный` the adjective changed the analysis of the tests), a one-letter lemma (27), a lemma of a new flexia
model of fewer than 10 lemmas (1584 lemmas of 1250 models, the user decided 2026-12-04). The paradigms follow the
conventions of aot, otherwise they made new models differing by one ending: the full adjectives get the form of the
first part of a compound (`абгазно-`, `A compos`), the inclusive imperative (`-мте`, `-мтесь`) is `arch`. Added
98960 lemmas, 26 new flexia models (each of at least 10 lemmas).

## The order of the endings of a flexia model
A model is equal to another only with the same endings in the same order. The order is that of `parse_slf` since 2004
(`CFlexiaModel::SortByGramtab`): the lemma first, then by the line of the gramcode in `gramtab.json`, the ending, the
prefix, the accent. The scripts of this folder that edit `morphs.json` directly appended the endings at the end (since
2026-11-12: the obsolete gerunds, `-мте`, `ракетно-`, the short forms), so 919 Russian models were unsorted and 380 of
them repeated another model. Now `slf_convert --pack` sorts all models (and permutes their accent models), the equal
ones are merged: Russian 3791 -> 3411 flexia models, 2548 -> 2508 accent models; German 1319 -> 1239; the forms of
every lemma are the same. **After a script that edits `morphs.json`, run `slf_convert --pack`**: the test
`dictionaries_are_sorted` of `MorpWizardTest` fails if a model of a dictionary is not sorted.

The new lemma `го` (the interjection) broke `Павла I-го`: Mapost `ILeDefLe` (`iPhone-а`) lemmatized `го` and replaced
the numeral of `Cifrdef`; now it skips numerals. `Cifrdef` worked by chance before: in `rus_numerals.cpp` the Roman
number of 400 was `I` (`CD` in the wrong field) and that of 18 `XIII`; now a Roman number with an ending is ordinal,
`ОДИН` gets all genders only without an ending (`1`, not `1-го`).

## Double animacy
```
python merge_double_animacy.py --input ../data/Russian/morphs.json --output ../data/Russian/morphs.json
slf_convert --pack --mwz ../data/Russian/project.mwz
```
The index of Zaliznyak gives both animacies in 64 Wiktionary nouns (`микроб`: `мо//м, 1a`, `бацилла`: `ж//жо 1a`,
`спойлер`: `м 1a//мо 1a`, `лицо`: `с 5d//со 5d`): both accusatives are right (`выделили микробов` and `микробы`).
aot had two ways: 735 pairs of lemmas `anim` + `inanim` with the same forms apart from the accusative, and one lemma
with the type `anim,inanim` and both accusatives (БАКТЕРИЯ, about 16 lemmas). Of the 735 pairs Wiktionary confirms
27 by one article of double animacy; 322 are homonyms with two articles (БОЕВИК the film and the fighter), 323 have
one animacy in Wiktionary. The user decided (2026-12-04) to follow Wiktionary: the 27 pairs became one lemma
`anim,inanim` (МИКРОБ, БАЦИЛЛА, АНАЭРОБ, ЛИЦО, ТУЗ, ЧЛЕН), 13 lemmas of `add_wiki_lemmas.py` with both accusatives
(МАЙНЕР, ФРЕНД, НОУНЕЙМ) got the type `anim,inanim`; `export_slf.py` gives such a noun `$type_grm = anim,inanim`
(`src.slf.double_animacy`). Not changed: ОРЁЛ (aot has ОРЁЛ `anim` and ОРЕЛ `inanim`), the lemmas of one animacy in
aot (СПИКЕР, СПОЙЛЕР, РИККЕТСИЯ: candidates). СОБАКА (`жо//ж`: the sign `@`, `замените в адресах все собаки на точки`) got the inanimate accusative `собаки` and the type `anim,inanim` (`ADD_INANIMATE`, the user decided 2026-12-04): it was the rest of the growth of the metric after the choice (0.87% -> 0.90%). No new gramcodes: the accusative of a noun has no animacy.
The agreement of an adjective with such a noun (`RusGramTab::GleicheGenderNumberCase`) ignores the animacy, it took
`inanim` before (`вижу этих бактерий` failed).

## Flexia models without a Wiktionary template
711 models (4703 lemmas) had no `wiki`, mostly proper names and abbreviations that Wiktionary lacks.
- `{{нет}}` in `wiki` (by hand, `fill_flexia_wiki.py` keeps it) with `comments`: Wiktionary has no template of the
  model. Model of АГРОХИМСТАНЦИЯ, АБЕССОМАЛИЯ (468 lemmas, `inanim,sing_tant,org`): `сущ ru f ina 7a` with `st=1`
  without the obsolete instrumental in -ею; the template has `ins-sg2={{{основа}}}ею` hard-coded, none of 7637
  articles of 7a lacks -ею: the template is worth adding to Wiktionary.
- The indeclinable names with patronymics (АБАСАЛИ, `Абасалиевич`, 456 lemmas; ААВО, 275): `сущ ru m a 0`; the
  patronymics are not counted in the declension and the gender of an indeclinable template (the letter of a declined
  template is the declension: `сущ ru f a 1a |род=муж` of Абдулла, Иона). A template written before is kept if
  nothing is found now (pack merges the templates of equal models).
- The organizations in -монтаж (АГРОМОНТАЖ, 163 lemmas) had the colloquial forms `-монтажем` and `-монтажов`:
  removed, `монтажем` 52 against `монтажом` 3684 in the corpus («нам не приходит в голову сказать „монтажем“»),
  `монтажов` once against `монтажей` 132, Wiktionary `монтажо́м` (4b); the analogy is ДЕМОНТАЖ (4a, `демонта́жем` 871,
  right in aot). The lemmas joined the model of МОНТАЖ (4b). Now 706 models (3500 lemmas) have no `wiki`.

## The frequent words of Wiktionary, the prediction
- `add_wiki_lemmas.py` has no filter of the 10000 most frequent forms of Flibusta any more (2026-12-05): it left out
  the frequent words that aot lacks; the filter of aot homonyms keeps out the homonyms of frequent words. Added 18
  lemmas (`орк`, `эльфийка`, `хрень`, `дроу`, `наконец-то`, `нет-нет`, the abbreviations ЛА, СС) and the
  interjections `а-а-а`, `да-да`, `м-да`, `э-э`, `э-э-э` (`result/frequent_interjections.slf`), no new flexia model.
- `measure_prediction.py`: the prediction on a random sample of the forms of Wiktionary that aot lacks (exact 48%, the
  lemma and the part of speech 80%), with `--gold agreement/prediction_gold.tsv` on the 50 most frequent forms of
  Flibusta that aot lacks, annotated by hand (`skip`: the fragments of words broken by a soft hyphen, `нибудь`).
- `measure_prediction_context.py`: these 50 forms in a context of the corpus (two words to the left and to the
  right, `agreement/prediction_contexts.tsv`), without Mapost (TestLem) and with Mapost (TestMapost): precision of
  the pairs (lemma, part of speech), recall, F1. Before the rule of proper names: 0.29/0.40/0.34 and 0.36/0.40/0.38;
  with it 0.31/0.42/0.36 and 0.38/0.42/0.40.
- The rule of proper names: an unknown word with a capital letter gets the most frequent prediction of the same
  suffix that is a personal name or a surname (`Дамблдор`, `Дюваль`: ФИО «Арлен Дюваль»). It was first in the
  lemmatizer (PredictTestRussian 0.664 -> 0.653, the threshold is 0.65), now the lemmatizer only finds the name
  (`CLemmatizer::PredictProperName`) and Mapost decides in the context (`Rule_PredictProperNames`, before
  Rule_Fio): not the first word of a sentence, not a word written in lowercase elsewhere in the text, not a word in
  capitals. PredictTestRussian is 0.664 again, the prediction in context with Mapost is the same (0.39/0.44/0.42).
  A shorter suffix gave wrong lemmas (`Лешка`: ЛЕШК) and surnames of organizations.
- The filter of aot homonyms lets a personal name pass if its forms are only forms of names, surnames and patronymics
  of aot (2026-12-05, `added, name homonym`): `Лёшка` was left out by `Лёшек` and the Polish name ЛЕШЕК. Added 350
  names (Хамида, Ивонн, Мстислава, Антипа); 13 more would give new flexia models (ЖЕНЁК, САШОК, СТАСЯ) and are
  excluded (`result/excluded_lemmas.tsv` = `rare_flexia_lemmas.tsv` + these). Prediction in context: 0.32/0.44/0.37
  without Mapost, 0.39/0.44/0.42 with it.

## чё, нафиг, КПП
`чё` (`че`) is a colloquial form of ЧТО (Wiktionary: `{{мест ru|основа=чё|тип=вопр}}`, «чего, что»): the pronoun
ЧТО has the forms `чё` of the nominative, genitive and accusative (`для чё`, `чё ты боишься`) and the interrogative
adverb ЧТО has `чё` (`чё молчишь`), with the grammem `разг` (the new gramcodes NG, NH, NI, NJ of gramtab.json): the
lemma stays ЧТО for the syntax and the dictionaries, and the generation of a form (seman, GenerateNewForm) takes `что`
(the variants of a gramcode are sorted alphabetically, `Ё` before `Т`, the `разг` codes are the last lines of
gramtab). The adverb ЧТО has a model of its own (`-то/-ё`), the model of ГДЕ, КУДА is not changed. The lemma ЧЁ of
Wiktionary (a pronoun-adjective) is removed. НАФИГ (an adverb, no Wiktionary article) and КПП (an indeclinable
masculine abbreviation) are added (`result/manual_frequent_words.slf`).

## Two conjugation templates of different aspects
`родить`, `родиться`: the article gives the perfective template (`{{гл ru 4b/c-тСВ}}`) and, after «Второй вариант
спряжения по схеме 4b (несов. в.)», the imperfective one (`{{гл ru 4b-т}}`); the line under the first table says only
`совершенный вид`, so the export read them as perfective and the decisions called it a `wiki_error`. Now a verb with
conjugation templates of both aspects in its section is biaspectual (`src.slf.two_aspect_templates`, used by
`export_slf.py` and `generate_wordforms.py`); the two decisions are `convention`. Only these two articles of the dump
have such templates (140 more have two templates of one aspect).

## The imperative of the verbs 3a (`-нуть`)
`check_3a_imperatives.py`: Wiktionary has `гл ru 3a...` (imperative `-и`: `крикни`) and `гл ru 3a-г...` (`-ь`: `сунь`);
the letter `г` is not explained by Wiktionary, by the data it marks a vowel before `-нуть` (117 of 121 `3a-г`
articles, 620 of 686 `3a` have a consonant). The suffix `-ян-` of a single action keeps `-и` (`кашляни` 166 :
`кашлянь` 2, `вытяни`, `выгляни`). Of the 87 exceptions (with the marks `(2)`, `((3))` that give `-ь` too) 28 are
`wiki_error` with the whole template (`сплюнуть` 655 : 0, `всунуть`, `стронуть`, `поглянуть`; `пшикнуть` the other
way: `пшикни` 24 : 0), voices: the corpus, aot, Claude. `fix_3a_imperatives.py` fixes the imperative of 14 verbs of aot
(`поглянь`, `засунься`, `отсунь`, `пшикни`, `выкашляни`).

## The aspect rechecked by the present forms
`recheck_verb_aspects.py`: the 131 decisions of `verb_aspects.tsv` that left a verb perfective only against
Wiktionary are rechecked with the present active participles (a perfective verb has none) and the present gerunds
(weaker: the old perfective gerunds `заслонясь`, the homographs `знахаря`), and with Claude's voice
(`result/aspect_recheck.tsv`). 27 verbs of aot are changed (`set_verb_aspects.py --only ... --build-present`):
biaspectual 20 (`самоорганизоваться` 2235 participles, `дезорганизовать` 866, `индивидуализировать` 684,
`разблокировать`, `стробировать`, `дематериализовать`, and 6 pairs of homonyms: the perfective `довозиться до вечера`
and the passive `грузы довозятся`), imperfective 7 (`корригировать`, `парсить`, `знахарить`, `гопать`, `залазать`,
`пролазать`, `острекать`); 7 new `wiki_error` add `|2в=1`. The sent fixes of the aspect (59) are confirmed.
`check_wiktionary_fixes.py` takes `убрать |x` as `снять |x`. The decisions of `compare_decisions.json` agree with
Claude's own answer unless the corpus has hard, surprising data (the user decided 2026-12-08).

## The particle ЧТО
Added 2026-12-08 (`result/particle_chto.slf`): Wiktionary has `что` as a particle (`{{part ru}}`: `Что?`, `Вы что,
не поняли?`, `что ли`), the hand-disambiguated Russian National Corpus marks it ЧАСТ 1764 times; aot had МС, Н `вопр`,
СОЮЗ only. The Russian tests do not change.

## The particles ДАВАЙ, ДАВАЙТЕ, СПАСИБО, РАЗУМЕЕТСЯ (2026-12-08)
The first version of the Russian National Corpus marks them as particles (`давай` 208, `давайте` 153, `спасибо` 154,
`разумеется` 54), Wiktionary has `{{part ru}}` for them; aot had only the verbs and the noun / predicative СПАСИБО.
`result/particles_rnc.slf` was loaded by `slf_convert --to-mrd`. The canon of `10.clauses.txt` (synan) changed: `Давайте
будем дружить` takes ДАВАЙТЕ ЧАСТ, the groups and clauses are the same. Seman finds the node ДАВАЙ by its word form,
its translations (`Давай пойдем в лес` -> `Let's go to the wood`) are the same. `Он, разумеется, пришел` was `He is
razumet', arrived`, now the particle has no article in ROSS and is printed untranslated in a broken encoding, as
`ведь`, `ишь`, `вишь` were before (`He РІРµРґСЊ arrived`).

## The adverbs that are homonyms of aot forms, ВИДНЫЙ, the second genitive (2026-12-08)
The first version of the Russian National Corpus marks `деловито`, `машинально`, `брезгливо` as adverbs (2011 words);
aot had only the short adjectives. `add_homonym_adverbs.py` takes the adverbs of Wiktionary (`{{adv ru}}`) whose form
aot has as a short adjective, a short participle or a verb form and no adverb (the filter of aot homonyms had left them
out): 2373 lemmas, `result/homonym_adverbs.slf`, the stress of `{{по-слогам}}` or of the homonym of aot. Not added: the
comparatives (`раньше`), the function words, the forms of nouns (`ножками`).
`rnc_paradigm_fixes.py`: ВИДНЫЙ gets the models of ВЕРНЫЙ (1*a', with the short forms `виден, видна, видно, видны`);
the second genitive (AC) of ШАГ, ДУХ (inanimate), ЛАД, КИПЯТОЧЕК, whose paradigm in Wiktionary has `Р=`. After `--pack`
no new flexia model. Canons changed: seman `03.collocs` (`не хватило духу`: 2,рд), mapost `redub` (`видно` ВИДНЫЙ),
synan `12.very_long` (`пререкались скандально`: the adverb is in the clause, not a clause of a short adjective).

## The adverb РАНЬШЕ (2026-12-08)
`раньше` has two senses: the comparative of `рано` (`встал раньше обычного`; РАННИЙ П сравн in aot) and the adverb
`прежде` (`раньше здесь был лес`; Wiktionary `{{adv ru}}`, left out as "other" by the load). `result/adverb_ranshe.slf`
adds РАНЬШЕ Н. The canon of `11.unsorted.txt` (synan) changed: `Как он раньше жил` takes РАНЬШЕ Н and the group
НАРЕЧ_ГЛАГОЛ `раньше жил`. The contexts of the Russian National Corpus are to be labeled by sense.

## `ни разу`: the second genitive of РАЗ and the oborot (2026-12-08)
The first version of the Russian National Corpus marks `разу` of `ни разу` as the genitive (82 of 148). Wiktionary
has `ни разу` as a phraseologism, the user decided to add both: the second genitive (AC) of РАЗ in
`rnc_paradigm_fixes.py` (`разу`: 2,рд,ед and дт,ед) and the oborot `ни разу` (`data/Obor/ross.txt`, GF НАР, SF TIME,
after `ни_в_коем_случае`). The canons of mapost (fio, hom, other, rare_homonyms, seminouns) changed only by the
numbers of the oborots (`EXPR_NO` + 1).

## Substantivized adjectives of the Russian National Corpus (2026-12-08)
The first version of the Russian National Corpus marks as nouns (С) 168 lemmas that aot has only as adjectives. Those
that Wiktionary has as nouns (`// nouns`, mostly `(п 1a)`: declined as adjectives) are added from
`wiktionary_stress.slf`: `result/substantivized_rnc.slf`, 39 paradigms (БРИТОГОЛОВЫЙ, ПЕРЕДОВАЯ, ХОЛОДНАЯ,
КОНДИТЕРСКАЯ, ОПЕРАЦИОННАЯ, СНОТВОРНОЕ, БЫЛОЕ, ДАЛЬНЕЙШЕЕ, ПОТЕРПЕВШИЙ, УПОЛНОМОЧЕННЫЙ...; УПОЛНОМОЧЕННЫЙ is
`inanim` in the slf, a mistake of the parse of `{{сущ-ru}}`, made `anim`). Not added: the surnames of Wiktionary
(`Кислый`, `Босой`, `Польский`), the letter `р`, `морзе`, and the lemmas without a noun in Wiktionary. Canons changed:
mapost `fio` (`Операционная система`: + ОПЕРАЦИОННАЯ С), seman `corpora100` (`отношение к обвиняемому и потерпевшему`:
both are nouns now, `attitude towards culprit and victim`; `ПОТЕРПЕВШИЙ VICTIM` added to `Dicts/SrcBinDict/dict2809.txt`,
without it the noun was transliterated `poterpevshiy`).

## The words `none` of the Russian National Corpus that Wiktionary has (2026-12-08)
The user decided: a word of the corpus without a reading of aot (`none`) whose lemma and part of speech have a paradigm
in Wiktionary containing the form gets the whole paradigm, but no new function words and no new flexia models. The
filters (words of `none`): function or no part of speech 1238; no paradigm of the lemma in Wiktionary 2869; the
paradigm without the form 271; the lemma with this part of speech already in aot (the paradigms differ, another task)
746; a new flexia model 115; the form has a reading of aot of the same part of speech with another lemma (an error of
the lemma of the annotators: `христиан`, `кур`, `китайцев`, `сорок`) 191. Excluded by hand: close to the function
words (`остальное`, `ничего`, `раз`, `только`, `причем`), the comparatives used as adverbs (`дальше`, `позже`,
`позднее`, `пуще`, `повыше`: as `раньше`, by sense), the names of letters (`а`, `э`, `р`, `я`, `о`, `он`), `нет` С,
`хватит` ПРЕДК, `другое` С (homonyms of very frequent words: the canons of mapost changed in 5 tests), `смог`, `ходя`
(doubtful labels), `ОП`, and the predicatives whose Wiktionary header is `{{adv ru}}` only (`долго`, `естественно`,
`прекрасно`...: aot does not give ПРЕДК to every adverb, cf. `filter_by_aot.py`). `result/rnc_none_wiktionary.slf`,
67 paradigms (`незачем`, `готово`, `положено`, `составляющая`, `посторонний`, `обезболивающее`, `происходящее`,
`Сонин`, `Зинин`, `Галин`, `Шагал`, `Троя`...), no new flexia model. The canon of synan `12.very_long` changed:
`никого постороннего` has the variants of ПОСТОРОННИЙ С too, the best variant is the same.

## СКОРЕЕ ЧАСТ, СКОРЕЕ ВВОДН (2026-12-08)
The full article `скорее` of Wiktionary has `{{помета|частица}}` (более вероятно: `Он скорее умрёт, чем сдастся`) and
`{{вводн.}}` (вернее, точнее), the load had taken the comparative of СКОРЫЙ only. `result/skoree_rnc.slf` adds both
(as ЛУЧШЕ ЧАСТ, ВЕРНЕЕ ВВОДН). The user sees no syntactic difference between the particle and the comparative (the
construction with `чем` is the same, only the lexical meaning differs) and follows the tradition. The Russian tests do
not change.

## ПУЩЕ Н (2026-12-09)
`пуще` is an adverb in Wiktionary (`{{adv ru}}`: `пуще всего`, `пуще огня`, `ещё пуще`), left out by the load as
"other"; aot had ПУЩА С only. `result/pusche_rnc.slf`. The Russian tests do not change.

## НА ЧАСТ (2026-12-09)
The particle `на` (Wiktionary `на 2 {{part ru}}`: `На, держи!`, `Вот тебе на!`; the Russian National Corpus 37), a pair
of НАТЕ ЧАСТ of aot. `result/na_particle_rnc.slf`; HomonymFixList.txt: `* НА ЧАСТ 1` against НА ПРЕДЛ 100000 (the user's
1:100000), Mapost `Rule_DeleteRareHomonyms` removes it, the Russian tests do not change.

## The adverb ДАЛЬШЕ (2026-12-13)
`дальше` has two senses, as `раньше`: the comparative of `далеко` (`отойти дальше от берега`; ДАЛЕКИЙ П сравн in aot)
and the adverb (Wiktionary `{{adv ru}}`: `затем` — `что было дальше`; `продолжая начатое` — `жить дальше`).
`result/adverb_dalshe.slf` adds ДАЛЬШЕ Н. No canon changed. The 686 contexts of the Russian National Corpus are labeled
by sense.

## The surname ТЫСЯЧНЫЙ (2026-12-13)
`майор Тысячный` (И. Грекова, «Под Новый год»; 38 words of the Russian National Corpus, С фам there): aot had the ordinal
ТЫСЯЧНЫЙ ЧИСЛ-П only, Wiktionary has no surname. `result/surname_tysyachny_rnc.slf` adds ТЫСЯЧНЫЙ С фам,од with the
adjectival paradigm of БОСОЙ (stress on the first syllable); no new flexia model, no weight in HomonymFixList (as БОСОЙ).

## ВО ЧАСТ, ВО МЕЖД (2026-12-13)
The colloquial particle `во` (= `вот`: `Во как надо делать!`, `Я тебя во как люблю`) and the interjection `во`
(`Во, какого сома поймали!`, `самомнение -- во!`), Wiktionary `{{part ru}}`, `{{interj ru}}`; the Russian National
Corpus 30 (ЧАСТ there). `result/vo_particle_interj_rnc.slf`; HomonymFixList.txt: `* ВО ЧАСТ 1`, `* ВО МЕЖД 1` against ВО
ПРЕДЛ 100000 (the rule of the rare homonyms of frequent words); the Russian tests do not change.

## ТИХО ПРЕДК (2026-12-13)
`В саду было тихо`, `Стало тихо`: Wiktionary gives `тихо` two senses `{{предик.}}, {{безл.}}` (about the situation and
the weather), Ушаков «в знач. сказуемого безл.»; aot had ТЕМНО, СВЕТЛО, ХОЛОДНО, ТЕПЛО, ДУШНО ПРЕДК but not ТИХО.
`result/tiho_predic_rnc.slf` adds ТИХО ПРЕДК нст (no weight: a frequent use). The Russian National Corpus: 28 ПРЕДК
were `none`. The Russian tests do not change.

## The groups of `none` of the Russian National Corpus with 10 words or more (2026-12-13)
From Wiktionary, `result/rnc_none_wiktionary2.slf`: the names ТОЛИК (`сущ ru m a 3a`) and НИЛА (`сущ ru f a`, no
index: the paradigm of МИЛА 1a); КОРОЧЕ ВВОДН (`{{intro ru}}`) and КОРОЧЕ МЕЖД (`{{interj ru}}`), no line in HomonymFixList (the
parenthetical `короче, ...` is frequent in speech, cf. ВЕРНЕЕ ВВОДН 10000; the user decided); ЗДОРОВО МЕЖД (`здоро́во` = здравствуй), HomonymFixList: ЗДОРОВЫЙ
КР_ПРИЛ, ЗДОРОВО Н, ПРЕДК, ЧАСТ 100000 : МЕЖД 1 (the homonyms not listed have the weight 1). `rnc_paradigm_fixes.py`:
the second locative of ВЕС and ШАГ (`на весу́`, `на каждом шагу́`, Wiktionary `М=`); then `slf_convert --pack`. The
second genitive of КРАЙ, БОК, ПОЛ (`с краю`, `с боку на бок`, `с полу`, `женского полу`; Wiktionary gives only the
locative, the user decided to add it). The canon of mapost `kak` changed (`полу` 2,рд). An oborot `что за` was tried and
removed: mapost `Rule_CHTO_ZA` makes `что за мальчик` one word КАКОЙ, the oborot broke it and matched `что за нами`.

## Names of the Russian National Corpus (2026-12-13)
`result/rnc_names.slf`, names and surnames of the characters of the corpus absent from aot and Wiktionary (as the
surname ТЫСЯЧНЫЙ): НЕМА, КОБА, БАЛА (masculine, the paradigm of СЕМА), НИЗА (МИЛА), ПОНТИЙ (ГЕОРГИЙ), the surnames ДОР
(as ВЕРН), ГЕРНЕ and РОЗЕ (indeclinable, as МОРЗЕ). No new flexia or accent model. `Атабалы` (Искандер, indeclinable in
the corpus) was tried and left out: aot has АТАБАЛА with the genitive `Атабалы`, and the indeclinable homonym broke the
group `дому Атабалы` of synan `12.very_long`.
