import os
import sys
import tempfile
from unittest.mock import patch, call

import pytest


def _run_deploy(root_dir):
    """Run deploy_snowpark_apps.py as if invoked from the CLI."""
    original_argv = sys.argv[:]
    original_cwd = os.getcwd()
    try:
        sys.argv = ["deploy_snowpark_apps.py", root_dir]
        # Re-exec the script in this process so we can assert side-effects
        script_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "deploy_snowpark_apps.py",
        )
        with open(script_path) as f:
            code = compile(f.read(), script_path, "exec")
        exec(code, {"__name__": "__not_main__", "__file__": script_path})
    finally:
        sys.argv = original_argv
        os.chdir(original_cwd)


class TestDeploySnowparkApps:
    def test_exits_without_root_directory(self):
        """Script should exit when no root directory argument is given."""
        original_argv = sys.argv[:]
        try:
            sys.argv = ["deploy_snowpark_apps.py"]
            script_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                "deploy_snowpark_apps.py",
            )
            with open(script_path) as f:
                code = compile(f.read(), script_path, "exec")
            with pytest.raises(SystemExit):
                exec(code, {"__name__": "__not_main__", "__file__": script_path})
        finally:
            sys.argv = original_argv

    def test_skips_ignored_folders(self):
        """Folders named __pycache__ and .ipynb_checkpoints should be skipped."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create an ignored folder with an app.toml
            ignored = os.path.join(tmpdir, "__pycache__")
            os.makedirs(ignored)
            with open(os.path.join(ignored, "app.toml"), "w") as f:
                f.write("")

            with patch("os.system") as mock_system:
                _run_deploy(tmpdir)
                # os.system should NOT have been called for the ignored folder
                mock_system.assert_not_called()

    def test_skips_folders_without_app_toml(self):
        """Folders without app.toml should be skipped."""
        with tempfile.TemporaryDirectory() as tmpdir:
            subdir = os.path.join(tmpdir, "some_folder")
            os.makedirs(subdir)
            with open(os.path.join(subdir, "main.py"), "w") as f:
                f.write("")

            with patch("os.system") as mock_system:
                _run_deploy(tmpdir)
                mock_system.assert_not_called()

    def test_detects_procedure_app(self):
        """A folder with app.toml + local_connection.py is a procedure app."""
        with tempfile.TemporaryDirectory() as tmpdir:
            app_dir = os.path.join(tmpdir, "my_proc")
            os.makedirs(app_dir)
            for fname in ("app.toml", "local_connection.py"):
                with open(os.path.join(app_dir, fname), "w") as f:
                    f.write("")

            with patch("os.system") as mock_system:
                _run_deploy(tmpdir)

                calls = mock_system.call_args_list
                # Should have two os.system calls: login + create
                assert len(calls) == 2
                assert "snow login" in calls[0][0][0]
                assert "snow procedure create" in calls[1][0][0]

    def test_detects_function_app(self):
        """A folder with app.toml but no local_connection.py is a function app."""
        with tempfile.TemporaryDirectory() as tmpdir:
            app_dir = os.path.join(tmpdir, "my_func")
            os.makedirs(app_dir)
            with open(os.path.join(app_dir, "app.toml"), "w") as f:
                f.write("")

            with patch("os.system") as mock_system:
                _run_deploy(tmpdir)

                calls = mock_system.call_args_list
                assert len(calls) == 2
                assert "snow login" in calls[0][0][0]
                assert "snow function create" in calls[1][0][0]

    def test_multiple_apps_discovered(self):
        """Multiple app folders should each trigger deploy calls."""
        with tempfile.TemporaryDirectory() as tmpdir:
            for name in ("app_a", "app_b"):
                d = os.path.join(tmpdir, name)
                os.makedirs(d)
                with open(os.path.join(d, "app.toml"), "w") as f:
                    f.write("")

            with patch("os.system") as mock_system:
                _run_deploy(tmpdir)
                # 2 apps × 2 calls each = 4 total
                assert mock_system.call_count == 4

    def test_nested_apps(self):
        """Apps in nested subdirectories should be found."""
        with tempfile.TemporaryDirectory() as tmpdir:
            nested = os.path.join(tmpdir, "level1", "level2")
            os.makedirs(nested)
            with open(os.path.join(nested, "app.toml"), "w") as f:
                f.write("")

            with patch("os.system") as mock_system:
                _run_deploy(tmpdir)
                assert mock_system.call_count == 2

    def test_login_uses_correct_config_path(self):
        """The snow login call should reference the root directory config."""
        with tempfile.TemporaryDirectory() as tmpdir:
            app_dir = os.path.join(tmpdir, "myapp")
            os.makedirs(app_dir)
            with open(os.path.join(app_dir, "app.toml"), "w") as f:
                f.write("")

            with patch("os.system") as mock_system:
                _run_deploy(tmpdir)
                login_call = mock_system.call_args_list[0][0][0]
                assert f"-c {tmpdir}/config" in login_call or f"-c {tmpdir}" in login_call
