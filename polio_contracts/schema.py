"""How a contract is written: the kinds of columns and the table settings, on top of pandera.

A contract is a ``pandera.pandas.DataFrameSchema``. This module only fixes, in one place, how each
kind of column is declared, so every contract treats missing values the same way:

* pandas turns a whole integer column into floats (``1`` -> ``1.0``) and a boolean column into
  objects as soon as one value is missing. :func:`integer` and :func:`flag` therefore use the
  pandas types that allow missing values (``Int64``, ``boolean``) with ``coerce=True``: the column
  is converted, not rejected, and the converted frame is what the pipeline writes.
* text is never converted: a number in a text column is an error, not something to turn into
  ``"3"``. The one exception is :func:`flag_as_text`, for legacy tables that store true / false
  values as text.

Use it like this in a pipeline, keeping what ``validate`` returns::

    from polio_contracts.campaigns import ROUNDS

    rounds = ROUNDS.validate(rounds, lazy=True)  # raises SchemaErrors listing every problem
    rounds.to_sql(ROUNDS.name, con=connection, if_exists="append", index=False)
"""

import datetime

import numpy as np
import pandas as pd
import pandera.pandas as pa


#: Every value that is not missing is text. Checked on the values, not on the column type: pandas
#: gives a text column the type ``object`` (pandas 2) or ``str`` (pandas 3), and a column where
#: every value is missing may even be ``float64``.
IS_TEXT = pa.Check(lambda series: series.map(lambda value: isinstance(value, str)), ignore_na=True, name="is_text")

#: Every value that is not missing is a calendar date (``datetime.date``), not a timestamp and not
#: text. ``datetime.datetime`` and ``pandas.Timestamp`` are subclasses of ``datetime.date``, so
#: they are excluded explicitly.
IS_DATE = pa.Check(
    lambda series: series.map(
        lambda value: isinstance(value, datetime.date) and not isinstance(value, datetime.datetime),
    ),
    ignore_na=True,
    name="is_date",
)


def text(description: str, nullable: bool = True) -> pa.Column:
    """Declare a column of text, kept as it is (ISO dates included).

    Args:
        description: What the column means, in one line, for someone who never opened the code.
        nullable: Whether the column may hold missing values.

    Returns:
        The column.
    """
    return pa.Column(None, checks=IS_TEXT, nullable=nullable, description=description)


def date(description: str, nullable: bool = True) -> pa.Column:
    """Declare a column of calendar dates, held as python ``datetime.date`` values.

    For pipelines that convert dates themselves (``pd.to_datetime(...).dt.date``) so the database
    stores a ``DATE``. A date kept as the ISO text IASO returns is a :func:`text` column instead.
    The values are not converted: a timestamp or a string where a date is expected is an error.

    Args:
        description: What the column means, in one line, for someone who never opened the code.
        nullable: Whether the column may hold missing values.

    Returns:
        The column.
    """
    return pa.Column(None, checks=IS_DATE, nullable=nullable, description=description)


def integer(description: str, nullable: bool = True) -> pa.Column:
    """Declare a column of whole numbers, which stays whole even with missing values.

    Args:
        description: What the column means, in one line, for someone who never opened the code.
        nullable: Whether the column may hold missing values.

    Returns:
        The column, converted to pandas ``Int64``.
    """
    return pa.Column("Int64", nullable=nullable, coerce=True, description=description)


def decimal(description: str, nullable: bool = True) -> pa.Column:
    """Declare a column of decimal numbers.

    Args:
        description: What the column means, in one line, for someone who never opened the code.
        nullable: Whether the column may hold missing values.

    Returns:
        The column, converted to ``float``.
    """
    return pa.Column(float, nullable=nullable, coerce=True, description=description)


def flag(description: str, nullable: bool = True) -> pa.Column:
    """Declare a column of true / false values, which stays boolean even with missing values.

    Args:
        description: What the column means, in one line, for someone who never opened the code.
        nullable: Whether the column may hold missing values.

    Returns:
        The column, converted to pandas ``boolean``.
    """
    return pa.Column("boolean", nullable=nullable, coerce=True, description=description)


def _flag_to_text(series: pd.Series) -> pd.Series:
    """Turn true / false values into the text ``'true'`` / ``'false'``, leaving every other value as it is.

    Args:
        series: The column, as the pipeline built it.

    Returns:
        The column, true / false values written as text.
    """
    return series.map(lambda value: ("true" if value else "false") if isinstance(value, bool | np.bool_) else value)


def flag_as_text(description: str, nullable: bool = True) -> pa.Column:
    """Declare a true / false column that the database table stores as text: ``'true'`` or ``'false'``.

    For legacy tables created with a text column where a :func:`flag` belongs. The pipeline may hand
    over booleans: they are converted to the text Postgres writes when it stores a boolean in a text
    column, so the values stay the same if the table is ever recreated. Any other value is an error.

    Args:
        description: What the column means, in one line, for someone who never opened the code.
        nullable: Whether the column may hold missing values.

    Returns:
        The column, converted to ``'true'`` / ``'false'`` text.
    """
    return pa.Column(
        None,
        parsers=pa.Parser(_flag_to_text),
        checks=pa.Check.isin(["true", "false"], ignore_na=True),
        nullable=nullable,
        description=description,
    )


def passthrough(description: str) -> pa.Column:
    """Declare a column written as the source returns it, whose type is not checked.

    Use it when the type has not been pinned against real data yet (lists of ids, decimals
    serialised as text, nested objects): a wrong type would make a production run fail.

    Args:
        description: What the column means, in one line, for someone who never opened the code.

    Returns:
        The column, which accepts any value.
    """
    return pa.Column(None, nullable=True, description=description)


def table(name: str, columns: dict[str, pa.Column], primary_key: tuple[str, ...] = ()) -> pa.DataFrameSchema:
    """Declare a published table or file.

    Every table is strict: a column missing, a column added (an index written by mistake, a
    helper column) or columns in another order fail the validation.

    Args:
        name: Name of the table, as its readers know it (database table or file stem).
        columns: The columns, in the order in which they are written.
        primary_key: Columns that identify a row. Leave empty when the table has no natural key.

    Returns:
        The contract.
    """
    return pa.DataFrameSchema(
        columns,
        name=name,
        strict=True,
        ordered=True,
        unique=list(primary_key) or None,
    )
