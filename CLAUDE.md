# CLAUDE.md

Context for AI coding agents and new colleagues working in this repository.

## What this repository is

`polio_contracts` declares the structure of every table and file the polio pipelines publish on
OpenHEXA (workspace `polio-8e2250`): columns in order, kind of values, nullability, key. The
pipelines validate their output against these contracts right before writing. Power BI
dashboards read the tables, so a contract is the agreement with the dashboards.

It is one of three repositories of the Polio Refurbishing project:

| Repository | Holds |
| --- | --- |
| `polio_utils` | Shared helpers (IASO client, pagination...). No business logic. |
| `polio_contracts` (this one) | Schema contracts of the published tables. |
| `polio_pipelines` | The pipelines, rebuilt one by one on top of the two libraries. |

The legacy pipelines live in `iaso-pipelines`; the first version of every contract is copied from
what they write today. Conventions come from `polio_iaso_pipelines_example` (BLSQ).

## Layout

| Path | What it holds |
| --- | --- |
| `polio_contracts/schema.py` | How a contract is declared on top of pandera: `text`, `date`, `integer`, `decimal`, `flag`, `flag_as_text`, `passthrough`, `table`. |
| `polio_contracts/<group>.py` | One module per group of tables, e.g. `campaigns.py`. Each contract is a pandera `DataFrameSchema`. |
| `tests/test_schema.py` | Tests of the building blocks (missing values, strictness, keys), on a small fake contract. |
| `tests/test_<group>.py` | Tests of one module's contracts. |

## Domain vocabulary

- **Campaign**: a vaccination campaign, `id` (UUID) and `obr_name`. Same concept appears as
  `campaign_id` and `epid` (legacy: holds the campaign id in `campaigns_one_row_per_round`).
- **Round**: one pass of a campaign; `round_id` (IASO id) and `round_number` / `roundNumber`.
- **Scope**: org units a round covers, per vaccine (`scopes_districts`).
- **Country**: `country` is an org unit id in `campaigns` but a name in
  `campaigns_one_row_per_round`. Do not "fix" it without changing the readers.

## Commands

```bash
pip install -e .
pip install --group dev
ruff check polio_contracts tests
ruff format polio_contracts tests
pytest tests -q
```

## Code style

- Python 3.11+, line length 120, ruff rules as in `pyproject.toml`.
- Docstrings: Google style (`Args:`, `Returns:`, `Raises:`).
- Every column has a one-line `description` written for someone who never opened the pipeline.
- Declare columns with the building blocks of `schema.py`, not with `pa.Column` directly, so every
  contract handles missing values the same way.

## Conventions an agent must follow here

1. **Column names are an external interface.** Never rename, reorder, retype or remove a column of
   an existing contract unless the task explicitly asks for it. Odd names (`roundNumber`,
   `last_preparedness.district_score`, `*_WFEDITABLE`) are read as-is by dashboards.
2. **A new contract copies today's output first.** Describe what the running pipeline writes, then
   negotiate changes in separate pull requests.
3. **Be honest about kinds.** Use `passthrough` when the type has not been checked against real
   data: a wrong kind makes a production run fail.
4. **Only declare a primary key you are sure of.** A duplicated key fails the run.
5. **No pipeline logic here.** Contracts describe data; they do not compute it.
6. **One branch per change**, merged through a pull request. Never commit to `main`.

## Out of scope for an agent

Do not push, open pull requests or change `.github/` unless asked. Never put real data or secrets
in tests or fixtures.
