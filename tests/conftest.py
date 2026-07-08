import os
import sys

import pytest

# Make the repository root importable so that `utils` and top-level scripts can
# be imported by the test modules regardless of the current working directory.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


@pytest.fixture(autouse=True)
def reset_snowflake_connection_singleton():
    """Ensure the SnowflakeConnection singleton is clean around every test.

    The connection is stored on the class itself, so state leaks between tests
    unless it is explicitly reset before and after each one.
    """
    from utils.snowpark_utils import SnowflakeConnection

    SnowflakeConnection._connection = None
    yield
    SnowflakeConnection._connection = None
