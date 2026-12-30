# facadewatch

New York City has the outer walls of its taller buildings inspected every five years, and some walls that were filed unsafe and repaired are filed unsafe again next time. facadewatch ranks repaired buildings by that risk, so a masonry contractor or building manager knows which ones to look at early.

![The demo page](demo/screenshot.png)

## Quick start

```sh
uv run facadewatch demo      # offline, writes demo/index.html
uv run pytest
```

To rank real buildings, download the two files described in [DATA_LICENSES.md](DATA_LICENSES.md), then:

```sh
uv run facadewatch rank --filings facades.csv --lots lots.csv --cycle 9 --top 20
```

This lists buildings repaired in cycle 9 that have not filed in cycle 10 yet, by the city's building number.

## How it works

1. A repaired building is one whose first filing in a cycle was unsafe and whose last filing before the next cycle's report was not.
2. That last filing is either "safe" or "safe with a repair and maintenance program" (SWARMP). The city's rule says "any condition that was reported as SWARMP in a previous report and that is not corrected at the time of the current inspection must be reported as an unsafe condition" ([1 RCNY 103-04](https://www.nyc.gov/assets/buildings/rules/1_RCNY_103-04.pdf), read 2026-12-31).
3. The outcome is the first report in the next cycle. "No Report Filed" rows, which the city creates itself, are never counted as an outcome.
4. Small boosted trees use how the repair ended, the status one cycle earlier, the time the repair took, the wall materials, and the building's age, floors, homes and borough. They are stored as JSON in [model.json](src/facadewatch/data/model.json), and scoring needs only the Python standard library.

No language model is used.

## Measured results

Fitted on 3,325 buildings repaired in cycles 6 and 7. Tested on 1,790 repaired in cycle 8 and filed again in cycle 9, of which 23.0% were unsafe again.

| | facadewatch | Simple rule | Gain, 95% interval |
|---|---|---|---|
| Ranking (AUC) | 0.684 | 0.638 | 0.011 to 0.083 |
| Unsafe again in the top fifth | 41.5% | 44.0% | -8.2 to 3.0 points |
| Brier error (lower is better) | 0.1676 | 0.1672 | -0.0042 to 0.0039 |

The simple rule uses only how the repair ended: 44.0% of the 418 buildings left on a repair programme were unsafe again, against 16.6% of the 1,372 filed safe. Intervals come from resampling whole tax lots.

- **The model orders the whole list better, but not the top of it.** For a short list, the simple rule does as well.
- **The percentages run low.** The model expected 19.2% and 23.0% happened. The highest group was given 33% and reached 41%.
- **Buildings never repaired are left out on purpose.** Of 549 whose last cycle 8 filing was still unsafe, 545 were filed unsafe again. Counting them would make any model look good.

The model type was chosen on cycle 6 repairs and cycle 7 outcomes. Before that choice, a few early models had also been scored on the test cycle, so the test is not perfectly blind.

## Limits

- Only buildings that filed again can be tested. Buildings with several reports in one cycle, or no proper building number, are left out.
- The filings don't say which part of the wall was unsafe, so the second filing may be about a different fault.
- Property details are today's, not those at the time of the repair.
- One city and one test period. Cycle 10 is still open, so it is not used.
- An unsafe filing records what an inspector reported. This tool can't tell whether a wall is safe. It is not legal or engineering advice.

## Data

DOB NOW: Safety Facades Compliance Filings and PLUTO, from NYC Open Data. No records are in this repo. See [DATA_LICENSES.md](DATA_LICENSES.md). The code is under the [MIT licence](LICENSE).
