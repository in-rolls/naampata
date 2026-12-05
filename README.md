# Naampata

Naampata reads Bihar surname counts at the state, district, and block levels. It uses the 2020 electoral roll as the adult population denominator. The Mahadalit enumeration supplies household counts by the head’s surname and recorded Scheduled Caste jati. The reader exposes the counts and their denominators. Estimating an adult jati probability also requires translating the household counts to adults.

## Use the reader

Use Python 3.13 or later. Install from a checkout with `python -m pip install .`. Run `python examples/read_counts.py` to try both lookups on invented data. For Bihar, supply the directory containing the extracted aggregate pack. The candidate data pack is held privately pending a decision on data redistribution.

```python
from naampata import Population

bihar = Population("bihar_counts")
bihar.surnames("roll", "district", roman="ram", district="araria")
bihar.jatis("ram", "block", district="araria", block="narpatganj")
```

The district query finds 23,833 registered electors indexed under राम out of 1,809,470 Araria elector records. A Roman search can return several original spellings, each with its own count. The block query finds 1,506 households recorded as Chamar among 1,521 Narpatganj households indexed under Ram, or 99.01%.

The same household query is available on the command line.

```sh
naampata jatis ram bihar_counts --district araria --block narpatganj
```

The Bihar pack requires at least 50 records for a surname in an area and at least five households for a displayed jati. It withholds additional cells when subtraction could reveal small counts. Percentages retain the full surname denominator, so visible shares can sum to less than 100%. Use `bihar.areas(source, "block", district="araria")` to discover each source’s block labels.

The [API walkthrough](https://github.com/in-rolls/naampata/blob/main/docs/walkthrough.md) shows how to find block labels, interpret withheld counts, and look up spelling variants.

## Development

Run `make test` for the synthetic test suite, `make docs` for the documentation, and `make ci-docker` for the Linux checks. The software is MIT licensed.
