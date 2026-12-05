# Use the Bihar reader

## Open the pack

On Python 3.13 or later, pass the directory containing the extracted pack’s `manifest.json` to `Population`. The methods that read tables return PyArrow tables. Call `.to_pylist()` for Python dictionaries.

```python
from naampata import Population

bihar = Population("bihar_counts")
bihar.levels("roll")  # ('state', 'district', 'block')
bihar.areas("mahadalit", "block", district="araria").to_pylist()
```

Use `areas()` to find a source’s geographic keys and totals. Araria has nine block keys in each source. For Narpatganj, the enumeration uses `narpatganj` and the roll uses `नरपतगंज`.

## Count electors with a surname

```python
electors = bihar.surnames("roll", "district", roman="ram", district="araria")
electors.select(["surname", "records", "area_total", "pct_of_area"]).to_pylist()
```

| Indexed surname | Elector records | All Araria elector records | Share of district |
| --- | ---: | ---: | ---: |
| राम | 23,833 | 1,809,470 | 1.32% |

Use `surname="राम"` to request that exact spelling. A `roman=` search can match several indexed spellings and returns each separately. To see household surname counts, use `"mahadalit"` as the source.

## See the recorded jatis for that surname

```python
households = bihar.jatis("ram", "block", district="araria", block="narpatganj")
households.select(
    ["jati_label", "jati_households", "surname_households", "pct_of_surname"]
).to_pylist()
```

| Recorded jati | Households | All Ram households in the block | Share of Ram households |
| --- | ---: | ---: | ---: |
| Chamar | 1,506 | 1,521 | 99.01% |
| Musahar | 10 | 1,521 | 0.66% |

`jati_households` counts the households in one jati row. `surname_households` is the denominator shared by all rows for the surname and area. The displayed rows account for 1,516 households. The other five remain in the denominator. An empty result can mean the cell was withheld, the spelling had no match, or the source lacked coverage there.

For the district, call `bihar.jatis("ram", "district", district="araria")`. For Bihar, call `bihar.jatis("ram")`. Each call reads the requested geographic level.

## Estimate a covered jati’s share among adults

```python
rows = bihar.estimate_jatis("ram", "district", district="araria")
rows.select(
    [
        "jati_label",
        "jati_members",
        "estimated_adults",
        "matched_electors",
        "estimated_share",
        "status",
    ]
).to_pylist()
```

| Ram households recorded as Chamar | Reported members | Estimated adults | Matched Ram electors | Estimated share |
| --- | ---: | ---: | ---: | ---: |
| Bihar | 2,708,280 | 1,473,304.32 | 2,632,713 | 55.96% |
| Araria district | 21,493 | 11,692.19 | 23,833 | 49.06% |
| Narpatganj block, Araria | 6,756 | 3,675.26 | 5,181 | 70.94% |

With `status="estimated"`, `estimated_share` divides modeled adults by matched electors. A null share has one of three reasons. `unmatched_block` means no unique exact crosswalk match, `no_published_roll_match` means no eligible surname denominator, and `adults_exceed_electors` means all covered jatis together imply more adults than matched electors. Filtering to a jati after the lookup preserves this group check. An empty table means there are no displayed household jati cells for that query.

```sh
naampata estimate-jatis ram bihar_counts --district araria --block narpatganj
```

## Inspect spelling variants

Use `bihar.spellings("chaudhary")` for observed spellings, source counts, and review decisions. Use `bihar.candidates("chaudhary")` to inspect suggested matches. To count an accepted spelling family, call `bihar.surnames("roll", surname="chaudhary", grouped=True)`. Only reviewed aliases enter that count.

## Run the same block lookup from the shell

```sh
naampata jatis ram bihar_counts --district araria --block narpatganj
```
