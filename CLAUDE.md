# CLAUDE.md

Guidance for Claude Code in this repository. `AGENTS.md` holds the full project
overview and architecture notes; the day-to-day essentials are below.

## Status (2026-12-07): 2.3.0 released

**islenska 2.3.0 was released on 2026-12-07** (tag `2.3.0`, GitHub release
2.3.0; PR #43). PyPI holds 30 islenska wheels plus the sdist. The data are
unchanged: 2.3.0 uses islenska-data 5.0.x, and 5.0.1 is the current one.
What changed is under "2.3.0: `lookup_variants` and words in BÍN" below and
in the release notes.

- It is 2.3.0 and not 2.2.1 because results of `lookup` and
  `lookup_variants` changed (villi's call).
- The first release run failed at once, before anything was built: the
  workflow installed the newest pipx, and pipx 1.19.3 (2026-12) refuses to
  make a virtual environment under the world-writable `/opt/pipx` of the
  GitHub runners ("Cannot write the shared pip path"). `wheels.yml` now
  installs each cibuildwheel with pip (`python -m pip install
  cibuildwheel==4.3.1`, then `python -m cibuildwheel`) and does not use
  pipx; the tag was moved to that commit. GreynirEngine pins
  `pipx==1.19.2` instead (its `a1e2e9b`). Icegrams' `wheels.yml` still
  installs the newest pipx (2026-12-07) and will fail in the same way.
- Verified from PyPI in a fresh venv (CPython 3.14): `pip install
  islenska==2.3.0` gets islenska-data 5.0.1, and the examples of the
  release notes give the new results.

### 2.3.0: `lookup_variants` and words in BÍN (2026-12-07)

PR #43, released in 2.3.0. Report from Málstaður (Orð dagsins):
`lookup_variants("hundslappadrífa", "kvk", ("NF", "FT"))` gave
`hundslappa-drífur` (bin_id 0), although BÍN has the word in the singular
only (145887). 1.3.2 gave `[]`; wrong since 1.4.0.

- Cause: when the word's own entries lack the requested form, `_lookup`
  goes on to the compounder. The whole word is the first split candidate,
  which ends the search with nothing, but `Dict::compound_split()` (libbin,
  1.4.0) passes over a candidate that is a defective noun (singular-only or
  plural-only), the whole word included, and takes `hundslappa` + `drífa`.
  In 1.3.2 the defective test went through the lookup function, which found
  nothing for the whole word.
- Fix (code only, `bindb.py`): `lookup_variants` calls `_lookup` with
  `compounds=False` when `contains()` is true for the word or its lowercase
  form, as `lookup_forms` and the case lookups already kept such words from
  the compounder. libbin is unchanged; `compound_split` still passes over a
  defective whole word.
- 1.3.2 was not consistent either: it gave `[]` only when the whole word
  was in `suffixes.txt`, and compounded every other word in BÍN (most
  proper names: *Tófuson* got `Tófu-sonunum`, *Miðfjarðará* a plural). The
  rule is now the same for every word in BÍN, so it goes further than 1.3.2.
- `add_legur` and `add_negation` still apply to a word in BÍN (villi,
  2026-12-07): they generate from an existing paradigm, and the result must
  have the requested category and inflection. Negation did that already
  (*óræktaður*, in BÍN without degrees, gets `óræktaðri` from *ræktaður*).
  The `-legur` template did not: in
  `lookup_variants` it returned the readings of the input form, whatever
  `cat` and `to_inflection` were (*efnislega*, `ao`, `EST` gave adjective
  entries), in every version. Now `legur_variants` returns the template
  forms that match the request (`Bin._legur_forms` holds the paradigm, 120
  adjective forms and the adverb in *-lega*), bin_id 0, for words in BÍN and
  others alike: *stofnanlegur*, in BÍN without degrees, gets
  `stofnanlegri`. A word that the template resolves is not tried as a
  compound afterwards, as in `lookup`. `lookup` itself is unchanged.
- Entries from the negation rule have bin_id 0 (villi, 2026-12-07: no
  bin_id is claimed for a word form that is not in BÍN). They used to carry
  the bin_id of the adjective without *ó-* (`óræktaðri` under 391699,
  *ræktaður*). This is in `_lookup`, so `lookup` and `lookup_ksnid` change
  too, but only for the words that the compounder does not resolve first
  (it gives `ó-fíkinn`, bin_id 0, as before): 4 % of made-up *ó-* adjectives
  with default options (*óaggressífur*; the last part is not a suffix
  form), 83 % of capitalised ones, 85 % with `add_compounds=False`. The other Ksnid fields are still
  copied from the adjective without *ó-*, `millivisun` included. In
  `lookup_variants`, `lemma` and `bin_id` now apply to the generated
  entry (`negated_variants`): a `bin_id` gives `[]`, and the lemma to pass
  is `óræktaður`, where it used to be `ræktaður`.
- Measured on a 10 % sample of BÍN's lemmas and forms (331 k queries, `Bin`
  and `GreynirBin`) against 2.2.0: 39,016 results changed. Compounder
  results that became `[]`: 29,460 for nouns, 3,230 for adjectives, 1,210
  for verbs; 108 adjectives in *ó-* went from the compounder (`ó-trúaður`)
  to the negation rule (`ótrúaður`); `-legur` results: 2,866 became template
  forms that match the request, 2,142 became `[]` (asked for as adverbs
  with a degree or as verbs). 24 % of the noun lemmas had been given a
  singular or a plural that BÍN lacks. Against 1.3.2 (first version of the
  fix): no query left where the result is generated and 1.3.2 gave `[]`.
  On 158 k made-up words (not in BÍN): compounds unchanged, `-legur` words
  as above. The bin_id change, measured apart: 270 of the 331 k results
  differ, by the bin_id alone; on 5,765 made-up *ó-* adjectives, eight
  methods and three instances (`Bin`, `Bin(add_compounds=False)`,
  `GreynirBin`), nothing but the bin_id differs from 2.2.0 outside
  `lookup_variants`, and the case lookups, `lookup_forms` and casts do not
  change (they do not use the negation rule).
- Tests: `test_variants_of_words_in_bin`,
  `test_variants_legur_and_negation` and `test_negation_has_no_bin_id`
  (`test/test_bin.py`); README, under "Word compounding algorithm" and
  `lookup_variants()`.
- The report's second point, the order of `lookup("gums")`, is the
  canonical order of 2.0.0 (#30), documented in the README under `lookup()`.

### 2.2.0 and islenska-data 5.0.1 (released 2026-11-28)

**islenska 2.2.0 and islenska-data 5.0.1 were released on 2026-11-28** (tags
`2.2.0` and `data-5.0.1`, GitHub release 2.2.0; PR #42). PyPI holds 30
islenska wheels plus the sdist, and the data wheel (30 MB). What changed is
under "Suffix list and vocabulary additions" below and in the release notes.

- It is 2.2.0 and not 2.1.1 because `contains()` and several cast results
  changed (villi's call).
- islenska went first, then the data: 2.2.0 works with the 5.0.0 data, but
  the 5.0.1 data with 2.1.0 or older make `cast_to_*` return adjective forms
  for compounds ending in `armur`, `stöð` and `lengd`. Existing
  installations get 5.0.1 with `pip install -U islenska-data`.
- No dry run was made. The first release run failed at once because GitHub
  had retired `macos-14`; nothing was published, the runner was changed to
  `macos-15` and the tag moved. A release run that fails publishes nothing,
  so it serves as its own dry run.
- Verified from PyPI in fresh venvs (CPython 3.14): 2.2.0 with 5.0.0, the
  same after `-U islenska-data`, and a fresh `pip install islenska`, which
  gets 2.2.0 and 5.0.1.
- Open: villi suggested dropping the macOS x86_64 wheels (2026-11-28). Not
  done: pip would then build from source on Intel Macs. To do it, set
  `CIBW_ARCHS_MACOS: "arm64"` and `"macOS": 1` in the wheel check of
  `wheels.yml`, and fix the wheel lists in `RELEASING.md`.

### 2.1.0 (released 2026-10-15)

**islenska 2.1.0 was released on 2026-10-15** (tag `2.1.0`, GitHub release
2.1.0): free-threaded CPython. PyPI holds 30 islenska wheels plus the sdist.
The data are unchanged: 2.1.0 uses islenska-data 5.0.0, as 2.0.0 does. It is
2.1.0 and not 2.0.1 because it adds a feature, raises the cffi floor and
removes `LFU_Cache` (the semver rule in `RELEASING.md`).

What went into 2.1.0 (PR #39 by HaukurPall plus three review commits,
merged with a merge commit):

- Free-threaded CPython has no abi3, so `setup.py` and `bin_build.py` build
  a regular extension when `Py_GIL_DISABLED` is set. cffi `>=2.0.0` (build
  and runtime): the first cffi that runs without the GIL.
- `wheels.yml` builds `cp314t` and `cp315t`; `test/wheel_smoke.py` asserts
  that the GIL stays off. A step checks that all six wheel types exist for
  every architecture, because cibuildwheel passes when a build selector
  matches nothing.
- `python-package.yml` tests 3.14t and 3.15t, a second time with
  `pytest-run-parallel --parallel-threads=8` (tests that use `monkeypatch`
  run serially there).
- `GenerationalCache` (`basics.py`) replaces `LFU_Cache`: two generations of
  up to 4096 word forms, shared by all threads and read without a lock. A
  race at worst computes a key twice or drops a generation early. Each entry
  is a `_CachedLookup` (`bindb.py`) holding the Ksnid list and, made on first
  use, the BinEntry tuples without and with suffix-only (birting 'S') entries.
- `Bin._init_lock` serializes the one-time class setup in `Bin.__init__`
  (`_bc`) and `GreynirBin.__init__` (BinErrata.conf).
- The mmap buffers are released with `ffi.release`, which fixed a
  `BufferError` at shutdown on free-threaded builds.
- `bin_build.py` adds `-O2` when neither the interpreter's CFLAGS nor the
  CFLAGS/CXXFLAGS environment variables hold an `-O` flag (Gentoo's Python
  records none, which left libbin at `-O0`, 4× slower).
- New tests: `test/test_cache.py`, `test/test_threads.py`.

Measured in #39 (`Bin.lookup` on real text, thousands of lookups/s): GIL
build, 1 thread, 204 → 313; 3.14t, 8 threads, 155 → 1008 (8 processes on
the GIL build reach 890).

Verified: the dry run `2.0.1-test1` built all 30 wheels (the tag was deleted
afterwards), then the release run passed. A fresh `pip install
islenska==2.1.0` on CPython 3.14 (GIL) pulls in islenska-data 5.0.0 and
works. The free-threaded wheels are tested only by the CI smoke tests; 3.14t
is not installed on this box.

### 2.0.0 (released 2026-10-13)

**islenska 2.0.0 and islenska-data 5.0.0 were released on 2026-10-13**
(tags `2.0.0` and `data-5.0.0`, GitHub release 2.0.0). PyPI holds 20
islenska wheels plus the sdist, and one islenska-data wheel (30 MB). A
fresh `pip install islenska==2.0.0` pulls in islenska-data and reads the
data from it. The islenska-data PyPI project now belongs to the Miðeind
organization. The 1.6.0 plan became 2.0.0 because of the data split and the
new result order; what changed is in the GitHub release notes and under
"Roadmap" below.

What went into 2.0.0 (PRs #30-#35):

- #30 canonical order of a form's readings: by bin_id, then paradigm order
  (`mark_order.csv`), then source order, in binpack and in libbin's compound
  restoration.
- #31 `compressed.bin` is always a compact build; the full build and
  `tools/parity.py` are gone.
- #32 the `islenska-data` package (`islenska-data/`) and its release
  workflow `data-release.yml`.
- #33 `lookup_variants` accepts the adverb degree marks FST/EST.
- #34 (external, sverrirs) `bincompress.py` takes `memoryview`s of the
  memory map instead of copying ~90 MB per process; its tracemalloc test is
  skipped on PyPy.
- #35 the switch:
  - islenska 2.0.0 depends on `islenska-data ~= 5.0.0`, not `~= 5.0`: that
    would accept a 5.1 data format, which the exact format check rejects.
  - The islenska wheels and sdist carry no data: `MANIFEST.in` prunes
    `resources/`.
  - `basics.data_dir()`: islenska's own `resources/` if it holds any data
    file (a source checkout; binpack needs the DAWGs there before
    `compressed.bin` exists), else islenska-data, else `RuntimeError`.
  - The dev environment gets islenska-data from PyPI. Until 2026-11, a
    `[tool.uv.sources]` entry installed the local, empty `islenska-data/`
    subproject instead, so a fresh `uv sync && uv run pytest` failed; CI
    now installs the subproject explicitly (`-e . -e ./islenska-data`).
  - `wheels.yml`:
    - cibuildwheel 4.3.1 builds PyPy 8.0 (`pp80`) and 3.12; 4.2.1 still
      builds `pp73`.
    - Linux aarch64 wheels on `ubuntu-24.04-arm` (`ubuntu-26.04-arm` since
      #38).
    - `test/wheel_smoke.py` runs for every wheel with the run's own data
      wheel.
    - No `.bin` is allowed in any wheel or the sdist.
  - CI builds the islenska-data wheel once per set of inputs and caches it,
    through the composite action `.github/actions/islenska-data`, used by all
    three workflows (see "Data package" in `AGENTS.md`).
  - Copyright years are 2026.

GreynirKbd: mideind/GreynirKbd#5, merged 2026-10-13, moved its submodule
from 1.4.0 to 2.0.0 and its `data/grammar/compressed.bin` to the
islenska-data 5.0.0 file. Its replays and error sets are bit-identical to
1.4.0, and its docs no longer mention `--compact` or `tools/parity.py`.

Tested locally after the release, installed from PyPI into fresh venvs:
PyPy 3.12 (8.0.0) gets the `pp312-pypy312_pp80` wheel (42 passed, the
tracemalloc test skipped), and CPython 3.15.0 gets the `cp310-abi3` wheel
(43 passed, no deprecation warnings). 3.15 is in the CI matrix and the
classifiers since 2026-10-13.

CI after the release (#38): every action is on its Node.js 24 version, the
Slack failure notifications go through `slackapi/slack-github-action`, and
every Linux job runs on an explicit `ubuntu-26.04` (`ubuntu-26.04-arm` for
aarch64) instead of `ubuntu-latest`, which moves to Ubuntu 26 from
2026-10-19. Windows keeps `windows-latest`. macOS is on `macos-15` since
2026-11-28: GitHub retired `macos-14`, which failed the first 2.2.0 release
run ("The configuration 'macos-14-arm64-us-default' is not supported").
The current labels are in the README of `actions/runner-images`.

### Lessons from 2.0.0

- `tools/compact.py`'s `_candidates()` swallows every exception as "no
  splits". A broken compounder therefore used to yield a silent full build.
  `compact.select()` now loads the DAWGs up front, and binpack exits if
  nothing is dropped; keep both guards.
- Test data-location changes with a from-scratch build: remove
  `src/islenska/resources/compressed.bin` and run `tools/binpack.py`. The
  local file being present hid the bug above until CI ran.

### Suffix list and vocabulary additions (2026-11; islenska 2.2.0, islenska-data 5.0.1)

Why: *vélarmar* (SpaceX news, 2026-11-14) was an unknown word on greynir.is.
`vél` was a known prefix; no form of `armur` was in `suffixes.txt`, which
dates from 2021 and leaves out many BÍN forms, some on purpose.

What changed: forms added to `suffixes.txt` (the missing forms of
`stöð`, `lengd`, `heild`, `skjár`, `klerkur`, `amma`, `vasi`, `glans`,
`vinstri`, and `armur`, `verkun`, `dama`, `kelling`, `pulsa`, `stía`, `hula`,
`löndun`, `hold`, `bingur`, `barð`, `garmur`, `svíning`, `kurlari`, `nikka`,
`húnn`); new Greynir vocabulary at the end of `ord.auka.csv` (`innviður` in
the singular, `vélarmur`, `eldgosavá`, `hraunavá`, `hraunvá`, the plural of
`framhjáhald`, and the recurring compounds `fiskeldisseyra`, `holdasæði`,
`hrossasæði`, `bíltjakkur`, whose last parts are not suffixes, `Thorsari`,
and the agent nouns `röflari`, `giggari`, `heklari`, `púlari`, `peppari`);
`varpari` and `passari` as suffix-only entries in `ord.suffixes.csv` (utg -1: *hlað-varpari*, *hunda-passari* get the whole
paradigm, but `varpari` alone is not a word), with their forms in
`suffixes.txt` (208 forms added in all). Tests in
`test/test_suffixes.py`, skipped on an installed islenska-data older than
5.0.1.

Case casting (`Bin._cast_to_case`, code, so it needs an islenska release
with the data): `armur`, `stöð` and `lengd` are also adjective forms, and
casting took the adjective reading first (`cast_to_dative("vélarmur")` gave
`vél-örmum`). Now a word that the compounder resolved (bin_id 0) is cast as
a noun if it has a nominative noun reading; words in BÍN keep the
adjective-first rule (*gul* → *gulri*). No cast result carries a hyphen
that the input lacks (compound adjectives, `-legur` adjectives).

Casting of comparatives (code as well, older than this work):
`cast_to_accusative("fallegri")` gave *fallega*. The case lookup starts from
every reading of the word form, and *fallegri* is also the dative of the
positive degree in the feminine; the old filter looked only for `VB` or `SB`
in the mark, which `MST` has neither of. It hit 5,452 of BÍN's 17,257
adjectives with a comparative. Now the result must have the degree and
declension of the chosen reading (the first part of the mark), and where a
word has alternative forms (*snotrari*/*snoturri*, marks ending in `2`) the
forms of the input's own series come first, so every comparative is cast to
itself. Not done, on purpose: requiring the gender of the chosen reading as
well. That turns the dative of every weak form in *-a* from *stóra* (right
for *stóra húsið*) into *stóru* (right for *stóra konan*), 151 k casts of
432 k adjective forms, with no better claim to be right; a caller that knows
the gender passes a `filter_func`.

Suffix-only entries in plain `Bin` (code as well): `lookup` resolved
*pönkisti* and *hlaðvarpari*, but `lookup_nominative` etc., `lookup_forms`
and `cast_to_*` did not, because `Bin._filter_meanings` drops every bin_id
in the Greynir range, and suffix-only entries have such ids. The case
lookups now keep them for the last part of a compound
(`Bin._suffix_only_ids`), so `Bin` and `GreynirBin` agree on these words.
Entries that a class does not return (code as well, older than this work):
the data file holds the Greynir vocabulary, hidden from plain `Bin`, and the
suffix-only entries, which are not words on their own in either class.
`contains` and `in` asked the trie, so they were true for both kinds, and
the case lookups use `contains` to decide that a word is in BÍN and must not
be compounded. So `Bin.lookup("vélarmur")` gave `vél-armur` while
`lookup_dative` and `lookup_forms` gave nothing (1,483 vocabulary forms),
and `GreynirBin.lookup_dative("passari")` returned the suffix-only entry.
Now `contains` is true only if `lookup` finds an entry without generating
one, the case lookups drop suffix-only entries unless the form is the last
part of a compound (`Bin._case_meanings`), and a cast removes the
compounder's hyphens from a word that has hyphens of its own
(`Vestur-vélhundi`, was `Vestur-vél-hundi`). GreynirEngine uses `GreynirBin`
only (`reynir/bindb.py`), so the plain `Bin` changes do not reach it.

Suffix-only entries that BÍN also has (`ord.suffixes.csv`, data): `beri`,
`gjafi` and `stýra` repeated BÍN entries form for form, so every compound of
them got each reading twice (the compounder sets bin_id to 0, which was the
only difference). They are deleted; the forms stay in `suffixes.txt`, so the
compounds resolve as before, from the BÍN entry. The set of lemmas that the
compact build drops did not change. `test_suffix_only_entries_are_not_in_bin`
fails when a suffix-only entry has no form that a BÍN entry of the same
lemma and category lacks. Before adding a suffix-only entry, look the lemma
up in BÍN.

`sær` (lo) stays whole, 120 forms, although BÍN has its 48 positive forms
(bin_id 494909): BÍN lacks the comparative and superlative. Tried on
2026-11-28: with the entry cut down to the 72 forms that BÍN lacks, every
form of *tölvusær* is still found, but `lookup_variants` no longer gets from
the positive to the comparative or superlative or back, because it stays
within one bin_id and the paradigm is then split over two. So a suffix-only
entry must hold the whole paradigm. Readings still come twice where BÍN
itself has two entries of one lemma and category (`sær` 494909 and 561848,
the verb `bera`, `ró`); only removing duplicates in the code
(`Bin._prefix_meanings`) would end that, and it has not been done.

Rules for a suffix form (a form lets any unknown 'known prefix + form' pass
as a compound, and the longest last part wins the split):

- No forms of three letters or fewer (`arm` accepts *alarm*, `ker` accepts
  *Parker*), and no verbs (their short irregular forms: `er`, `et`, `las`).
- No form that is a linking letter plus an existing suffix form: `sverð`
  turned *kolefnis-verð* into *kolefni-sverð*, `skafl` took *efnis-kafli*,
  `seyra` *blómkáls-eyra*, `spanna` *pottjárns-panna*, `tjakka` *haust-jakki*,
  `armanna` and `damanna` the *-ar-manna* and *-da-manna* genitives. This is
  why `sverð`, `skafl`, `sæði`, `seyra`, `spönn` and `tjakkur` are not in.
- An established word with few compounds belongs in the vocabulary
  (`ord.auka.csv`), not the suffix list. Check `ord.add.csv` and
  `ord.auka.csv` first (*eldfjallavá* and singular *sifjaspell* were there
  already). Vocabulary is visible through `GreynirBin` only.
- A vocabulary entry gets its whole paradigm. A form that coincides with a
  form of another word (*innviði*, *vélarmanna*) stays in: such ambiguity is
  normal in Icelandic, and a missing valid form is a bug (villi, 2026-11-15).
  This differs from the suffix forms above, which are left out because they
  replace a correct split with a wrong one, not because they add a reading.

How to test a change: look up every distinct word form of a large corpus
before and after the rebuild, with `Bin` and `GreynirBin`, and read all the
words whose result changed, not only the newly resolved ones. Testing a
candidate against unknown words alone misses the stolen linking letters.

## Tooling

This project is managed with [uv](https://docs.astral.sh/uv/) — dependencies
are declared in `pyproject.toml` and pinned in `uv.lock`. Run dev tools through
`uv run` so they use the locked project environment.

## Key commands

```bash
# Sync the environment, including dev tools (pytest, pyright)
uv sync --extra dev

# Run the test suite
uv run pytest

# Type-check (strict pyright; config in pyrightconfig.json, target Python 3.10)
uv run pyright
```

`ruff` is not a project dependency; lint with `ruff check src/islenska` using a
separately installed ruff (this is how CI runs it).

The C++ code is the `libbin` library in `libbin/` (C API in
`libbin/include/libbin/bin.h`; see `libbin/README.md`). Rebuild the CFFI
extension after editing it with `uv pip install -e . --no-build-isolation` —
never run `bin_build.py` directly (see `AGENTS.md` for the reason). The
library also builds standalone: `cmake -S libbin -B libbin/build && cmake
--build libbin/build && ctest --test-dir libbin/build`.

`compressed.bin` is always a compact build: `tools/binpack.py` leaves out the
word forms of compounds that the compounder regenerates exactly, and libbin
restores them on lookup; see "Compact build" in `AGENTS.md`. There is no full
build or parity tool any more (removed 2026-10-02 by decision). After changing
the selection rules (`tools/compact.py`) or the restoration code
(`libbin/src/dict.cpp`), rebuild the data and run the test suite
(`test/test_compact.py`, `test/test_canonical_order.py`).

Installed islenska reads its data from the separate package `islenska-data`
(`islenska-data/` in this repo; see "Data package" in `AGENTS.md`), a
dependency since 2.0.0; `basics.data_dir()` uses islenska's own
`src/islenska/resources/` instead when it holds any data file. `uv sync`
installs the released islenska-data from PyPI, so a fresh checkout runs its
tests without building data; never point `[tool.uv.sources]` at the local
`islenska-data/` subproject (it's empty, see "Data package" in `AGENTS.md`).
Stage and build it with `uv run python tools/data_package.py && uv build
--wheel islenska-data -o dist-data`.

## Roadmap

### 1.5.0 (released 2026-10-02)

Deterministic order of case lookups (PR #28) and Python 3.10+ only, with
`cp310-abi3` wheels (PR #29). Python 3.9 users stay on 1.4.0.

### 2.0.0 (released 2026-10-13): data package, new wheels

Why the split: after 1.5.0 the `islenska` project used about 8.7 GB of
PyPI's default 10 GB project limit, ~454 MB per release, because every wheel
and the sdist carried the ~50 MB `compressed.bin`. The PyPy wheels would
have made that ~860 MB. The data package has its own 10 GB and is released
only when the data change, as a wheel only (an sdist would just duplicate
the data). The 2.0.0 islenska wheels total 4.9 MB. Do not delete old
releases to save space: 1.0.2-1.0.4 take 4.6 GB, but deleting them is
irreversible and would push anyone pinned to them onto source builds.

islenska-data versions are `<format major>.<format minor>.<data release>`:
5.0.x for `Greynir 05.00.00`. New BÍN data in the same format means a new
patch release of islenska-data and no islenska release. A new format needs a
new islenska-data minor or major version and an islenska release that
requires it. The process is in `RELEASING.md`.

Compact-only data, as verified on 2026-10-02 against the then-existing full
build with a Bin-level comparison: 11.9 k words, every public lookup method,
`Bin` with default and non-default options, and `GreynirBin`; 1.37 M
comparisons.

- Content is identical, dropped compounds included: they come back as
  genuine BÍN entries with their own bin_ids, even with compounding off.
- The order is identical after the canonical order (#30). Before it,
  `cast_to_dative("kvótakerfi")` gave *kvótakerfum*.
- Uncached `Bin.lookup` per word: random forms 14 -> 21 µs, forms of
  dropped compounds 12 -> 24 µs, made-up compounds 44 -> 61 µs (a trie miss
  now tries restoration first). Bin's cache absorbs much of this.
- `compressed.bin` is 55 MB (26 MB deflated); the data wheel is ~30 MB.
- Still open: whether anyone needs a full file. Nobody has asked;
  `ISLENSKA_BIN_FILE` can point at one built by an older checkout.

PyPy: PyPy 8.0 (September 2026) changed the ABI tag from `pp73` to `pp80`,
and PyPy 3.12 (beta in 8.0) is the line going forward. Both ABIs of
`pp311` ship, because pip installs the newest version even if it has to
build from source; dropping `pp73` would move that breakage to PyPy 7.3
users. Retire the cibuildwheel 4.2.1 step (pp73) once PyPy 7.3 is no longer
worth supporting. PyPy's abi3 support is incomplete in 8.0 and does not suit
a CFFI extension anyway, so PyPy keeps one wheel per ABI.

### 2.1.0 (released 2026-10-15): free-threaded Python

`cp314t` and `cp315t` wheels and a word cache that threads share without a
lock (PR #39); see "Status" above. Free-threaded CPython has no stable ABI,
so each new version needs a wheel of its own: for 3.16t, add `cp316t-*` to
`CIBW_BUILD` and `cp316-cp316t` to the expected set of the wheel check in
`wheels.yml`, and `3.16t` to the matrix in `python-package.yml`.

### 2.2.0 (released 2026-11-28): casting, `contains`, suffix list

Case casting of compounds and comparatives, `contains()` and the case
lookups in line with `lookup()`, and islenska-data 5.0.1 (PR #42); see
"Status" above.

### 2.3.0 (released 2026-12-07): `lookup_variants`, bin_id of generated entries

`lookup_variants` does not compound a word that is in BÍN, the `-legur`
template returns the requested forms, and entries from the negation rule
have bin_id 0 (PR #43); see "Status" above.

### Possible later step: one wheel for every non-CPython interpreter

Load `libbin` as a plain shared library through CFFI's ABI mode (`dlopen`)
and ship it as a `py3-none-<platform>` wheel. Such a wheel works on every PyPy
version, including future ABI bumps, and on GraalPy, with no rebuilds.
CPython keeps the faster API-mode `cp310-abi3` wheels, which installers prefer
over `py3-none` when both match.
