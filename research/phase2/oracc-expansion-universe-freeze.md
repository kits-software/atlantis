# ORACC expansion universe freeze

## Status and boundary

**Status:** `corpus_universe_frozen_relation_search_not_started`

This artifact freezes the current public, pre-400 BCE ORACC expansion beyond
RINAP. It defines corpus membership, format coverage, date admission, source
lineage, and rights boundaries only. No Atlantis relation vocabulary was
defined, no text content was searched, and no candidate hits were inspected.
A future non-observation will remain bounded to the admitted archive snapshot;
it cannot establish the absence of lost, unpublished, unindexed, or excluded
texts.

The machine authority is
[`oracc-expansion-universe-freeze.json`](./oracc-expansion-universe-freeze.json).
The official acquisition route is the
[ORACC JSON archive index](https://oracc.museum.upenn.edu/json/). The matching
verifier is
[`scripts/freeze_oracc_expansion_universe.py`](../../scripts/freeze_oracc_expansion_universe.py).

## Frozen archives

| ZIP | Bytes | HTTP Last-Modified | Internal UTC | SHA-256 |
|---|---:|---|---|---|
| `ribo-babylon2.zip` | 640,282 | 2023-03-20 09:19:22 GMT | 2023-03-20T09:19:21 | `6c4958bfd5cfe038bc3d88662c76d283d56254ab5ea66bd567e2fe7894ea18bb` |
| `ribo-babylon3.zip` | 146,323 | 2023-03-20 09:21:00 GMT | 2023-03-20T09:21:00 | `5b3b8525f3eb3522d8d0bd48786e8bf26342f98e25418967e2ef5f17837bc42c` |
| `ribo-babylon4.zip` | 73,023 | 2023-03-20 09:21:29 GMT | 2023-03-20T09:21:28 | `8cbecd9260c195fefb7809c6eb6fc1280bd6d9ffea4737f6d17fa651b49a57eb` |
| `ribo-babylon5.zip` | 22,630 | 2023-03-20 09:22:06 GMT | 2023-03-20T09:22:06 | `dec28532c8ac02b81f21400e112085ced2312276a69d03b7668a7d535a9d44a4` |
| `ribo-babylon6.zip` | 2,760,489 | 2023-03-20 09:24:31 GMT | 2023-03-20T09:24:30 | `cd3af9d086eca116eb574a2b3fcb7bc9ffac4b28f33f6da00244f4bb979981f0` |
| `ribo-babylon7.zip` | 10,151,157 | 2024-05-08 12:43:12 GMT | 2024-05-08T12:43:09 | `af1015a4067d0824642b60a55af34f861fff89e1b851b8318a3d454bdab59af0` |
| `ribo-babylon8.zip` | 294,257 | 2023-03-20 09:25:46 GMT | 2023-03-20T09:25:45 | `58cc57a9738aabdf3586109c56cf4e4a6bf4a3db12c7be6cc982de3ce1c76528` |
| `etcsri.zip` | 13,205,491 | 2026-08-07 18:04:54 GMT | 2026-08-07T18:04:51 | `9899024355300599e1a277c0385c420057374db7b9d1a4636d16cf94d3133826` |
| `aemw-amarna.zip` | 8,080,058 | 2024-07-05 11:22:10 GMT | 2024-07-05T11:22:08 | `aaccf5e85cf3454218bdca5787b9f1d4d213d211bcd3227e626d60809644f25d` |
| `epsd2-literary.zip` | 39,510,771 | 2024-03-13 09:36:46 GMT | 2022-12-07T16:21:34 | `7bc5b6d1ab4919cf64ce305fb33474d3ab2272a003ffe4d20928574f0151ea31` |

The index has no `ribo-babylon9.zip`. `ribo-babylon10.zip` is excluded because
its Antiochus I text dates to 281-261 BCE, after the cutoff. RIBo Babylon 8 is
fixed to the three current Cyrus II IDs—`Q006653`, `Q006654`, and `Q006655`—so
future additions under “and successors” cannot silently enter this test.

## Coverage

| Package | Catalogue | Catalogue-only | Corpus/ATF | Lemma | English registered |
|---|---:|---:|---:|---:|---:|
| RIBo Babylon 2 | 40 | 2 | 38 | 38 | 38 |
| RIBo Babylon 3 | 4 | 0 | 4 | 4 | 4 |
| RIBo Babylon 4 | 6 | 0 | 6 | 6 | 6 |
| RIBo Babylon 5 | 1 | 0 | 1 | 1 | 1 |
| RIBo Babylon 6 | 127 | 1 | 126 | 125 | 125 |
| RIBo Babylon 7 | 244 | 12 | 232 | 214 | 214 |
| RIBo Babylon 8 | 3 | 0 | 3 | 3 | 3 |
| ETCSRI | 1,802 | 345 | 1,457 | 1,457 | 1,448 |
| AEMW/Amarna | 379 | 74 | 305 | 305 | 305 |
| ePSD2/literary | 1,254 | 232 | 1,022 | 1,006 | 90 |
| **Raw total** | **3,860** | **666** | **3,194** | **3,159** | **2,234** |

Catalogue-only records are not analyzable text and are excluded. ORACC
`corpusjson` carries transliteration and lemma structure but not translation
nodes. “English registered” means that `metadata.formats["tr-en"]` lists the
ID; official TEI or HTML can be retrieved only after the relation protocol is
separately sealed.

## Exact lineage exclusions

RIBo Babylon 6 directly overlaps the frozen RINAP corpus by 87 QIDs:

- RINAP 3: `Q004037-Q004038`.
- RINAP 4: `Q003333-Q003368`, `Q003373-Q003376`, and `Q003382`.
- RINAP 5: `Q003799-Q003821`, `Q003840-Q003855`, and
  `Q003857-Q003861`.

Eighty-six of those 87 have RIBo lemma and English registration;
`Q003344` does not. Six additional RIBo texts—`Q006323-Q006328`—are Sargon II
Babylonian inscriptions based on Grant Frame/RIMB 2. Their IDs do not overlap
RINAP 2, but their king and editorial lineage do, so the conservative
independence block excludes them too. Babylon 6 therefore contributes 33
corpus/lemma/English IDs, not 126.

ETCSRI and ePSD2 both contain `Q000376`, the Utu-hegal composition. ETCSRI is
the canonical copy; the ePSD2 QID is excluded. This is a distribution duplicate,
not corroboration.

## Date and unit boundaries

- RIBo 2-5 cover ca. 1157-979 BCE and share RIMB 2/Grant Frame lineage. They
  are one post-Kassite Babylonian block, not four independent tests.
- RIBo 6 spans 978-626 BCE but remains a conditional secondary block after
  the RINAP exclusions.
- RIBo 7 is a distinct Neo-Babylonian block, 625-539 BCE, but the project is
  partial. Its silence cannot be dynastic absence.
- RIBo 8 is the three-record Cyrus II block, 559-530 BCE.
- ETCSRI is fully pre-cutoff, from the 25th through 16th centuries BCE. Its
  Q-records still require period, ruler, and formula clustering.
- AEMW/Amarna contains 305 physical P-tablet letters from the mid-14th-century
  diplomatic network. This is an Egyptian archive/find context and an
  Akkadian diplomatic corpus, not an Egyptian-language corpus.
- ePSD2 periods normally date surviving witnesses, not first composition.
  Its Q layer contains 390 Old Babylonian composites, 387 lemmatized and no
  registered English translation. After removing `Q000376`, the primary layer
  is 389/386/0. Its alternative P layer has 617 securely period-tagged corpus
  records, 605 lemmatized and 84 English-registered. The eight Unknown-period
  X records and all Unknown, Uncertain, or unset P records are excluded.
- P witnesses and Q composites must never be pooled as independent evidence.

## Preregistered origin-family blocks

| Block | Corpus | Lemma | English | Independence treatment |
|---|---:|---:|---:|---|
| RIBo 2-5 combined | 49 | 49 | 49 | One Babylonian royal family |
| RIBo 6 residual | 33 | 33 | 33 | Conditional secondary block |
| RIBo 7 | 232 | 214 | 214 | One Neo-Babylonian royal family |
| RIBo 8 | 3 | 3 | 3 | Small Achaemenid family |
| ETCSRI | 1,457 | 1,457 | 1,448 | Independent early Sumerian block; stratify internally |
| AEMW/Amarna | 305 | 305 | 305 | Strongest documentary control; cluster senders/network |
| ePSD2 Q primary | 389 | 386 | 0 | Literary family; culturally linked to Sumerian tradition |
| ePSD2 P sensitivity | 617 | 605 | 84 | Alternative only; do not pool with Q |

The composition-primary mechanical universe is 2,468 corpus IDs, 2,447
lemmatized IDs, and 2,052 English-registered IDs. Replacing the ePSD2 Q layer
with the physical-witness sensitivity layer yields 2,696/2,666/2,136. These
totals are scheduler denominators, never counts of independent evidence or
probabilities.

## Rights split

All ten generated `metadata.json` files declare CC0 1.0. All 425 RIBo member
credits and all 379 AEMW/Amarna member credits state CC BY-SA 3.0 for the
annotated edition. ETCSRI and ePSD2 have no member-level credit strings in
these packages, so ORACC's default CC BY-SA boundary remains in force unless a
project-specific page says otherwise. Preserve project/editor attribution for
text and translations. PDFs, object images, museum images, and other
third-party assets require separate rights review and are outside this freeze.

## Reproduction

Run:

```sh
python3 scripts/freeze_oracc_expansion_universe.py
```

The verifier downloads only the official archive index, the ten frozen ZIPs,
and four RINAP reference ZIPs needed for lineage comparison. It checks archive
hashes, timestamps, counts, licenses, exact overlap IDs, date strata, and block
totals without reading any `corpusjson` text.

