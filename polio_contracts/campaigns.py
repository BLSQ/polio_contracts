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
* **Dates are strings.** The pipelines write the ISO dates exactly as IASO returns them
  (``"2024-05-20"``); the database casts them on insert. Their kind is therefore ``"string"``.
* **``"any"`` marks a value written as IASO returns it** whose type has not been pinned yet
  (lists of ids, decimals serialised as strings, nested objects).
"""

from polio_contracts.base import Column, DataFrameContract

_ISO_DATE = "ISO date as returned by IASO (YYYY-MM-DD)"

CAMPAIGNS = DataFrameContract(
    name="campaigns",
    primary_key=("id",),
    columns=(
        # --- identity -----------------------------------------------------------------------------
        Column("id", "string", nullable=False, description="Campaign id (UUID)."),
        Column("obr_name", "string", description="OBR name of the campaign, e.g. 'NIE-2024-01-01_nOPV'."),
        Column("country", "int", description="IASO org unit id of the country (not its name)."),
        Column("top_level_org_unit_name", "string", description="Name of the country."),
        Column("virus", "string", description="Virus type, e.g. 'PV2'."),
        Column("campaign_types", "any", description="Ids of the campaign types (polio, measles...), as a list."),
        Column("cvdpv2_notified_at", "string", description=f"Date the cVDPV2 was notified. {_ISO_DATE}."),
        Column("detection_status", "string", description="Status of the detection step."),
        Column("epid", "string", description="EPID number of the case that triggered the campaign."),
        Column("general_status", "string", description="Overall status of the campaign."),
        # --- flags --------------------------------------------------------------------------------
        Column("is_preventive", "bool", description="True for a preventive campaign."),
        Column("is_test", "bool", description="True for a test campaign."),
        Column("on_hold", "bool", description="True when the campaign is on hold."),
        Column("is_planned", "bool", description="True when the campaign is planned, not confirmed."),
        # --- preparedness -------------------------------------------------------------------------
        Column("last_preparedness.district_score", "float", description="Last district preparedness score."),
        Column("last_preparedness.national_score", "float", description="Last national preparedness score."),
        Column("last_preparedness.regional_score", "float", description="Last regional preparedness score."),
        # --- timeline -----------------------------------------------------------------------------
        Column("onset_at", "string", description=f"Onset date of the case. {_ISO_DATE}."),
        Column(
            "risk_assessment_first_draft_submitted_at",
            "string",
            description=f"First risk assessment draft submitted. {_ISO_DATE}.",
        ),
        Column(
            "risk_assessment_rrt_oprtt_approval_at",
            "string",
            description=f"Risk assessment approved by RRT/ORPG. {_ISO_DATE}.",
        ),
        Column("risk_assessment_status", "string", description="Status of the risk assessment."),
        Column(
            "separate_scopes_per_round",
            "bool",
            description="True when each round has its own scope instead of the campaign scope.",
        ),
        Column(
            "unicef_disbursed_to_co_at",
            "string",
            description=f"UNICEF funds sent to the country office. {_ISO_DATE}.",
        ),
        Column("unicef_disbursed_to_moh_at", "string", description=f"UNICEF funds sent to the ministry. {_ISO_DATE}."),
        Column("vaccines", "string", description="Vaccines of the campaign, comma separated."),
        # --- budget workflow ----------------------------------------------------------------------
        Column("budget_status", "string", description="Current step of the budget workflow."),
        Column("submitted_to_rrt_at_WFEDITABLE", "string", description=f"Budget submitted to RRT. {_ISO_DATE}."),
        Column("integrated_campaigns", "any", description="Campaigns integrated with this one, as a list."),
        Column("approved_at_WFEDITABLE", "string", description=f"Budget approved. {_ISO_DATE}."),
        Column(
            "submitted_for_approval_at_WFEDITABLE",
            "string",
            description=f"Budget submitted for approval. {_ISO_DATE}.",
        ),
        Column("who_sent_budget_at_WFEDITABLE", "string", description=f"WHO sent its budget. {_ISO_DATE}."),
        Column("unicef_sent_budget_at_WFEDITABLE", "string", description=f"UNICEF sent its budget. {_ISO_DATE}."),
        Column(
            "gpei_consolidated_budgets_at_WFEDITABLE",
            "string",
            description=f"GPEI consolidated the budgets. {_ISO_DATE}.",
        ),
        Column(
            "submitted_to_orpg_operations1_at_WFEDITABLE",
            "string",
            description=f"Budget submitted to ORPG operations (1st). {_ISO_DATE}.",
        ),
        Column(
            "submitted_to_orpg_operations2_at_WFEDITABLE",
            "string",
            description=f"Budget submitted to ORPG operations (2nd). {_ISO_DATE}.",
        ),
        Column("approved_by_who_at_WFEDITABLE", "string", description=f"Budget approved by WHO. {_ISO_DATE}."),
        Column("approved_by_unicef_at_WFEDITABLE", "string", description=f"Budget approved by UNICEF. {_ISO_DATE}."),
        Column(
            "submitted_to_orpg_wider_at_WFEDITABLE",
            "string",
            description=f"Budget submitted to the wider ORPG. {_ISO_DATE}.",
        ),
        Column("who_disbursed_to_moh_at", "string", description=f"WHO funds sent to the ministry. {_ISO_DATE}."),
        Column("who_disbursed_to_co_at", "string", description=f"WHO funds sent to the country office. {_ISO_DATE}."),
        # --- other --------------------------------------------------------------------------------
        Column("gpei_coordinator", "any", description="GPEI coordinator of the campaign."),
        Column("verification_score", "any", description="Verification score."),
        Column("payment_mode", "any", description="How the campaign is paid."),
        Column("district_count", "any", description="Number of districts in scope."),
        Column(
            "detection_first_draft_submitted_at",
            "string",
            description=f"First detection draft submitted. {_ISO_DATE}.",
        ),
    ),
)

ROUNDS = DataFrameContract(
    name="rounds",
    primary_key=("round_id",),
    columns=(
        Column("campaign_id", "string", nullable=False, description="Campaign id (UUID), joins campaigns.id."),
        Column("obr_name", "string", description="OBR name of the campaign."),
        Column("round_id", "int", nullable=False, description="IASO id of the round."),
        Column("round_number", "int", nullable=False, description="Round number within the campaign (1, 2...)."),
        Column("started_at", "string", description=f"Start of the round. {_ISO_DATE}."),
        Column("ended_at", "string", description=f"End of the round. {_ISO_DATE}."),
        Column("lqas_started_at", "string", description=f"Start of the LQAS survey. {_ISO_DATE}."),
        Column("lqas_ended_at", "string", description=f"End of the LQAS survey. {_ISO_DATE}."),
        Column("im_started_at", "string", description=f"Start of the independent monitoring. {_ISO_DATE}."),
        Column("im_ended_at", "string", description=f"End of the independent monitoring. {_ISO_DATE}."),
        Column("is_test", "bool", description="True for a test round."),
        Column("is_planned", "bool", description="True when the round is planned, not confirmed."),
        Column("on_hold", "bool", description="True when the round is on hold."),
        Column("cost", "any", description="Cost of the round."),
        Column("cost_per_child", "any", description="Cost per child."),
        Column("doses_requested", "any", description="Doses requested for the round."),
        Column(
            "im_percentage_children_missed_in_household",
            "any",
            description="IM: share of children missed, in household.",
        ),
        Column("last_preparedness", "any", description="Last preparedness scores of the round, as IASO returns them."),
        Column("lqas_district_failing", "any", description="Number of districts failing LQAS."),
        Column("lqas_district_passing", "any", description="Number of districts passing LQAS."),
        Column("lqas_districts_failing", "any", description="Districts failing LQAS, as IASO returns them."),
        Column("lqas_districts_passing", "any", description="Districts passing LQAS, as IASO returns them."),
        Column("target_population", "any", description="Target population of the round."),
        Column("vaccine_names", "string", description="Vaccines of the round, comma separated."),
        Column(
            "im_percentage_children_missed_out_household",
            "any",
            description="IM: share of children missed, out of household.",
        ),
        Column(
            "im_percentage_children_missed_in_plus_out_household",
            "any",
            description="IM: share of children missed, in and out of household.",
        ),
        Column("date_signed_vrf_received", "string", description=f"Signed vaccine request form received. {_ISO_DATE}."),
        Column("date_destruction", "string", description=f"Vaccine destruction date. {_ISO_DATE}."),
        Column("forma_reception", "string", description=f"Form A received. {_ISO_DATE}."),
    ),
)

SCOPES_DISTRICTS = DataFrameContract(
    name="scopes_districts",
    # No primary key: a district listed twice for the same round and vaccine in IASO is written
    # twice today. Declaring (round_id, vaccine, district_id) as a key would make such a run fail,
    # which is a behaviour change to decide on its own, not with the contract.
    columns=(
        Column("campaign_id", "string", nullable=False, description="Campaign id (UUID), joins campaigns.id."),
        Column("obr_name", "string", description="OBR name of the campaign."),
        Column("round_id", "int", nullable=False, description="IASO id of the round, joins rounds.round_id."),
        Column("round_number", "int", nullable=False, description="Round number within the campaign."),
        Column("started_at", "string", description=f"Start of the round. {_ISO_DATE}."),
        Column("vaccine", "string", nullable=False, description="Vaccine of the scope, e.g. 'nOPV2'."),
        Column("district_id", "int", nullable=False, description="IASO org unit id of a district in scope."),
    ),
)

CAMPAIGNS_ONE_ROW_PER_ROUND = DataFrameContract(
    name="campaigns_one_row_per_round",
    # Despite its name the file has one row per round AND vaccine when the scope lists several
    # vaccines. No primary key, for the same reason as SCOPES_DISTRICTS.
    columns=(
        Column("country", "string", description="Name of the country (not its id, unlike campaigns.country)."),
        Column("country_id", "int", description="IASO org unit id of the country."),
        Column("obr", "string", description="OBR name of the campaign."),
        Column(
            "epid",
            "string",
            nullable=False,
            description=(
                "Campaign id (UUID). Legacy name: it does NOT hold the EPID number. "
                "preparedness_mail builds IASO links from it, so it keeps this name."
            ),
        ),
        Column("roundNumber", "int", description="Round number within the campaign."),
        Column("started_at", "string", description=f"Start of the round. {_ISO_DATE}."),
        Column("ended_at", "string", description=f"End of the round. {_ISO_DATE}."),
        Column(
            "lqas_score",
            "float",
            description="Share of LQAS districts passing: passing / (passing + failing); 0 when both are 0.",
        ),
        Column("vaccine", "string", description="Vaccine of the scope, or the round's vaccine names when no scope."),
        Column("preparedness_url", "string", description="Link to the round's preparedness spreadsheet."),
        Column("scope", "any", description="Org unit ids in scope for this vaccine, as a list (written as '[1, 2]')."),
        Column("on_hold", "bool", description="True when the round is on hold."),
    ),
)

#: Every output of the campaign_extract_campaigns pipeline, by name.
CAMPAIGNS_CONTRACTS: dict[str, DataFrameContract] = {
    contract.name: contract for contract in (CAMPAIGNS, ROUNDS, SCOPES_DISTRICTS, CAMPAIGNS_ONE_ROW_PER_ROUND)
}
