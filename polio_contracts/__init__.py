"""Schema contracts of the tables published by the polio pipelines.

``polio_contracts.base`` holds the generic machinery; one module per group of tables holds their
contracts. Import the contract you need, never redefine a column list inline::

    from polio_contracts.campaigns import ROUNDS

    ROUNDS.validate(rounds).to_sql(ROUNDS.name, con=connection, if_exists="append", index=False)

A contract is only useful if every pipeline that writes or reads a table uses the same copy of it,
which is why they live in this shared library and not in the pipelines.
"""

from polio_contracts.base import Column, ContractError, DataFrameContract

__all__ = ["Column", "ContractError", "DataFrameContract"]
