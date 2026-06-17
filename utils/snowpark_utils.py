from snowflake.snowpark import Session
import os
from typing import Optional

# Class to store a singleton connection option
class SnowflakeConnection(object):
    _connection = None

    @property
    def connection(self) -> Optional[Session]:
        return type(self)._connection

    @connection.setter
    def connection(self, val):
        type(self)._connection = val

# Function to return a configured Snowpark session
def get_snowpark_session() -> Session:
    # if running in snowflake
    if SnowflakeConnection().connection:
        # Not sure what this does?
        session = SnowflakeConnection().connection
    # if running locally with a config file
    # TODO: Look for a creds.json style file. This should be the way all snowpark
    # related tools work IMO
    # if using snowsql config, like snowcli does
    elif os.path.exists(os.path.expanduser('~/.snowsql/config')):
        snowpark_config = get_snowsql_config()
        try:
            SnowflakeConnection().connection = Session.builder.configs(snowpark_config).create()
        except Exception as e:
            raise ConnectionError(
                f"Failed to create Snowpark session from snowsql config: {e}"
            ) from e
    # otherwise configure from environment variables
    elif "SNOWSQL_ACCOUNT" in os.environ:
        required_env_vars = [
            "SNOWSQL_ACCOUNT", "SNOWSQL_USER", "SNOWSQL_PWD",
            "SNOWSQL_ROLE", "SNOWSQL_WAREHOUSE", "SNOWSQL_DATABASE",
            "SNOWSQL_SCHEMA",
        ]
        missing = [v for v in required_env_vars if v not in os.environ]
        if missing:
            raise EnvironmentError(
                f"Missing required environment variables: {', '.join(missing)}"
            )

        snowpark_config = {
            "account": os.environ["SNOWSQL_ACCOUNT"],
            "user": os.environ["SNOWSQL_USER"],
            "password": os.environ["SNOWSQL_PWD"],
            "role": os.environ["SNOWSQL_ROLE"],
            "warehouse": os.environ["SNOWSQL_WAREHOUSE"],
            "database": os.environ["SNOWSQL_DATABASE"],
            "schema": os.environ["SNOWSQL_SCHEMA"]
        }
        try:
            SnowflakeConnection().connection = Session.builder.configs(snowpark_config).create()
        except Exception as e:
            raise ConnectionError(
                f"Failed to create Snowpark session from environment variables: {e}"
            ) from e

    if SnowflakeConnection().connection:
        return SnowflakeConnection().connection  # type: ignore
    else:
        raise Exception(
            "Unable to create a Snowpark session. Ensure either a ~/.snowsql/config "
            "file exists, or the SNOWSQL_* environment variables are set."
        )


# Mimic the snowcli logic for getting config details, but skip the app.toml processing
# since this will be called outside the snowcli app context.
# TODO: It would be nice to get rid of this entirely and always use creds.json but
# need to update snowcli to make that happen
def get_snowsql_config(
    connection_name: str = 'dev',
    config_file_path: str = os.path.expanduser('~/.snowsql/config'),
) -> dict:
    import configparser

    snowsql_to_snowpark_config_mapping = {
        'account': 'account',
        'accountname': 'account',
        'username': 'user',
        'password': 'password',
        'rolename': 'role',
        'warehousename': 'warehouse',
        'dbname': 'database',
        'schemaname': 'schema'
    }
    connection_path = 'connections.' + connection_name
    try:
        config = configparser.ConfigParser(inline_comment_prefixes="#")
        config.read(config_file_path)
        if connection_path not in config:
            raise KeyError(
                f"Connection '{connection_name}' not found in {config_file_path}. "
                f"Available connections: {[s for s in config.sections() if s.startswith('connections.')]}"
            )
        session_config = config[connection_path]
        # Convert snowsql connection variable names to snowcli ones
        session_config_dict = {
            snowsql_to_snowpark_config_mapping[k]: v.strip('"')
            for k, v in session_config.items()
        }
        return session_config_dict
    except KeyError:
        raise
    except Exception as e:
        raise Exception(
            f"Error reading snowsql config from {config_file_path} "
            f"for connection '{connection_name}': {e}"
        ) from e
