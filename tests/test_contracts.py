"""Tests of the contract machinery shared by every pipeline.

These cover ``polio_contracts/base.py``, not any particular table: that validating a dataframe
really does catch a missing column, a stray index column, a null in a required field, a wrong type
and a duplicated key. Without them, calling ``validate()`` before every write is a placebo.

Copied from polio_iaso_pipelines_example together with ``base.py``. The tables of each pipeline
are tested in their own file (``test_campaigns.py``).

The contract used below is deliberately fake and four columns wide. Testing the machinery against
a real 45-column table would make every failure unreadable, and would break these tests every time
a real schema changes - which has nothing to do with whether ``validate()`` works.
"""

import datetime

import pandas as pd
import pytest

from polio_contracts.base import Column, ContractError, DataFrameContract

SMALL_CONTRACT = DataFrameContract(
    name="small_table",
    primary_key=("row_id",),
    columns=(
        Column("row_id", "string", nullable=False),
        Column("country_id", "int", nullable=False),
        Column("today", "date"),
        Column("doses_used", "float"),
    ),
)


@pytest.fixture
def valid_frame() -> pd.DataFrame:
    """A dataframe that satisfies :data:`SMALL_CONTRACT`.

    Returns:
        Two rows with the expected columns, kinds and keys.
    """
    return pd.DataFrame(
        [
            {"row_id": "a", "country_id": 29710, "today": datetime.date(2024, 5, 20), "doses_used": 12.5},
            {"row_id": "b", "country_id": 29710, "today": datetime.date(2024, 5, 21), "doses_used": None},
        ]
    )


def test_a_valid_frame_passes(valid_frame: pd.DataFrame) -> None:
    """A dataframe that matches the contract is returned unchanged.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    assert SMALL_CONTRACT.errors(valid_frame) == []
    assert SMALL_CONTRACT.validate(valid_frame) is valid_frame


def test_a_missing_column_is_reported(valid_frame: pd.DataFrame) -> None:
    """Dropping a contract column fails validation.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    with pytest.raises(ContractError, match="missing column"):
        SMALL_CONTRACT.validate(valid_frame.drop(columns=["doses_used"]))


def test_a_stray_index_column_is_reported(valid_frame: pd.DataFrame) -> None:
    """The ``Unnamed: 0`` column produced by ``to_csv(path)`` is rejected.

    Every CSV round trip of the current pipeline adds one, and they accumulate silently.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    with pytest.raises(ContractError, match="unexpected column"):
        SMALL_CONTRACT.validate(valid_frame.assign(**{"Unnamed: 0": [0, 1]}))


def test_a_null_in_a_required_column_is_reported(valid_frame: pd.DataFrame) -> None:
    """A missing value in a non-nullable column fails validation.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    broken = valid_frame.copy()
    broken.loc[0, "row_id"] = None

    with pytest.raises(ContractError, match="non-nullable"):
        SMALL_CONTRACT.validate(broken)


def test_a_wrong_kind_is_reported(valid_frame: pd.DataFrame) -> None:
    """A column that changed type - here a date written as a string - fails validation.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    broken = valid_frame.assign(today=["2024-05-20", "2024-05-21"])

    with pytest.raises(ContractError, match="should hold date values"):
        SMALL_CONTRACT.validate(broken)


def test_a_duplicated_key_is_reported(valid_frame: pd.DataFrame) -> None:
    """Two rows sharing the primary key fail validation.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    broken = pd.concat([valid_frame, valid_frame.head(1)], ignore_index=True)

    with pytest.raises(ContractError, match="duplicate the primary key"):
        SMALL_CONTRACT.validate(broken)


def test_an_empty_column_matches_every_kind(valid_frame: pd.DataFrame) -> None:
    """A column that is entirely empty is not evidence of a broken contract.

    Countries without stock data produce empty columns; failing on them would make the contract
    unusable in practice.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    assert SMALL_CONTRACT.errors(valid_frame.assign(doses_used=[None, None])) == []


def test_conform_adds_drops_and_orders_columns() -> None:
    """``conform`` produces exactly the contract columns, in contract order."""
    messy = pd.DataFrame([{"doses_used": 1.0, "row_id": "a", "Unnamed: 0": 0, "country_id": 1}])

    conformed = SMALL_CONTRACT.conform(messy)

    assert conformed.columns.tolist() == SMALL_CONTRACT.column_names
    assert conformed.loc[0, "today"] is pd.NA


def test_conform_does_not_mutate_its_input() -> None:
    """``conform`` returns a new dataframe and leaves the caller's one alone."""
    messy = pd.DataFrame([{"row_id": "a", "country_id": 1}])

    SMALL_CONTRACT.conform(messy)

    assert messy.columns.tolist() == ["row_id", "country_id"]


def test_empty_frame_satisfies_its_own_contract() -> None:
    """A country with no data produces an empty table that still has the right columns."""
    assert SMALL_CONTRACT.errors(SMALL_CONTRACT.empty_frame()) == []
