# polio_contracts

Schema contracts of the tables and files published by the polio pipelines running on OpenHEXA
(workspace `polio-8e2250`).

A contract is the written, executable description of a table: its columns in order, the kind of
values they hold, which may be empty, and what identifies a row. Pipelines check their output
against it right before writing, so a renamed or missing column fails the run instead of breaking
a Power BI dashboard.

Part of the Polio Refurbishing project, with
[polio_utils](https://github.com/BLSQ/polio_utils) and
[polio_pipelines](https://github.com/BLSQ/polio_pipelines).

## Contents

Every contract is a [pandera](https://pandera.readthedocs.io) `DataFrameSchema`.

| Module | Contracts | Written by |
| --- | --- | --- |
| `polio_contracts.schema` | The building blocks every contract is declared with: `text`, `date`, `integer`, `decimal`, `flag`, `flag_as_text`, `passthrough` and `table` | - |
| `polio_contracts.campaigns` | `CAMPAIGNS`, `ROUNDS`, `SCOPES_DISTRICTS`, `CAMPAIGNS_ONE_ROW_PER_ROUND` | `campaign_extract_campaigns` |
| `polio_contracts.vaccine_management` | `SHIPMENT_STATUS`, `VACCINE_SUPPLY`, `MONTHLY_STOCK_REPORT` | `vaccine_management_build_supply_and_stock` |

```python
from polio_contracts.campaigns import ROUNDS

rounds = ROUNDS.validate(rounds, lazy=True)  # raises SchemaErrors listing every problem
rounds.to_sql(ROUNDS.name, con=connection, if_exists="append", index=False)
```

- `validate(df, lazy=True)` checks and raises: missing, extra or misplaced columns, missing values
  in required columns, wrong kinds of values, duplicated keys. `lazy=True` lists every problem at
  once instead of stopping at the first one.
- **Write what `validate` returns.** Whole numbers and true / false columns are converted to the
  pandas types that allow missing values (`Int64`, `boolean`), so `1` stays `1` instead of
  becoming `1.0` when another value is missing. The frame you passed in is not changed.
- `list(ROUNDS.columns)` gives the columns in write order: build frames with it, never with a
  hand-written list.

## Rules

- **Today's names are kept.** The first version of each contract copies what the running
  pipeline writes, including names that disagree between tables (`obr` / `obr_name`,
  `roundNumber` / `round_number`). Renaming is a change to every reader and is decided on its own.
- **Changing a contract changes a dashboard.** Adding, renaming or retyping a column is done in
  the same pull request as the pipeline change, and lists the dashboards that read the table.

## Using it in a pipeline

Add this line to the pipeline's `requirements.txt` (without `pip install`); OpenHEXA installs it
at run time:

```
polio_contracts @ git+https://github.com/BLSQ/polio_contracts.git
```

## Development

```bash
pip install -e .
pip install --group dev     # pytest and ruff (needs pip >= 25.1)
ruff check polio_contracts tests
ruff format --check polio_contracts tests
pytest tests -q
```

CI runs the same three checks on every push and pull request, and fails when any of them fails.
Every change is made on its own branch and merged through a pull request.
