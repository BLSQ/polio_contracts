"""Tests of the campaign contracts.

They check that the contracts are well formed and that they pin the legacy column names the
dashboards and downstream pipelines read. The second part is the one that matters: a "cleanup"
that renames ``roundNumber`` or ``epid`` must fail here before it fails in Power BI.
"""

import pandas as pd
import pandera.pandas as pa
import pytest
from pandera.errors import SchemaErrors

from polio_contracts.campaigns import (
    CAMPAIGNS,
    CAMPAIGNS_CONTRACTS,
    CAMPAIGNS_ONE_ROW_PER_ROUND,
    ROUNDS,
    SCOPES_DISTRICTS,
)


@pytest.mark.parametrize("contract", list(CAMPAIGNS_CONTRACTS.values()), ids=list(CAMPAIGNS_CONTRACTS))
def test_every_campaign_contract_is_well_formed(contract: pa.DataFrameSchema) -> None:
    """Every contract is strict and ordered, keys its own columns, and documents every column.

    Args:
        contract: One of the outputs of the campaign_extract_campaigns pipeline.
    """
    assert contract.strict is True, f"{contract.name} accepts extra columns"
    assert contract.ordered, f"{contract.name} does not check the column order"
    assert set(contract.unique or []) <= set(contract.columns), f"{contract.name} has a key outside its columns"
    assert all(column.description for column in contract.columns.values()), f"{contract.name} has undocumented columns"


def test_the_table_names_are_the_ones_the_dashboards_read() -> None:
    """The contracts name the existing tables and file, not new ones."""
    assert set(CAMPAIGNS_CONTRACTS) == {"campaigns", "rounds", "scopes_districts", "campaigns_one_row_per_round"}


def test_the_campaigns_table_keeps_its_45_columns_in_order() -> None:
    """The campaigns table is written with today's columns, first and last ones included."""
    columns = list(CAMPAIGNS.columns)

    assert len(columns) == 45
    assert columns[:3] == ["id", "obr_name", "country"]
    assert columns[-1] == "detection_first_draft_submitted_at"
    assert "last_preparedness.district_score" in columns


def test_the_rounds_and_scopes_tables_keep_their_columns() -> None:
    """The rounds and scopes_districts tables keep the column names their readers query."""
    assert len(ROUNDS.columns) == 29
    assert list(ROUNDS.columns)[:4] == ["campaign_id", "obr_name", "round_id", "round_number"]
    assert list(SCOPES_DISTRICTS.columns) == [
        "campaign_id",
        "obr_name",
        "round_id",
        "round_number",
        "started_at",
        "vaccine",
        "district_id",
    ]


def test_the_one_row_per_round_file_keeps_its_legacy_names() -> None:
    """The CSV keeps ``obr``, ``epid`` and ``roundNumber``: Polio Orchestration and others read them."""
    assert list(CAMPAIGNS_ONE_ROW_PER_ROUND.columns) == [
        "country",
        "country_id",
        "obr",
        "epid",
        "roundNumber",
        "started_at",
        "ended_at",
        "lqas_score",
        "vaccine",
        "preparedness_url",
        "scope",
        "on_hold",
    ]


def test_a_scope_row_as_the_pipeline_builds_it_matches_its_contract() -> None:
    """A row built like the pipeline builds it passes, ISO dates as strings included."""
    row = pd.DataFrame(
        [
            {
                "campaign_id": "6f1c1b7e-0000-0000-0000-000000000001",
                "obr_name": "NIE-2024-01-01_nOPV",
                "round_id": 101,
                "round_number": 1,
                "started_at": "2024-05-20",
                "vaccine": "nOPV2",
                "district_id": 42,
            },
        ],
    )

    validated = SCOPES_DISTRICTS.validate(row, lazy=True)

    assert validated.loc[0, "started_at"] == "2024-05-20"


def test_a_round_without_number_breaks_the_rounds_contract() -> None:
    """The pipeline drops rounds without a number; the contract catches one that slips through."""
    rounds = pd.DataFrame([{"campaign_id": "c1", "round_id": 1, "round_number": None}]).reindex(
        columns=list(ROUNDS.columns),
    )

    with pytest.raises(SchemaErrors, match="round_number"):
        ROUNDS.validate(rounds, lazy=True)


def test_round_numbers_are_written_as_whole_numbers() -> None:
    """Round numbers that pandas made floats (1.0) come back as whole numbers, empty columns included."""
    rows = pd.DataFrame(
        [{"roundNumber": 1, "epid": "c1", "on_hold": False}, {"roundNumber": None, "epid": "c1", "on_hold": None}],
    ).reindex(columns=list(CAMPAIGNS_ONE_ROW_PER_ROUND.columns))
    assert rows["roundNumber"].dtype == "float64"

    validated = CAMPAIGNS_ONE_ROW_PER_ROUND.validate(rows, lazy=True)

    assert validated.to_csv(index=False).splitlines()[1] == ",,,c1,1,,,,,,,False"
