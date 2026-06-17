import sys
import os
import subprocess

ignore_folders = ['__pycache__', '.ipynb_checkpoints']

if len(sys.argv) != 2:
    print("Error: Root directory is required", file=sys.stderr)
    sys.exit(1)

root_directory = sys.argv[1]

if not os.path.isdir(root_directory):
    print(f"Error: Root directory does not exist: {root_directory}", file=sys.stderr)
    sys.exit(1)

print(f"Deploying all Snowpark apps in root directory {root_directory}")

original_dir = os.getcwd()
deployment_failures = []

# Walk the entire directory structure recursively
for (directory_path, directory_names, file_names) in os.walk(root_directory):
    # Get just the last/final folder name in the directory path
    base_name = os.path.basename(directory_path)

    # Skip any folders we want to ignore
    if base_name in ignore_folders:
        continue

    # An app.toml file in the folder is our indication that this folder contains
    # a snowcli Snowpark App
    if "app.toml" not in file_names:
        continue

    # Next determine what type of app it is
    if "local_connection.py" in file_names:
        app_type = "procedure"
    else:
        app_type = "function"

    # Finally deploy the app with the snowcli tool
    print(f"Found {app_type} app in folder {directory_path}")
    print(f"Calling snowcli to deploy the {app_type} app")

    try:
        os.chdir(directory_path)
    except OSError as e:
        print(f"Error: Failed to change to directory {directory_path}: {e}", file=sys.stderr)
        deployment_failures.append(directory_path)
        continue

    # snow login will update the app.toml file with the correct path to the snowsql config file
    try:
        subprocess.run(
            ["snow", "login", "-c", root_directory + "/config", "-C", "dev"],
            check=True,
        )
    except FileNotFoundError:
        print("Error: 'snow' CLI tool not found. Is snowcli installed?", file=sys.stderr)
        deployment_failures.append(directory_path)
        os.chdir(original_dir)
        continue
    except subprocess.CalledProcessError as e:
        print(f"Error: snow login failed for {directory_path} (exit code {e.returncode})", file=sys.stderr)
        deployment_failures.append(directory_path)
        os.chdir(original_dir)
        continue

    try:
        subprocess.run(
            ["snow", app_type, "create"],
            check=True,
        )
    except subprocess.CalledProcessError as e:
        print(f"Error: snow {app_type} create failed for {directory_path} (exit code {e.returncode})", file=sys.stderr)
        deployment_failures.append(directory_path)
        os.chdir(original_dir)
        continue

    os.chdir(original_dir)

if deployment_failures:
    print(f"\nDeployment failed for the following apps:", file=sys.stderr)
    for path in deployment_failures:
        print(f"  - {path}", file=sys.stderr)
    sys.exit(1)
