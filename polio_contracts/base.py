"""Generic, pipeline-agnostic building blocks for dataframe schema contracts.

A *contract* is the written, executable description of a table that a pipeline produces:
which columns it has, what kind of values they hold, which of them may be empty and what
identifies a row. Contracts live outside of any single pipeline so that every pipeline that
writes the same table writes it the same way, and so that a consumer (PowerBI, another
pipeline, an analyst) can rely on a stable structure.

Two things make a contract useful:

* it is *declarative* - reading it tells you what the table looks like, without reading the
  transformation code;
* it is *executable* - :meth:`DataFrameContract.validate` is called right before the table is
  written, so a structural regression fails the run instead of silently reaching the dashboard.

Type checks are deliberately lenient. Data that travels through CSV files loses its types, and
pandas promotes integer columns to float as soon as one value is missing, so the contract
checks families of values ("numeric", "string", "date") rather than exact dtypes.
"""

import datetime
from dataclasses import dataclass
from typing import Literal

import pandas as pd

ColumnKind = Literal["int", "float", "string", "bool", "date", "any"]


class ContractError(ValueError):
    """Raised when a dataframe does not satisfy the contract it was checked against."""


@dataclass(frozen=True)
class Column:
    """One column of a table contract.

    Args:
        name: Column name, spelled exactly as it is written to CSV and to the database.
        kind: Expected family of values. Use ``"any"`` when the column is a passthrough whose
            type is not guaranteed.
        nullable: Whether the column is allowed to contain missing values.
        description: What the column means, in one line. This is the documentation an analyst
            reads, so write it for someone who has never opened the pipeline code.
    """

    name: str
    kind: ColumnKind = "any"
    nullable: bool = True
    description: str = ""


def matches_kind(series: pd.Series, kind: ColumnKind) -> bool:
    """Check whether a column holds values of the expected kind.

    Missing values are ignored, and a column that is entirely empty matches every kind: an
    empty column carries no evidence against the contract.

    Args:
        series: The column to check.
        kind: The expected kind of values, as declared in the contract.

    Returns:
        True when the values are compatible with ``kind``, False otherwise.
    """
    if kind == "any":
        return True
    values = series.dropna()
    if values.empty:
        return True
    if kind in {"int", "float"}:
        return pd.api.types.is_numeric_dtype(values) and not pd.api.types.is_bool_dtype(values)
    if kind == "bool":
        return pd.api.types.is_bool_dtype(values) or bool(values.isin([0, 1]).all())
    if kind == "string":
        return bool(values.map(lambda value: isinstance(value, str)).all())
    return pd.api.types.is_datetime64_any_dtype(values) or bool(
        values.map(lambda value: isinstance(value, datetime.date)).all()
    )


@dataclass(frozen=True)
class DataFrameContract:
    """The expected structure of one table produced by a pipeline.

    Args:
        name: Name of the table, as it is known to its consumers (database table or CSV stem).
        columns: The columns, in the order in which they must be written.
        primary_key: Columns that uniquely identify a row. Leave empty when the table has no
            natural key.
        allow_extra_columns: Whether columns absent from the contract are tolerated. Keep this
            False: it is what catches an accidental ``Unnamed: 0`` index column, or a helper
            column that was meant to stay internal.
    """

    name: str
    columns: tuple[Column, ...]
    primary_key: tuple[str, ...] = ()
    allow_extra_columns: bool = False

    @property
    def column_names(self) -> list[str]:
        """List the contract columns.

        Returns:
            The column names, in contract order.
        """
        return [column.name for column in self.columns]

    def empty_frame(self) -> pd.DataFrame:
        """Build an empty dataframe that already satisfies the contract.

        Use this instead of ``pd.DataFrame()`` when a country or a round has no data, so that
        the concatenated output keeps its columns even when every part is empty.

        Returns:
            An empty dataframe with the contract columns, in contract order.
        """
        return pd.DataFrame(columns=self.column_names)

    def conform(self, frame: pd.DataFrame) -> pd.DataFrame:
        """Reshape a dataframe to the contract: add missing columns, drop extra ones, reorder.

        This replaces the "add the column if it is missing, then select the useful columns"
        blocks that every pipeline reimplements by hand. It does not check the content of the
        columns, so follow it with :meth:`validate`.

        Args:
            frame: The dataframe to reshape. It is not modified in place.

        Returns:
            A new dataframe with exactly the contract columns, in contract order.
        """
        conformed = frame.copy()
        for column in self.columns:
            if column.name not in conformed.columns:
                conformed[column.name] = pd.NA
        return conformed[self.column_names]

    def errors(self, frame: pd.DataFrame) -> list[str]:
        """List everything in a dataframe that breaks the contract.

        Args:
            frame: The dataframe to check.

        Returns:
            One human-readable message per problem found. An empty list means the dataframe
            satisfies the contract.
        """
        problems: list[str] = []
        expected = self.column_names

        missing = [name for name in expected if name not in frame.columns]
        if missing:
            problems.append(f"missing column(s): {missing}")
        if not self.allow_extra_columns:
            unexpected = [str(name) for name in frame.columns if name not in set(expected)]
            if unexpected:
                problems.append(f"unexpected column(s): {unexpected}")

        for column in self.columns:
            if column.name not in frame.columns:
                continue
            series = frame[column.name]
            if not column.nullable and bool(series.isna().any()):
                count = int(series.isna().sum())
                problems.append(f"column '{column.name}' is declared non-nullable but has {count} missing value(s)")
            if not matches_kind(series, column.kind):
                problems.append(f"column '{column.name}' should hold {column.kind} values, got dtype '{series.dtype}'")

        if self.primary_key and all(key in frame.columns for key in self.primary_key):
            duplicated = int(frame.duplicated(subset=list(self.primary_key)).sum())
            if duplicated:
                problems.append(f"{duplicated} row(s) duplicate the primary key {list(self.primary_key)}")

        return problems

    def validate(self, frame: pd.DataFrame) -> pd.DataFrame:
        """Check a dataframe against the contract and fail loudly when it does not match.

        Call this immediately before writing the table, so that a run that would corrupt the
        structure of a published table stops instead.

        Args:
            frame: The dataframe to check.

        Returns:
            The dataframe unchanged, so that the call can be chained with a write.

        Raises:
            ContractError: If the dataframe breaks the contract in any way.
        """
        problems = self.errors(frame)
        if problems:
            details = "\n- ".join(problems)
            raise ContractError(f"Table '{self.name}' does not match its contract:\n- {details}")
        return frame
