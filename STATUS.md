# Status: done

- **Tests:** `uv run pytest` in a clean copy: `13 passed, 1 skipped, 8 warnings in 4.95s`. The skipped test repeats the published results from the city's files. With `FACADEWATCH_DATA` set it ran too: `14 passed, 9 warnings in 6.70s`. The warnings are a scikit-learn notice about a renamed setting and empty groups in the invented test data.
- **Demo:** `uv run facadewatch demo` (offline, under a second, writes `demo/index.html`). Looked at in desktop and phone widths.

| Criterion | Evidence |
|---|---|
| 1. Repaired buildings only | `test_only_repaired_buildings_with_a_next_report_count` |
| 2. First real report is the outcome | `test_rows_made_for_missing_reports_are_not_outcomes`, `test_the_outcome_is_the_first_report_not_the_later_repair` |
| 3. Nothing later is used | `test_nothing_filed_after_the_next_report_is_used` |
| 4. Later cycle held out, compared with a simple rule | `test_training_runs_and_keeps_the_last_cycle_apart`, `test_published_results_repeat_on_the_real_files`, `test_page_claims_match_the_results` |
| 5. Real files, clear errors | `test_rank_command`. Also ran on the real files for cycle 9 |
| 6. Offline, labelled demo | `test_demo_is_self_contained_and_labelled`, `test_no_building_records_are_shipped` |

## Known gaps

- The model does not beat the simple rule in the top fifth or on Brier error. Its proven gain is in ordering the whole list.
- A few early models were scored on the test cycle before the final choice was made on earlier cycles.
- The filings don't say which part of the wall was unsafe.
- One city, one test cycle.
