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

For the district, call `bihar.jatis("ram", "district", district="araria")`. For Bihar, call `bihar.jatis("ram")`. Each call reads the requested geographic level. The electoral and household results are the inputs for estimating adult jati probabilities. The reader currently returns observed counts and shares.

## Inspect spelling variants

Use `bihar.spellings("chaudhary")` for observed spellings, source counts, and review decisions. Use `bihar.candidates("chaudhary")` to inspect suggested matches. To count an accepted spelling family, call `bihar.surnames("roll", surname="chaudhary", grouped=True)`. Only reviewed aliases enter that count.

## Run the same block lookup from the shell

```sh
naampata jatis ram bihar_counts --district araria --block narpatganj
```
