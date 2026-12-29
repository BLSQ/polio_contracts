"""Tests of the building blocks every contract is declared with (``polio_contracts/schema.py``).

pandera itself is tested by pandera. What is tested here are the choices this library makes on
top of it: how missing values are handled for each kind of column, and that every table rejects a
missing, extra or misplaced column and a duplicated key. Without them, calling ``validate()``
before every write could silently accept a broken table.

The contract used below is deliberately fake and small, so a failure is easy to read and does not
depend on a real table changing.
"""

import datetime

import pandas as pd
import pytest
from pandera.errors import SchemaErrors

from polio_contracts.schema import date, decimal, flag, flag_as_text, integer, passthrough, table, text

SMALL = table(
    name="small_table",
    primary_key=("row_id",),
    columns={
        "row_id": text("Row id.", nullable=False),
        "count": integer("A whole number."),
        "share": decimal("A decimal number."),
        "active": flag("A true / false value."),
        "raw": passthrough("Anything, as the source returns it."),
    },
)


@pytest.fixture
def valid_frame() -> pd.DataFrame:
    """A dataframe that satisfies :data:`SMALL`, with a missing value in every nullable column.

    Returns:
        Two rows, built from dicts as the pipelines build them.
    """
    return pd.DataFrame(
        [
            {"row_id": "a", "count": 1, "share": 0, "active": True, "raw": [1, 2]},
            {"row_id": "b", "count": None, "share": None, "active": None, "raw": None},
        ],
    )


def failed_checks(frame: pd.DataFrame) -> set[str]:
    """Validate a frame against :data:`SMALL` and list the checks that failed.

    Args:
        frame: The dataframe to check.

    Returns:
        The names of the failed checks; empty when the frame is valid.
    """
    try:
        SMALL.validate(frame, lazy=True)
    except SchemaErrors as error:
        return set(error.failure_cases["check"].astype(str))
    return set()


def test_a_valid_frame_passes(valid_frame: pd.DataFrame) -> None:
    """A dataframe that matches the contract passes, missing values included.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    assert failed_checks(valid_frame) == set()


def test_whole_numbers_stay_whole_when_one_is_missing(valid_frame: pd.DataFrame) -> None:
    """A missing value makes pandas write 1 as 1.0; validate turns it back into 1.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    assert valid_frame["count"].dtype == "float64"

    validated = SMALL.validate(valid_frame)

    assert str(validated["count"].dtype) == "Int64"
    assert validated.to_csv(index=False).splitlines()[1].startswith("a,1,")


def test_flags_stay_boolean_when_one_is_missing(valid_frame: pd.DataFrame) -> None:
    """A true / false column with a missing value is kept as booleans, the missing one empty.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    validated = SMALL.validate(valid_frame)

    assert str(validated["active"].dtype) == "boolean"
    assert validated["active"].tolist()[0] is True
    assert pd.isna(validated.loc[1, "active"])


def test_decimals_are_floats(valid_frame: pd.DataFrame) -> None:
    """A decimal column is converted to floats: a zero is written 0.0.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    validated = SMALL.validate(valid_frame)

    assert validated["share"].dtype == "float64"
    assert validated.loc[0, "share"] == 0


def test_text_and_passthrough_values_are_not_changed(valid_frame: pd.DataFrame) -> None:
    """Text is not converted, and a passthrough column keeps lists as lists.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    validated = SMALL.validate(valid_frame)

    assert validated["row_id"].tolist() == ["a", "b"]
    assert validated.loc[0, "raw"] == [1, 2]


def test_a_number_in_a_text_column_is_reported(valid_frame: pd.DataFrame) -> None:
    """Text is never converted: a number where text is expected fails.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    assert failed_checks(valid_frame.assign(row_id=["a", 3])) != set()


def test_text_in_a_number_column_is_reported(valid_frame: pd.DataFrame) -> None:
    """A value that cannot become a whole number fails.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    assert failed_checks(valid_frame.assign(count=["1", "many"])) != set()


def test_a_missing_column_is_reported(valid_frame: pd.DataFrame) -> None:
    """Dropping a contract column fails validation.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    assert "column_in_dataframe" in failed_checks(valid_frame.drop(columns=["share"]))


def test_an_extra_column_is_reported(valid_frame: pd.DataFrame) -> None:
    """A column outside the contract, such as an index written by mistake, fails validation.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    assert "column_in_schema" in failed_checks(valid_frame.reset_index())


def test_columns_in_another_order_are_reported(valid_frame: pd.DataFrame) -> None:
    """The columns must come in contract order.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    assert "column_ordered" in failed_checks(valid_frame[list(reversed(valid_frame.columns))])


def test_a_missing_value_in_a_required_column_is_reported(valid_frame: pd.DataFrame) -> None:
    """A required column cannot be empty.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    assert "not_nullable" in failed_checks(valid_frame.assign(row_id=["a", None]))


def test_a_duplicated_key_is_reported(valid_frame: pd.DataFrame) -> None:
    """Two rows with the same primary key fail validation.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    assert "multiple_fields_uniqueness" in failed_checks(valid_frame.assign(row_id=["a", "a"]))


def test_every_problem_is_reported_at_once(valid_frame: pd.DataFrame) -> None:
    """With ``lazy=True`` the run reports every problem, not only the first one.

    Args:
        valid_frame: A dataframe satisfying the contract.
    """
    broken = valid_frame.assign(row_id=["a", None], extra=1)

    assert {"not_nullable", "column_in_schema"} <= failed_checks(broken)


def test_dates_must_be_calendar_dates() -> None:
    """A date column takes python dates and missing values, and reports text and timestamps."""
    dated = table(name="dated", columns={"day": date("A calendar date.")})
    days = pd.to_datetime(pd.Series(["2026-11-03", None])).dt.date

    validated = dated.validate(pd.DataFrame({"day": days}))

    assert validated.loc[0, "day"] == datetime.date(2026, 11, 3)
    for wrong in ("2026-11-03", pd.Timestamp("2026-11-03")):
        with pytest.raises(SchemaErrors, match="is_date"):
            dated.validate(pd.DataFrame({"day": [wrong]}), lazy=True)


def test_flags_stored_as_text_are_written_as_true_or_false_text() -> None:
    """Booleans become 'true' / 'false', a missing value stays missing, any other value is reported."""
    contract = table(name="legacy_flags", columns={"on_hold": flag_as_text("A true / false value stored as text.")})
    frame = pd.DataFrame({"on_hold": pd.array([True, False, None], dtype="boolean")})

    validated = contract.validate(frame)

    assert validated["on_hold"].tolist()[:2] == ["true", "false"]
    assert pd.isna(validated.loc[2, "on_hold"])
    already_text = contract.validate(pd.DataFrame({"on_hold": ["true", None]}))
    assert already_text.loc[0, "on_hold"] == "true"
    assert pd.isna(already_text.loc[1, "on_hold"])

    with pytest.raises(SchemaErrors, match="on_hold"):
        contract.validate(pd.DataFrame({"on_hold": ["True", 1]}), lazy=True)
