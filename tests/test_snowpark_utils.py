import configparser
import os
import tempfile
from unittest.mock import MagicMock, patch

import pytest

from utils.snowpark_utils import SnowflakeConnection, get_snowpark_session, get_snowsql_config


class TestSnowflakeConnection:
    def setup_method(self):
        # Reset the singleton between tests
        SnowflakeConnection._connection = None

    def test_default_connection_is_none(self):
        conn = SnowflakeConnection()
        assert conn.connection is None

    def test_setter_stores_value_on_class(self):
        conn = SnowflakeConnection()
        sentinel = object()
        conn.connection = sentinel
        assert conn.connection is sentinel

    def test_singleton_shared_across_instances(self):
        a = SnowflakeConnection()
        b = SnowflakeConnection()
        sentinel = object()
        a.connection = sentinel
        assert b.connection is sentinel

    def test_reset_to_none(self):
        conn = SnowflakeConnection()
        conn.connection = "something"
        conn.connection = None
        assert conn.connection is None


class TestGetSnowsqlConfig:
    def test_parses_valid_config(self):
        config_content = (
            "[connections.dev]\n"
            "accountname = myaccount\n"
            "username = myuser\n"
            "password = mypassword\n"
            "rolename = myrole\n"
            "warehousename = mywh\n"
            "dbname = mydb\n"
            "schemaname = myschema\n"
        )
        with tempfile.NamedTemporaryFile(mode="w", suffix=".cfg", delete=False) as f:
            f.write(config_content)
            f.flush()
            config_path = f.name

        try:
            result = get_snowsql_config(connection_name="dev", config_file_path=config_path)
            assert result == {
                "account": "myaccount",
                "user": "myuser",
                "password": "mypassword",
                "role": "myrole",
                "warehouse": "mywh",
                "database": "mydb",
                "schema": "myschema",
            }
        finally:
            os.unlink(config_path)

    def test_strips_quoted_values(self):
        config_content = (
            "[connections.dev]\n"
            'accountname = "myaccount"\n'
            'username = "myuser"\n'
            'password = "mypassword"\n'
            'rolename = "myrole"\n'
            'warehousename = "mywh"\n'
            'dbname = "mydb"\n'
            'schemaname = "myschema"\n'
        )
        with tempfile.NamedTemporaryFile(mode="w", suffix=".cfg", delete=False) as f:
            f.write(config_content)
            f.flush()
            config_path = f.name

        try:
            result = get_snowsql_config(connection_name="dev", config_file_path=config_path)
            assert result["account"] == "myaccount"
            assert result["user"] == "myuser"
        finally:
            os.unlink(config_path)

    def test_custom_connection_name(self):
        config_content = (
            "[connections.prod]\n"
            "accountname = prodaccount\n"
            "username = produser\n"
            "password = prodpassword\n"
            "rolename = prodrole\n"
            "warehousename = prodwh\n"
            "dbname = proddb\n"
            "schemaname = prodschema\n"
        )
        with tempfile.NamedTemporaryFile(mode="w", suffix=".cfg", delete=False) as f:
            f.write(config_content)
            f.flush()
            config_path = f.name

        try:
            result = get_snowsql_config(connection_name="prod", config_file_path=config_path)
            assert result["account"] == "prodaccount"
        finally:
            os.unlink(config_path)

    def test_missing_connection_raises(self):
        config_content = "[connections.dev]\naccountname = x\n"
        with tempfile.NamedTemporaryFile(mode="w", suffix=".cfg", delete=False) as f:
            f.write(config_content)
            f.flush()
            config_path = f.name

        try:
            with pytest.raises(Exception, match="Error getting snowsql config details"):
                get_snowsql_config(connection_name="nonexistent", config_file_path=config_path)
        finally:
            os.unlink(config_path)

    def test_missing_file_raises(self):
        with pytest.raises(Exception, match="Error getting snowsql config details"):
            get_snowsql_config(config_file_path="/tmp/nonexistent_config_file.cfg")

    def test_account_key_alias(self):
        """Both 'account' and 'accountname' map to 'account'."""
        config_content = (
            "[connections.dev]\n"
            "account = directaccount\n"
            "username = u\n"
            "password = p\n"
            "rolename = r\n"
            "warehousename = w\n"
            "dbname = d\n"
            "schemaname = s\n"
        )
        with tempfile.NamedTemporaryFile(mode="w", suffix=".cfg", delete=False) as f:
            f.write(config_content)
            f.flush()
            config_path = f.name

        try:
            result = get_snowsql_config(connection_name="dev", config_file_path=config_path)
            assert result["account"] == "directaccount"
        finally:
            os.unlink(config_path)

    def test_inline_comments_stripped(self):
        config_content = (
            "[connections.dev]\n"
            "accountname = myaccount # this is an inline comment\n"
            "username = myuser\n"
            "password = mypassword\n"
            "rolename = myrole\n"
            "warehousename = mywh\n"
            "dbname = mydb\n"
            "schemaname = myschema\n"
        )
        with tempfile.NamedTemporaryFile(mode="w", suffix=".cfg", delete=False) as f:
            f.write(config_content)
            f.flush()
            config_path = f.name

        try:
            result = get_snowsql_config(connection_name="dev", config_file_path=config_path)
            assert result["account"] == "myaccount"
        finally:
            os.unlink(config_path)


