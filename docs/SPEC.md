# facadewatch: what it must do

**User:** a masonry contractor or building manager choosing which repaired facades to look at before the next inspection.

**Core idea:** among buildings filed unsafe and then repaired, rank the ones likely to be filed unsafe again in the next cycle.

## Criteria

1. Only buildings whose unsafe status was cleared count. Ones never repaired are left out, because they are nearly always unsafe again.
2. The outcome is the first real report in the next cycle. Rows the city creates for missing reports are never an outcome.
3. Nothing filed after that report is used as an input.
4. The model is fitted on earlier cycles and tested on a later one, against a rule that uses only how the repair ended. Results are reported whichever wins.
5. `rank` reads the city's files as they are, and explains bad files and cycles it can't rank.
6. The demo runs offline, writes one self-contained page, and labels what is recorded and what is made up.

## Out of scope

Where on the wall the fault is, repair costs, missed filings, and whether a wall is safe.
