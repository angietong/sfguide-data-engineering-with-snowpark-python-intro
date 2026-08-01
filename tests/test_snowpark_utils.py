import os
from unittest import mock

import pytest

from utils import snowpark_utils
from utils.snowpark_utils import (
    SnowflakeConnection,
    get_snowpark_session,
    get_snowsql_config,
)


# ---------------------------------------------------------------------------
# SnowflakeConnection singleton
# ---------------------------------------------------------------------------
class TestSnowflakeConnection:
    def test_connection_defaults_to_none(self):
        assert SnowflakeConnection().connection is None

    def test_connection_is_shared_across_instances(self):
        sentinel = object()
        SnowflakeConnection().connection = sentinel

        # A brand new instance must observe the value set on another instance,
        # because the state lives on the class (singleton behaviour).
        assert SnowflakeConnection().connection is sentinel

    def test_connection_setter_updates_class_attribute(self):
        sentinel = object()
        SnowflakeConnection().connection = sentinel
        assert SnowflakeConnection._connection is sentinel


# ---------------------------------------------------------------------------
# get_snowsql_config
# ---------------------------------------------------------------------------
CONFIG_TEMPLATE = """[connections.dev]
accountname = "myaccount"
username = "myuser"
password = "mypassword"
rolename = "myrole"
warehousename = "mywarehouse"
dbname = "mydb"
schemaname = "myschema"
"""


def _write_config(tmp_path, contents=CONFIG_TEMPLATE, name="config"):
    path = tmp_path / name
    path.write_text(contents)
    return str(path)


class TestGetSnowsqlConfig:
    def test_maps_and_strips_quotes(self, tmp_path):
        config_path = _write_config(tmp_path)

        result = get_snowsql_config(
            connection_name="dev", config_file_path=config_path
        )

        assert result == {
            "account": "myaccount",
            "user": "myuser",
            "password": "mypassword",
            "role": "myrole",
            "warehouse": "mywarehouse",
            "database": "mydb",
            "schema": "myschema",
        }

    def test_supports_alternate_connection_name(self, tmp_path):
        contents = CONFIG_TEMPLATE.replace(
            "[connections.dev]", "[connections.prod]"
        )
        config_path = _write_config(tmp_path, contents=contents)

        result = get_snowsql_config(
            connection_name="prod", config_file_path=config_path
        )

        assert result["account"] == "myaccount"

    def test_ignores_inline_comments(self, tmp_path):
        contents = (
            "[connections.dev]\n"
            'accountname = "myaccount"  # this is the account\n'
            'username = "myuser"\n'
        )
        config_path = _write_config(tmp_path, contents=contents)

        result = get_snowsql_config(
            connection_name="dev", config_file_path=config_path
        )

        assert result["account"] == "myaccount"
        assert result["user"] == "myuser"

    def test_missing_connection_section_raises(self, tmp_path):
        config_path = _write_config(tmp_path)

        with pytest.raises(Exception, match="Error getting snowsql config"):
            get_snowsql_config(
                connection_name="does_not_exist", config_file_path=config_path
            )

    def test_unknown_key_raises(self, tmp_path):
        contents = "[connections.dev]\nboguskey = \"value\"\n"
        config_path = _write_config(tmp_path, contents=contents)

        with pytest.raises(Exception, match="Error getting snowsql config"):
            get_snowsql_config(
                connection_name="dev", config_file_path=config_path
            )


# ---------------------------------------------------------------------------
# get_snowpark_session
# ---------------------------------------------------------------------------
class TestGetSnowparkSession:
    def test_returns_existing_connection(self):
        existing = mock.Mock(name="existing_session")
        SnowflakeConnection().connection = existing

        with mock.patch.object(snowpark_utils, "Session") as mock_session:
            result = get_snowpark_session()

        assert result is existing
        # The builder must not be touched when a connection already exists.
        mock_session.builder.configs.assert_not_called()

    def test_builds_from_snowsql_config_when_file_exists(self):
        built_session = mock.Mock(name="built_session")

        with mock.patch.object(
            snowpark_utils.os.path, "exists", return_value=True
        ), mock.patch.object(
            snowpark_utils,
            "get_snowsql_config",
            return_value={"account": "a"},
        ) as mock_cfg, mock.patch.object(
            snowpark_utils, "Session"
        ) as mock_session:
            mock_session.builder.configs.return_value.create.return_value = (
                built_session
            )

            result = get_snowpark_session()

        mock_cfg.assert_called_once()
        mock_session.builder.configs.assert_called_once_with({"account": "a"})
        assert result is built_session

    def test_builds_from_environment_variables(self):
        built_session = mock.Mock(name="built_session")
        env = {
            "SNOWSQL_ACCOUNT": "acct",
            "SNOWSQL_USER": "user",
            "SNOWSQL_PWD": "pwd",
            "SNOWSQL_ROLE": "role",
            "SNOWSQL_WAREHOUSE": "wh",
            "SNOWSQL_DATABASE": "db",
            "SNOWSQL_SCHEMA": "schema",
        }

        with mock.patch.object(
            snowpark_utils.os.path, "exists", return_value=False
        ), mock.patch.dict(os.environ, env, clear=True), mock.patch.object(
            snowpark_utils, "Session"
        ) as mock_session:
            mock_session.builder.configs.return_value.create.return_value = (
                built_session
            )

            result = get_snowpark_session()

        expected_config = {
            "account": "acct",
            "user": "user",
            "password": "pwd",
            "role": "role",
            "warehouse": "wh",
            "database": "db",
            "schema": "schema",
        }
        mock_session.builder.configs.assert_called_once_with(expected_config)
        assert result is built_session

    def test_raises_when_no_configuration_available(self):
        with mock.patch.object(
            snowpark_utils.os.path, "exists", return_value=False
        ), mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(
            snowpark_utils, "Session"
        ):
            with pytest.raises(Exception, match="Unable to create a Snowpark session"):
                get_snowpark_session()