class TestGetSnowparkSession:
    def setup_method(self):
        SnowflakeConnection._connection = None

    def test_returns_existing_connection(self):
        mock_session = MagicMock()
        SnowflakeConnection._connection = mock_session
        result = get_snowpark_session()
        assert result is mock_session

    @patch("utils.snowpark_utils.Session")
    @patch("os.path.exists", return_value=False)
    def test_creates_session_from_env_vars(self, mock_exists, mock_session_cls):
        mock_session = MagicMock()
        mock_session_cls.builder.configs.return_value.create.return_value = mock_session

        env_vars = {
            "SNOWSQL_ACCOUNT": "acc",
            "SNOWSQL_USER": "usr",
            "SNOWSQL_PWD": "pwd",
            "SNOWSQL_ROLE": "role",
            "SNOWSQL_WAREHOUSE": "wh",
            "SNOWSQL_DATABASE": "db",
            "SNOWSQL_SCHEMA": "sch",
        }
        with patch.dict(os.environ, env_vars, clear=False):
            result = get_snowpark_session()

        assert result is mock_session
        mock_session_cls.builder.configs.assert_called_once_with({
            "account": "acc",
            "user": "usr",
            "password": "pwd",
            "role": "role",
            "warehouse": "wh",
            "database": "db",
            "schema": "sch",
        })

    @patch("os.path.exists", return_value=False)
    def test_raises_when_no_config_source(self, mock_exists):
        env_clean = {
            k: v for k, v in os.environ.items()
            if k != "SNOWSQL_ACCOUNT"
        }
        with patch.dict(os.environ, env_clean, clear=True):
            with pytest.raises(Exception, match="Unable to create a Snowpark session"):
                get_snowpark_session()

    @patch("utils.snowpark_utils.get_snowsql_config")
    @patch("utils.snowpark_utils.Session")
    @patch("os.path.exists", return_value=True)
    def test_creates_session_from_snowsql_config(self, mock_exists, mock_session_cls, mock_get_config):
        mock_config = {"account": "a", "user": "u", "password": "p"}
        mock_get_config.return_value = mock_config
        mock_session = MagicMock()
        mock_session_cls.builder.configs.return_value.create.return_value = mock_session

        env_clean = {k: v for k, v in os.environ.items() if k != "SNOWSQL_ACCOUNT"}
        with patch.dict(os.environ, env_clean, clear=True):
            result = get_snowpark_session()

        assert result is mock_session
        mock_get_config.assert_called_once()
        mock_session_cls.builder.configs.assert_called_once_with(mock_config)
