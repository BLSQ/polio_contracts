"""Schema contracts for the campaign data published from the IASO campaigns API.

These are the four outputs of the ``campaign_extract_campaigns`` pipeline. The column lists, and
their order, are the ones the published tables and file have, so the contracts describe them
without changing a single consumer.

They are the most read outputs of the workspace: ``campaigns`` and ``rounds`` feed 19 and 18 of the
20 Power BI dashboards, directly or through other pipelines. Treat any change here as a change to
those dashboards.

Conventions visible below:

* **Names are kept as they are today**, even where they disagree between tables (``obr_name`` /
  ``obr``, ``round_number`` / ``roundNumber``, ``country`` holding an id in one table and a name
  in another). Renaming one is a breaking change for its readers, not a cleanup.
* **Dates are text.** The pipelines write the ISO dates exactly as IASO returns them
  (``"2024-05-20"``); the database casts them on insert. They are therefore declared with
  :func:`~polio_contracts.schema.text`.
* **:func:`~polio_contracts.schema.passthrough` marks a value written as IASO returns it** whose
  type has not been pinned yet (lists of ids, decimals serialised as strings, nested objects).
"""

import pandera.pandas as pa

from polio_contracts.schema import decimal, flag, integer, passthrough, table, text

_ISO_DATE = "ISO date as returned by IASO (YYYY-MM-DD)"

CAMPAIGNS = table(
    name="campaigns",
    primary_key=("id",),
    columns={
        # --- identity -----------------------------------------------------------------------------
        "id": text("Campaign id (UUID).", nullable=False),
        "obr_name": text("OBR name of the campaign, e.g. 'NIE-2024-01-01_nOPV'."),
        "country": integer("IASO org unit id of the country (not its name)."),
        "top_level_org_unit_name": text("Name of the country."),
        "virus": text("Virus type, e.g. 'PV2'."),
        "campaign_types": passthrough("Ids of the campaign types (polio, measles...), as a list."),
        "cvdpv2_notified_at": text(f"Date the cVDPV2 was notified. {_ISO_DATE}."),
        "detection_status": text("Status of the detection step."),
        "epid": text("EPID number of the case that triggered the campaign."),
        "general_status": text("Overall status of the campaign."),
        # --- flags --------------------------------------------------------------------------------
        "is_preventive": flag("True for a preventive campaign."),
        "is_test": flag("True for a test campaign."),
        "on_hold": flag("True when the campaign is on hold."),
        "is_planned": flag("True when the campaign is planned, not confirmed."),
        # --- preparedness -------------------------------------------------------------------------
        "last_preparedness.district_score": decimal("Last district preparedness score."),
        "last_preparedness.national_score": decimal("Last national preparedness score."),
        "last_preparedness.regional_score": decimal("Last regional preparedness score."),
        # --- timeline -----------------------------------------------------------------------------
        "onset_at": text(f"Onset date of the case. {_ISO_DATE}."),
        "risk_assessment_first_draft_submitted_at": text(f"First risk assessment draft submitted. {_ISO_DATE}."),
        "risk_assessment_rrt_oprtt_approval_at": text(f"Risk assessment approved by RRT/ORPG. {_ISO_DATE}."),
        "risk_assessment_status": text("Status of the risk assessment."),
        "separate_scopes_per_round": flag("True when each round has its own scope instead of the campaign scope."),
        "unicef_disbursed_to_co_at": text(f"UNICEF funds sent to the country office. {_ISO_DATE}."),
        "unicef_disbursed_to_moh_at": text(f"UNICEF funds sent to the ministry. {_ISO_DATE}."),
        "vaccines": text("Vaccines of the campaign, comma separated."),
        # --- budget workflow ----------------------------------------------------------------------
        "budget_status": text("Current step of the budget workflow."),
        "submitted_to_rrt_at_WFEDITABLE": text(f"Budget submitted to RRT. {_ISO_DATE}."),
        "integrated_campaigns": passthrough("Campaigns integrated with this one, as a list."),
        "approved_at_WFEDITABLE": text(f"Budget approved. {_ISO_DATE}."),
        "submitted_for_approval_at_WFEDITABLE": text(f"Budget submitted for approval. {_ISO_DATE}."),
        "who_sent_budget_at_WFEDITABLE": text(f"WHO sent its budget. {_ISO_DATE}."),
        "unicef_sent_budget_at_WFEDITABLE": text(f"UNICEF sent its budget. {_ISO_DATE}."),
        "gpei_consolidated_budgets_at_WFEDITABLE": text(f"GPEI consolidated the budgets. {_ISO_DATE}."),
        "submitted_to_orpg_operations1_at_WFEDITABLE": text(f"Budget submitted to ORPG operations (1st). {_ISO_DATE}."),
        "submitted_to_orpg_operations2_at_WFEDITABLE": text(f"Budget submitted to ORPG operations (2nd). {_ISO_DATE}."),
        "approved_by_who_at_WFEDITABLE": text(f"Budget approved by WHO. {_ISO_DATE}."),
        "approved_by_unicef_at_WFEDITABLE": text(f"Budget approved by UNICEF. {_ISO_DATE}."),
        "submitted_to_orpg_wider_at_WFEDITABLE": text(f"Budget submitted to the wider ORPG. {_ISO_DATE}."),
        "who_disbursed_to_moh_at": text(f"WHO funds sent to the ministry. {_ISO_DATE}."),
        "who_disbursed_to_co_at": text(f"WHO funds sent to the country office. {_ISO_DATE}."),
        # --- other --------------------------------------------------------------------------------
        "gpei_coordinator": passthrough("GPEI coordinator of the campaign."),
        "verification_score": passthrough("Verification score."),
        "payment_mode": passthrough("How the campaign is paid."),
        "district_count": passthrough("Number of districts in scope."),
        "detection_first_draft_submitted_at": text(f"First detection draft submitted. {_ISO_DATE}."),
    },
)

