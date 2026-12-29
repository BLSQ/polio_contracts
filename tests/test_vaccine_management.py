"""Tests of the vaccine management contracts.

They check that the contracts are well formed and that they pin the column names the vaccine
dashboards read today. A "cleanup" that aligns ``form_a`` and ``form_a_status`` must fail here
before it fails in Power BI.
"""

import datetime

import pandas as pd
import pandera.pandas as pa
import pytest
from pandera.errors import SchemaErrors

from polio_contracts.vaccine_management import (
    MONTHLY_STOCK_REPORT,
    SHIPMENT_STATUS,
    VACCINE_MANAGEMENT_CONTRACTS,
    VACCINE_SUPPLY,
)


@pytest.mark.parametrize(
    "contract",
    list(VACCINE_MANAGEMENT_CONTRACTS.values()),
    ids=list(VACCINE_MANAGEMENT_CONTRACTS),
)
def test_every_vaccine_management_contract_is_well_formed(contract: pa.DataFrameSchema) -> None:
    """Every contract is strict and ordered, keys its own columns, and documents every column.

    Args:
        contract: One of the vaccine management tables.
    """
    assert contract.strict is True, f"{contract.name} accepts extra columns"
    assert contract.ordered, f"{contract.name} does not check the column order"
    assert set(contract.unique or []) <= set(contract.columns), f"{contract.name} has a key outside its columns"
    assert all(column.description for column in contract.columns.values()), f"{contract.name} has undocumented columns"


def test_the_table_names_are_the_ones_the_dashboards_read() -> None:
    """The contracts name the existing tables, not new ones."""
    assert set(VACCINE_MANAGEMENT_CONTRACTS) == {"shipment_status", "vaccine_supply", "monthly_stock_report"}


def test_the_shipment_status_table_keeps_its_34_columns_in_order() -> None:
    """shipment_status is written with today's columns, legacy Form A and destruction names included."""
    assert list(SHIPMENT_STATUS.columns) == [
        "id",
        "obr_name",
        "vaccine_type",
        "rounds",
        "country_id",
        "target_population",
        "stock_in_hand",
        "quantities_ordered_in_doses",
        "quantities_approved_by_orpg_in_doses",
        "vrf_type",
        "date_vrf_signature",
        "date_vrf_reception",
        "date_rrt_orpg_approval",
        "round_number",
        "started_at",
        "ended_at",
        "round_on_hold",
        "form_a_temp_status",
        "form_a_reception_date",
        "doses_shipped",
        "estimated_arrival_time",
        "country",
        "country_block",
        "doses_received",
        "stock_of_unusable_vials",
        "on_hold",
        "is_preventive",
        "is_planned",
        "campaign_status",
        "form_a",
        "form_a_order",
        "max_round",
        "destruction_report",
        "destruction_report_order",
    ]


def test_the_vaccine_supply_table_keeps_its_40_columns_in_order() -> None:
    """vaccine_supply is written with the legacy pipeline's FINAL_COLUMNS, in that order."""
    assert list(VACCINE_SUPPLY.columns) == [
        "id",
        "obr_name",
        "vaccine_type",
        "vrf_type",
        "target_population",
        "stock_in_hand",
        "quantities_ordered_in_doses",
        "quantities_approved_by_orpg_in_doses",
        "date_vrf_signature",
        "date_vrf_reception",
        "date_vrf_submission_to_orpg",
        "date_rrt_orpg_approval",
        "destruction_report_reception_date",
        "round_id",
        "round_number",
        "started_at",
        "ended_at",
        "round_on_hold",
        "country",
        "country_block",
        "on_hold",
        "is_preventive",
        "is_planned",
        "po_number",
        "date_pre_alert_reception",
        "estimated_arrival_time",
        "doses_shipped",
        "arrival_report_date",
        "doses_received",
        "stock_of_unusable_vials",
        "stock_of_earmarked_doses",
        "form_a_reception_date",
        "form_a_temp_status",
        "country_vaccine",
        "latest_round_end_date",
        "campaign_status",
        "form_a_status",
        "form_a_order",
        "destruction_report_status",
        "destruction_report_order",
    ]


def test_the_monthly_stock_report_keeps_its_13_columns() -> None:
    """monthly_stock_report keeps the 13 columns the Monthly Stock dashboard reads."""
    assert list(MONTHLY_STOCK_REPORT.columns) == [
        "country_name",
        "country_block",
        "vaccine_type",
        "stock_of_usable_doses",
        "stock_of_usable_vials",
        "stock_of_unusable_vials",
        "stock_of_unusable_doses",
        "stock_of_earmarked_vials",
        "unusable_vials_destroyed_cy",
        "latest_form_a_reception_date",
        "latest_destruction_report_date",
        "next_campaign_obr_name",
        "expected_consumption_doses",
    ]


