import sys
import os
import subprocess

ignore_folders = ['__pycache__', '.ipynb_checkpoints']

if len(sys.argv) != 2:
    print("Root directory is required")
    exit()

root_directory = os.path.realpath(sys.argv[1])
if not os.path.isdir(root_directory):
    print(f"Error: {root_directory} is not a valid directory")
    exit(1)
print(f"Deploying all Snowpark apps in root directory {root_directory}")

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
    config_path = os.path.join(root_directory, "config")
    subprocess.run(
        ["snow", "login", "-c", config_path, "-C", "dev"],
        cwd=directory_path,
        check=True,
    )
    subprocess.run(
        ["snow", app_type, "create"],
        cwd=directory_path,
        check=True,
    )
