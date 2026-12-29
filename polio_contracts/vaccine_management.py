"""Schema contracts for the vaccine management tables: shipments, supply and monthly stock.

=========================  ==========================================================
Table                      One row per
=========================  ==========================================================
``shipment_status``        Vaccine request form (VRF) line and Form A
``vaccine_supply``         VRF line, pre-alert and Form A
``monthly_stock_report``   Country and vaccine type
=========================  ==========================================================

Dates are python ``datetime.date`` values, stored by the database as ``DATE``.
"""

import pandera.pandas as pa

from polio_contracts.schema import date, decimal, flag, flag_as_text, integer, table, text

# No primary key: a VRF line is repeated once per matching Form A.
# Types follow the existing database table: the four campaign / round flags are TEXT ('true' / 'false')
# and several counts are DOUBLE PRECISION, so recreating the table does not change what Power BI reads.
SHIPMENT_STATUS = table(
    name="shipment_status",
    columns={
        # --- VaccineRequestForms ------------------------------------------------------------------
        "id": integer("IASO id of the vaccine request form (VRF).", nullable=False),
        "obr_name": text("OBR name of the campaign, suffixed ' (On Hold)' when the campaign or the round is on hold."),
        "vaccine_type": text("Vaccine requested, e.g. 'nOPV2', 'bOPV'."),
        "rounds": integer("IASO id of the round this VRF line is for, joins rounds.round_id."),
        "country_id": integer("IASO org unit id of the country."),
        "target_population": decimal("Target population declared on the VRF."),
        "stock_in_hand": decimal("Stock in hand declared on the VRF."),
        "quantities_ordered_in_doses": integer("Doses ordered on the VRF."),
        "quantities_approved_by_orpg_in_doses": decimal("Doses approved by the ORPG."),
        "vrf_type": text("Type of the VRF, as IASO returns it."),
        "date_vrf_signature": date("Date the VRF was signed."),
        "date_vrf_reception": date("Date the VRF was received."),
        "date_rrt_orpg_approval": date("Date the RRT / ORPG approved the VRF."),
        # --- rounds -------------------------------------------------------------------------------
        "round_number": decimal("Round number within the campaign (1, 2...)."),
        "started_at": date("Start of the round."),
        "ended_at": date("End of the round."),
        "round_on_hold": flag_as_text("'true' when the round is on hold, 'false' otherwise."),
        # --- outgoing stock movements (Form A) ----------------------------------------------------
        "form_a_temp_status": text("Status of the Form A as IASO returns it, e.g. 'temporary'."),
        "form_a_reception_date": date("Date the Form A was received."),
        # --- pre-alerts ---------------------------------------------------------------------------
        "doses_shipped": decimal("Doses shipped, summed over the VRF's pre-alerts."),
        "estimated_arrival_time": date("Latest estimated arrival date among the VRF's pre-alerts."),
        # --- org_units_countries ------------------------------------------------------------------
        "country": text("Name of the country, as written in org_units_countries (ESARO / WCARO only)."),
        "country_block": text("Country block: 'ESARO' or 'WCARO'; empty for other countries."),
        # --- arrival reports ----------------------------------------------------------------------
        "doses_received": decimal("Doses received, summed over the VRF's arrival reports."),
        # --- vaccine stock ------------------------------------------------------------------------
        "stock_of_unusable_vials": decimal("Unusable vials in the country stock of this vaccine."),
        # --- campaigns ----------------------------------------------------------------------------
        "on_hold": flag_as_text("'true' when the campaign is on hold, 'false' otherwise."),
        "is_preventive": flag_as_text("'true' for a preventive campaign, 'false' otherwise."),
        "is_planned": flag_as_text("'true' when the campaign is planned, not confirmed; 'false' otherwise."),
        # --- derived ------------------------------------------------------------------------------
        "campaign_status": text("'Preventive', 'On Hold', 'Planned' or 'Regular', in that priority.", nullable=False),
        "form_a": text("Form A status: 'Overdue', 'Temporary', 'Delivered' or 'N/A'.", nullable=False),
        "form_a_order": integer("Sort key of form_a: Overdue 1, Temporary 2, Delivered 3, N/A 4.", nullable=False),
        "max_round": date("Latest round start for this country and vaccine."),
        "destruction_report": text(
            "Destruction report status of the latest round: 'Overdue', 'Delivered' or '-' "
            "('-' for bOPV and older rounds); empty when the stock is unknown.",
        ),
        "destruction_report_order": integer(
            "Sort key of destruction_report: Overdue 1, Delivered 2, other 3.",
            nullable=False,
        ),
    },
)