ROUNDS = table(
    name="rounds",
    primary_key=("round_id",),
    columns={
        "campaign_id": text("Campaign id (UUID), joins campaigns.id.", nullable=False),
        "obr_name": text("OBR name of the campaign."),
        "round_id": integer("IASO id of the round.", nullable=False),
        "round_number": integer("Round number within the campaign (1, 2...).", nullable=False),
        "started_at": text(f"Start of the round. {_ISO_DATE}."),
        "ended_at": text(f"End of the round. {_ISO_DATE}."),
        "lqas_started_at": text(f"Start of the LQAS survey. {_ISO_DATE}."),
        "lqas_ended_at": text(f"End of the LQAS survey. {_ISO_DATE}."),
        "im_started_at": text(f"Start of the independent monitoring. {_ISO_DATE}."),
        "im_ended_at": text(f"End of the independent monitoring. {_ISO_DATE}."),
        "is_test": flag("True for a test round."),
        "is_planned": flag("True when the round is planned, not confirmed."),
        "on_hold": flag("True when the round is on hold."),
        "cost": passthrough("Cost of the round."),
        "cost_per_child": passthrough("Cost per child."),
        "doses_requested": passthrough("Doses requested for the round."),
        "im_percentage_children_missed_in_household": passthrough("IM: share of children missed, in household."),
        "last_preparedness": passthrough("Last preparedness scores of the round, as IASO returns them."),
        "lqas_district_failing": passthrough("Number of districts failing LQAS."),
        "lqas_district_passing": passthrough("Number of districts passing LQAS."),
        "lqas_districts_failing": passthrough("Districts failing LQAS, as IASO returns them."),
        "lqas_districts_passing": passthrough("Districts passing LQAS, as IASO returns them."),
        "target_population": passthrough("Target population of the round."),
        "vaccine_names": text("Vaccines of the round, comma separated."),
        "im_percentage_children_missed_out_household": passthrough("IM: share of children missed, out of household."),
        "im_percentage_children_missed_in_plus_out_household": passthrough(
            "IM: share of children missed, in and out of household."
        ),
        "date_signed_vrf_received": text(f"Signed vaccine request form received. {_ISO_DATE}."),
        "date_destruction": text(f"Vaccine destruction date. {_ISO_DATE}."),
        "forma_reception": text(f"Form A received. {_ISO_DATE}."),
    },
)

SCOPES_DISTRICTS = table(
    name="scopes_districts",
    # No primary key: a district listed twice for the same round and vaccine in IASO is written
    # twice today. Declaring (round_id, vaccine, district_id) as a key would make such a run fail,
    # which is a behaviour change to decide on its own, not with the contract.
    columns={
        "campaign_id": text("Campaign id (UUID), joins campaigns.id.", nullable=False),
        "obr_name": text("OBR name of the campaign."),
        "round_id": integer("IASO id of the round, joins rounds.round_id.", nullable=False),
        "round_number": integer("Round number within the campaign.", nullable=False),
        "started_at": text(f"Start of the round. {_ISO_DATE}."),
        "vaccine": text("Vaccine of the scope, e.g. 'nOPV2'.", nullable=False),
        "district_id": integer("IASO org unit id of a district in scope.", nullable=False),
    },
)

CAMPAIGNS_ONE_ROW_PER_ROUND = table(
    name="campaigns_one_row_per_round",
    # Despite its name the file has one row per round AND vaccine when the scope lists several
    # vaccines. No primary key, for the same reason as SCOPES_DISTRICTS.
    columns={
        "country": text("Name of the country (not its id, unlike campaigns.country)."),
        "country_id": integer("IASO org unit id of the country."),
        "obr": text("OBR name of the campaign."),
        "epid": text(
            "Campaign id (UUID). Legacy name: it does NOT hold the EPID number. "
            "preparedness_mail builds IASO links from it, so it keeps this name.",
            nullable=False,
        ),
        "roundNumber": integer("Round number within the campaign."),
        "started_at": text(f"Start of the round. {_ISO_DATE}."),
        "ended_at": text(f"End of the round. {_ISO_DATE}."),
        "lqas_score": decimal("Share of LQAS districts passing: passing / (passing + failing); 0 when both are 0."),
        "vaccine": text("Vaccine of the scope, or the round's vaccine names when no scope."),
        "preparedness_url": text("Link to the round's preparedness spreadsheet."),
        "scope": passthrough("Org unit ids in scope for this vaccine, as a list (written as '[1, 2]')."),
        "on_hold": flag("True when the round is on hold."),
    },
)

#: Every output of the campaign_extract_campaigns pipeline, by name.
CAMPAIGNS_CONTRACTS: dict[str, pa.DataFrameSchema] = {
    contract.name: contract for contract in (CAMPAIGNS, ROUNDS, SCOPES_DISTRICTS, CAMPAIGNS_ONE_ROW_PER_ROUND)
}
