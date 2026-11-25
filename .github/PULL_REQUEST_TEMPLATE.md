Explain what problem this PR is solving.

Related JIRA tickets: POLIO-XXX

## Self proofreading checklist

- [ ] `ruff check` and `ruff format --check` pass
- [ ] Every new or changed function has a test, or the PR says why not
- [ ] Docstrings follow the Google style (Args / Returns / Raises)
- [ ] Column names, order and types of existing tables are unchanged, or the change is agreed and listed below
- [ ] No secret, credential or real data in code, tests or fixtures
- [ ] CLAUDE.md and README.md are still true after this change

## Changes

Which files go together, and the reasoning behind the changes.

## Impact on the tables and dashboards

Which tables change, which pipelines write them and which dashboards read them.

## How to test

```bash
pip install -e .
pip install --group dev
ruff check polio_contracts tests
ruff format --check polio_contracts tests
pytest tests -q
```

## Notes

Known limits, trade-offs, follow-ups.