# No primary key: a VRF line is repeated once per pre-alert and per matching Form A.
VACCINE_SUPPLY = table(
    name="vaccine_supply",
    columns={
        # --- VaccineRequestForms ------------------------------------------------------------------
        "id": integer("IASO id of the vaccine request form (VRF).", nullable=False),
        "obr_name": text("OBR name of the campaign, suffixed ' (On Hold)' when the campaign or the round is on hold."),
        "vaccine_type": text("Vaccine requested, e.g. 'nOPV2', 'bOPV'."),
        "vrf_type": text("Type of the VRF, as IASO returns it."),
        "target_population": integer("Target population declared on the VRF."),
        "stock_in_hand": decimal("Stock in hand declared on the VRF."),
        "quantities_ordered_in_doses": integer("Doses ordered on the VRF."),
        "quantities_approved_by_orpg_in_doses": decimal("Doses approved by the ORPG."),
        "date_vrf_signature": date("Date the VRF was signed."),
        "date_vrf_reception": date("Date the VRF was received."),
        "date_vrf_submission_to_orpg": date("Date the VRF was submitted to the ORPG."),
        "date_rrt_orpg_approval": date("Date the RRT / ORPG approved the VRF."),
        "destruction_report_reception_date": date("Date the destruction report was received."),
        # --- rounds -------------------------------------------------------------------------------
        "round_id": decimal("IASO id of the round, joins rounds.round_id."),
        "round_number": decimal("Round number within the campaign (1, 2...)."),
        "started_at": date("Start of the round."),
        "ended_at": date("End of the round."),
        "round_on_hold": flag("True when the round is on hold."),
        # --- org_units_countries ------------------------------------------------------------------
        "country": text("Name of the country, Title Case (ESARO / WCARO only)."),
        "country_block": text("Country block, upper case: 'ESARO' or 'WCARO'; empty for other countries."),
        # --- campaigns (inner join: VRFs without a known campaign are dropped) --------------------
        "on_hold": flag("True when the campaign is on hold."),
        "is_preventive": flag("True for a preventive campaign."),
        "is_planned": flag("True when the campaign is planned, not confirmed."),
        # --- pre-alerts (one row per pre-alert) ---------------------------------------------------
        "po_number": text("Purchase order number of the pre-alert."),
        "date_pre_alert_reception": date("Date the pre-alert was received."),
        "estimated_arrival_time": date("Estimated arrival date of the shipment."),
        "doses_shipped": decimal("Doses shipped under this pre-alert."),
        # --- arrival reports (matched on VRF and PO number) ---------------------------------------
        "arrival_report_date": date("Date the shipment arrived."),
        "doses_received": decimal("Doses received under this PO number."),
        # --- vaccine stock ------------------------------------------------------------------------
        "stock_of_unusable_vials": integer("Unusable vials in the country stock of this vaccine."),
        "stock_of_earmarked_doses": integer("Earmarked doses in the country stock of this vaccine."),
        # --- outgoing stock movements (Form A) ----------------------------------------------------
        "form_a_reception_date": date("Date the Form A was received."),
        "form_a_temp_status": text("Status of the Form A as IASO returns it, e.g. 'temporary'."),
        # --- derived ------------------------------------------------------------------------------
        "country_vaccine": text(
            "country + vaccine_type with no separator, e.g. 'NigerianOPV2': key to the earmarked table.",
            nullable=False,
        ),
        "latest_round_end_date": date("Latest round end of the VRF."),
        "campaign_status": text("'Preventive', 'On Hold', 'Planned' or 'Regular', in that priority.", nullable=False),
        "form_a_status": text("Form A status: 'Overdue', 'Temporary', 'Delivered' or 'N/A'.", nullable=False),
        "form_a_order": integer(
            "Sort key of form_a_status: Overdue 1, Temporary 2, Delivered 3, N/A 4.",
            nullable=False,
        ),
        "destruction_report_status": text(
            "Destruction report status of the latest round: 'Overdue', 'Delivered' or '-' "
            "('-' for bOPV and older rounds); empty when the stock is unknown.",
        ),
        "destruction_report_order": integer(
            "Sort key of destruction_report_status: Overdue 1, Delivered 2, other 3.",
            nullable=False,
        ),
    },
)

# No primary key declared: one row per (country_name, vaccine_type) is expected, but two IASO stocks
# or two countries with the same title-cased name would repeat it, and a duplicated key fails the run.
MONTHLY_STOCK_REPORT = table(
    name="monthly_stock_report",
    columns={
        "country_name": text("Name of the country, Title Case (ESARO / WCARO only).", nullable=False),
        "country_block": text("Country block: 'ESARO' or 'WCARO'.", nullable=False),
        "vaccine_type": text("Vaccine of the stock, e.g. 'nOPV2', 'bOPV'."),
        "stock_of_usable_doses": integer("Usable doses in stock."),
        "stock_of_usable_vials": integer("Usable vials in stock."),
        "stock_of_unusable_vials": decimal("Unusable vials in stock."),
        "stock_of_unusable_doses": decimal("Unusable doses in stock."),
        "stock_of_earmarked_vials": decimal("Earmarked vials in stock."),
        "unusable_vials_destroyed_cy": decimal(
            "Unusable vials destroyed during the current (UTC) year, from destruction reports; 0 when none.",
        ),
        "latest_form_a_reception_date": date("Latest Form A received before the run date."),
        "latest_destruction_report_date": date("Latest destruction report before the run date."),
        "next_campaign_obr_name": text(
            "OBR name(s) of the next campaign(s) for this country and vaccine, joined with ' / ', "
            "each suffixed ' (On Hold)' when the campaign or the round is on hold; empty when none is planned.",
        ),
        "expected_consumption_doses": decimal(
            "Doses ordered for the next campaign(s) of this country and vaccine; empty when none is planned.",
        ),
    },
)

#: Every vaccine management table, by name.
VACCINE_MANAGEMENT_CONTRACTS: dict[str, pa.DataFrameSchema] = {
    contract.name: contract for contract in (SHIPMENT_STATUS, VACCINE_SUPPLY, MONTHLY_STOCK_REPORT)
}