def test_a_stock_row_as_the_pipeline_builds_it_matches_its_contract() -> None:
    """A row built like the pipeline builds it passes, dates as python dates and a missing one included."""
    dates = pd.to_datetime(pd.Series(["2026-11-03", None])).dt.date
    row = pd.DataFrame(
        [
            {
                "country_name": "Niger",
                "country_block": "WCARO",
                "vaccine_type": "nOPV2",
                "stock_of_usable_doses": 5000,
                "stock_of_usable_vials": 100,
                "stock_of_unusable_vials": 3,
                "stock_of_unusable_doses": 150,
                "stock_of_earmarked_vials": 0,
                "unusable_vials_destroyed_cy": 0.0,
                "latest_form_a_reception_date": dates[0],
                "latest_destruction_report_date": dates[1],
                "next_campaign_obr_name": "NIE-2026-12-01_nOPV (On Hold)",
                "expected_consumption_doses": 120000.0,
            },
        ],
    )

    validated = MONTHLY_STOCK_REPORT.validate(row, lazy=True)

    assert validated.loc[0, "latest_form_a_reception_date"] == datetime.date(2026, 11, 3)


def test_a_date_left_as_text_breaks_the_contract() -> None:
    """A date the pipeline forgot to convert is reported instead of being written as text."""
    rows = pd.DataFrame(
        [{"country_name": "Niger", "country_block": "WCARO", "latest_form_a_reception_date": "2026-11-03"}]
    )

    with pytest.raises(SchemaErrors, match="is_date"):
        MONTHLY_STOCK_REPORT.validate(rows.reindex(columns=list(MONTHLY_STOCK_REPORT.columns)), lazy=True)


def test_sort_keys_are_written_as_whole_numbers() -> None:
    """The Form A and destruction report sort keys are whole numbers, never empty."""
    rows = pd.DataFrame([{"id": 1, "campaign_status": "Regular", "form_a": "N/A", "form_a_order": 4.0}]).reindex(
        columns=list(SHIPMENT_STATUS.columns),
    )

    with pytest.raises(SchemaErrors, match="destruction_report_order"):
        SHIPMENT_STATUS.validate(rows, lazy=True)

    validated = SHIPMENT_STATUS.validate(rows.assign(destruction_report_order=3), lazy=True)
    assert str(validated["form_a_order"].dtype) == "Int64"


def test_dose_and_vial_counts_are_whole_numbers() -> None:
    """Counts summed as floats are written as whole numbers; a fractional count is reported."""
    rows = pd.DataFrame(
        [{"country_name": "Niger", "country_block": "WCARO", "stock_of_usable_doses": 5000.0}],
    ).reindex(columns=list(MONTHLY_STOCK_REPORT.columns))

    validated = MONTHLY_STOCK_REPORT.validate(rows, lazy=True)
    assert str(validated["stock_of_usable_doses"].dtype) == "Int64"

    with pytest.raises(SchemaErrors, match="stock_of_usable_doses"):
        MONTHLY_STOCK_REPORT.validate(rows.assign(stock_of_usable_doses=12.5), lazy=True)


def test_shipment_status_flags_are_written_as_the_text_the_table_stores() -> None:
    """The four flags are written as 'true' / 'false', the text the existing shipment_status columns hold."""
    rows = pd.DataFrame(
        [
            {"id": 1, "campaign_status": "Regular", "form_a": "N/A", "form_a_order": 4, "destruction_report_order": 3},
            {"id": 2, "campaign_status": "On Hold", "form_a": "N/A", "form_a_order": 4, "destruction_report_order": 3},
        ],
    ).reindex(columns=list(SHIPMENT_STATUS.columns))
    rows["on_hold"] = pd.array([False, True], dtype="boolean")
    rows["round_on_hold"] = pd.array([None, True], dtype="boolean")

    validated = SHIPMENT_STATUS.validate(rows, lazy=True)

    assert validated["on_hold"].tolist() == ["false", "true"]
    assert pd.isna(validated.loc[0, "round_on_hold"])
    assert validated.loc[1, "round_on_hold"] == "true"

    with pytest.raises(SchemaErrors, match="on_hold"):
        SHIPMENT_STATUS.validate(rows.assign(on_hold="yes"), lazy=True)


def test_counts_stored_as_double_precision_are_written_as_decimals() -> None:
    """Counts the existing tables store as DOUBLE PRECISION are written as floats, not Int64."""
    rows = pd.DataFrame(
        [{"country_name": "Niger", "country_block": "WCARO", "stock_of_unusable_vials": 3}],
    ).reindex(columns=list(MONTHLY_STOCK_REPORT.columns))

    validated = MONTHLY_STOCK_REPORT.validate(rows, lazy=True)

    assert str(validated["stock_of_unusable_vials"].dtype) == "float64"
    assert str(validated["stock_of_usable_vials"].dtype) == "Int64"
