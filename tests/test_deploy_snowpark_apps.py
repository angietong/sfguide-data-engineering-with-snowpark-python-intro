import os
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO_ROOT, "deploy_snowpark_apps.py")


def _run(args, cwd=None):
    """Run the deploy script in a subprocess.

    The script executes its logic at import time and depends on sys.argv, so it
    is exercised as a standalone process rather than imported.
    """
    return subprocess.run(
        [sys.executable, SCRIPT, *args],
        cwd=cwd or REPO_ROOT,
        capture_output=True,
        text=True,
    )


def test_requires_root_directory_argument():
    result = _run([])
    assert "Root directory is required" in result.stdout


def _make_app(base, name, files):
    app_dir = os.path.join(base, name)
    os.makedirs(app_dir)
    for filename in files:
        open(os.path.join(app_dir, filename), "w").close()
    return app_dir


def test_classifies_and_skips_folders(tmp_path):
    root = str(tmp_path)

    # Procedure app: has app.toml AND local_connection.py
    _make_app(root, "my_procedure", ["app.toml", "local_connection.py"])
    # Function app: has app.toml but no local_connection.py
    _make_app(root, "my_function", ["app.toml"])
    # Folder without app.toml should be skipped entirely
    _make_app(root, "not_an_app", ["something.py"])
    # Ignored folder name should never be inspected
    _make_app(root, "__pycache__", ["app.toml", "local_connection.py"])

    result = _run([root], cwd=root)

    assert f"Deploying all Snowpark apps in root directory {root}" in result.stdout
    assert "Found procedure app" in result.stdout
    assert "Found function app" in result.stdout
    # The __pycache__ app.toml must not be treated as an app.
    procedure_count = result.stdout.count("Found procedure app")
    assert procedure_count == 1
    assert "not_an_app" not in result.stdout
