# nlp_base

Base NLP libraries and dictionaries of [aot.ru](http://aot.ru) (formerly `morph_dict`), shared by
[RML](https://github.com/sokirko74/aot) and [DDC](https://github.com/sokirko74/ddc3):

- `common/` — common utilities (`utilit.h`, single-byte encodings, utf8, ...);
- morphology: `agramtab/`, `morph_wizard/`, `lemmatizer_base_lib/`, `morph_gen/`, ...
  and the morphological dictionaries in `data/{Russian,English,German}`;
- graphematics: `graphan/` (`GraphanLib`, `GraphmatThick`) with the dictionaries
  `data/GraphAn`, `data/Obor`, `data/GerObor`, `data/EngObor`;
- structural dictionaries (Ross): `dicts/StructDictLib`, `dicts/StructDictLoader`.

The library is used as a git submodule named `nlp_base` (includes are written as
`#include "nlp_base/common/utilit.h"`, so the parent of the submodule must be in the include path).
The code must stay compilable under Windows (RML) and Linux.

This repository contains sources of Aot.ru morphological dictionaries (Russian, English and German) and
C++ sources for manipulating these dictionaries (editing, creating binary versions). Russian morphological dictionary is based on
Zaliznyak's grammar dictionary; since 2026 it is checked against and extended from the Russian Wiktionary (ru_wiktionary_merger).
