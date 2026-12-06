# Naampata

[![CI](https://github.com/in-rolls/naampata/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/in-rolls/naampata/actions/workflows/ci.yml?query=branch%3Amain)
[![Documentation](https://img.shields.io/badge/docs-github.io-blue)](https://in-rolls.github.io/naampata/)

Naampata estimates the share of adults with a given surname in Bihar who belong to each covered Scheduled Caste jati. The Mahadalit register supplies the households, their recorded jati and their reported family size. The 2020 electoral roll supplies the adult population denominator by surname and place.

## Use the reader

Use Python 3.13 or later. Install from a checkout with `python -m pip install .`. Run `python examples/read_counts.py` to try the lookups on invented data. For Bihar, supply the directory containing the extracted aggregate pack. The candidate data pack is held privately pending a decision on data redistribution.

```python
from naampata import Population

bihar = Population("bihar_counts")
bihar.estimate_jatis("ram", "block", district="araria", block="narpatganj")
bihar.surnames("roll", "district", roman="ram", district="araria")
bihar.jatis("ram", "block", district="araria", block="narpatganj")
```

## How the adult estimate works

For Ram–Chamar in Narpatganj, 1,506 households report 6,756 members. We assign members the head’s indexed surname and the household’s jati. We assume 54.4% of those members are at least 18. The roll supplies 5,181 matched Ram electors across communities. The estimated Chamar share among adults indexed under Ram in this block is **6,756 × 0.544 / 5,181 = 70.94%**. If the adult fraction were 50% or 60%, the share would be 65.20% or 78.24%.

The 54.4% assumption comes from 2011 Census figures for Bihar. Of 104,099,452 residents, 47,503,065 were aged 0–17. We apply the rounded complement to every surname, jati and area. The district extracts have one age field per household. When member ages become available, we can count adults directly and measure the error in this assumption. The register’s date and completeness are unverified. Differences in surname indexing, registration and source coverage also affect the estimate. [Bihar age breakdown, p. 14](https://biharvha.org/wp-content/uploads/2023/08/endline-evaluation-report.pdf#page=14)

`estimated_share` runs from 0 to 1. `matched_electors` sums visible indexed roll spellings whose preferred Roman rendering equals the household surname. Suppressed spellings and alternative renderings can reduce that denominator. A check against private roll counts found that suppression alone omitted more than 5% of known matching electors in 17 of the 551 district–surname groups that returned estimates. Blocks require a unique exact crosswalk match within their district. When a denominator is unavailable or estimated adults across **all** enumerated jatis for that surname exceed matched electors, the share is null and `status` gives the reason. Only covered, displayed jatis receive rows. Use these estimates for aggregate research.

The district query finds 23,833 registered electors indexed under राम out of 1,809,470 Araria elector records. A Roman search can return several original spellings, each with its own count. The block query finds 1,506 households recorded as Chamar among 1,521 Narpatganj households indexed under Ram, or 99.01%.

The same household query is available on the command line.

```sh
naampata jatis ram bihar_counts --district araria --block narpatganj
```

The Bihar pack requires at least 50 records for a surname in an area and at least five households for a displayed jati. It withholds additional cells when subtraction could reveal small counts. Percentages retain the full surname denominator, so visible shares can sum to less than 100%. Use `bihar.areas(source, "block", district="araria")` to discover each source’s block labels.

The [API walkthrough](https://in-rolls.github.io/naampata/walkthrough.html) shows how to find block labels, interpret withheld counts, and look up spelling variants.

## Development

Run `make test` for the synthetic test suite, `make docs` for the documentation, and `make ci-docker` for the Linux checks. The software is MIT licensed.
