"""Shared helpers for Snowflake session and schema access."""

import os
import sys
from typing import Callable

from snowflake.snowpark import Session
from snowflake.core import Root

from utils.constants import DATABASE_NAME, SCHEMA_NAME


def get_schema(session: Session, database: str = DATABASE_NAME, schema: str = SCHEMA_NAME):
    """Return the Snowflake schema resource object for the given database/schema."""
    api_root = Root(session)
    return api_root.databases[database].schemas[schema]


def table_exists(session: Session, schema: str = SCHEMA_NAME, name: str = "") -> bool:
    """Check whether a table exists in the given schema."""
    exists = session.sql(
        "SELECT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES "
        "WHERE TABLE_SCHEMA = '{}' AND TABLE_NAME = '{}') AS TABLE_EXISTS".format(schema, name)
    ).collect()[0]["TABLE_EXISTS"]
    return exists


def run_locally(main_fn: Callable[..., str]) -> None:
    """Boilerplate for running a Snowpark step script from the command line.

    Handles path setup, session creation, argument forwarding, and cleanup.
    """
    current_dir = os.getcwd()
    parent_dir = os.path.dirname(current_dir)
    sys.path.append(parent_dir)

    from utils import snowpark_utils

    session = snowpark_utils.get_snowpark_session()

    try:
        if len(sys.argv) > 1:
            print(main_fn(session, *sys.argv[1:]))
        else:
            print(main_fn(session))
    finally:
        session.close()
