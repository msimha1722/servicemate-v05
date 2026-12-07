# ServiceMate: team status and open work

Group 112, variant V05: Office facilities desk, "Changing rules" challenge.
Submission deadline: 11 December 2026.

## Built so far

The core system for Tasks 1 to 6 was built by 2025AA05213 with AI assistance (Claude Code), which the report must disclose. The commit history shows who wrote what. The contribution matrix in the report must match it: record only work a member really did.

## Open work for members

Pick one or more, tell the group, and do it on your own branch from your own GitHub account.

| Item | Task | Where |
|---|---|---|
| Score a sample of replies for quality: define criteria, scale and sample size, then summarise | 7(a) | new `eval/` script and `docs/` |
| Compare model-based preference extraction with the current patterns | 4(c) | `memory/extract.py` |
| Add Ollama's JSON-schema output as a third prompting approach | 2(b) | `llm/`, `prompting/` |
| Extend the invented-value check to dates and times, and measure false alarms | 2(c) | `prompting/checks.py` |
| Write harder test cases and analyse the failures | 7(b) | `eval/cases/` |
| Add a second date-based rule, such as an advance-booking window | 6 | `rules/` |

| Member | Name / BITS ID | Item taken |
|---|---|---|
| 1 (lead) | 2025AA05213 | core system, lab runs, report |
| 2 | _fill in_ | |
| 3 | _fill in_ | |
| 4 | _fill in_ | |

## Dates

- **Thursday 10 December, noon:** code changes merged. Final lab runs follow, so later changes would make the report numbers wrong.
- **Friday 11 December:** video link, `assignment-1` tag, ZIP upload.

## Rules for everyone

- Run `python -m unittest discover -s tests -t .` before pushing.
- Open a pull request and review one other member's work.
- Report numbers only from the log. Never edit a log.
- You must be able to explain and run your own part in the video, and show your commits.
- Use synthetic data only. Do not commit keys.
