"""Tests of the campaign contracts.

They check that the contracts are well formed and that they pin the legacy column names the
dashboards and downstream pipelines read. The second part is the one that matters: a "cleanup"
that renames ``roundNumber`` or ``epid`` must fail here before it fails in Power BI.
"""

import pandas as pd
import pytest

from polio_contracts.base import DataFrameContract
from polio_contracts.campaigns import (
    CAMPAIGNS,
    CAMPAIGNS_CONTRACTS,
    CAMPAIGNS_ONE_ROW_PER_ROUND,
    ROUNDS,
    SCOPES_DISTRICTS,
)


@pytest.mark.parametrize("contract", list(CAMPAIGNS_CONTRACTS.values()), ids=list(CAMPAIGNS_CONTRACTS))
def test_every_campaign_contract_is_well_formed(contract: DataFrameContract) -> None:
    """No contract declares a column twice, a key outside its columns, or an undocumented column.

    Args:
        contract: One of the outputs of the campaign_extract_campaigns pipeline.
    """
    names = contract.column_names

    assert len(names) == len(set(names)), f"{contract.name} declares a column twice"
    assert set(contract.primary_key) <= set(names), f"{contract.name} has a key outside its columns"
    assert all(column.description for column in contract.columns), f"{contract.name} has undocumented columns"


def test_the_table_names_are_the_ones_the_dashboards_read() -> None:
    """The contracts name the existing tables and file, not new ones."""
    assert set(CAMPAIGNS_CONTRACTS) == {"campaigns", "rounds", "scopes_districts", "campaigns_one_row_per_round"}


def test_the_campaigns_table_keeps_its_45_columns_in_order() -> None:
    """The campaigns table is written with today's columns, first and last ones included."""
    assert len(CAMPAIGNS.column_names) == 45
    assert CAMPAIGNS.column_names[:3] == ["id", "obr_name", "country"]
    assert CAMPAIGNS.column_names[-1] == "detection_first_draft_submitted_at"
    assert "last_preparedness.district_score" in CAMPAIGNS.column_names


def test_the_rounds_and_scopes_tables_keep_their_columns() -> None:
    """The rounds and scopes_districts tables keep the column names their readers query."""
    assert len(ROUNDS.column_names) == 29
    assert ROUNDS.column_names[:4] == ["campaign_id", "obr_name", "round_id", "round_number"]
    assert SCOPES_DISTRICTS.column_names == [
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
    assert CAMPAIGNS_ONE_ROW_PER_ROUND.column_names == [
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
            }
        ]
    )

    assert SCOPES_DISTRICTS.errors(row) == []


def test_a_round_without_number_breaks_the_rounds_contract() -> None:
    """The pipeline drops rounds without a number; the contract catches one that slips through."""
    rounds = ROUNDS.conform(pd.DataFrame([{"campaign_id": "c1", "round_id": 1, "round_number": None}]))

    assert any("round_number" in problem for problem in ROUNDS.errors(rounds))
