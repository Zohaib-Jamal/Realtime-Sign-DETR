import os
import subprocess
import sys

def run_command(command, check=True):
    """Run a shell command, trying 'dvc' then 'python -m dvc'."""
    print(f"Running: {command}")
    
    # Try running normally
    try:
        subprocess.run(command, check=check, shell=True)
    except subprocess.CalledProcessError:
        # If it failed, check if it was a dvc command and try with python -m dvc
        if command.strip().startswith("dvc "):
            print("Command failed. Retrying with 'python -m dvc'...")
            new_cmd = command.replace("dvc ", f'"{sys.executable}" -m dvc ', 1)
            try:
                subprocess.run(new_cmd, check=check, shell=True)
            except subprocess.CalledProcessError as e2:
                 print(f"Error running command: {e2}")
                 sys.exit(1)
        else:
             print(f"Error running command.")
             sys.exit(1)


def main():
    print("=== DVC with AWS S3 Setup Script ===")
    print("This script will configure your DVC remote storage to use AWS S3.")
    
    # 1. Ask for Credentials
    access_key = input("Enter AWS Access Key ID: ").strip()
    secret_key = input("Enter AWS Secret Access Key: ").strip()
    region = input("Enter AWS Region (e.g., us-east-1) [default: us-east-1]: ").strip()
    if not region:
        region = "us-east-1"
    bucket_name = input("Enter S3 Bucket Name (e.g., my-dvc-dataset): ").strip()
    
    missing = []
    if not access_key: missing.append("AWS Access Key ID")
    if not secret_key: missing.append("AWS Secret Access Key")
    # region has default, so no check needed
    if not bucket_name: missing.append("S3 Bucket Name")

    if missing:
        print(f"Error: Missing required fields: {', '.join(missing)}")
        sys.exit(1)

    s3_url = f"s3://{bucket_name}"

    print(f"\nConfiguration Target: {s3_url}")
    print(f"Region: {region}")
    
    confirm = input("Proceed with configuration? (y/n): ").lower()
    if confirm != 'y':
        print("Aborted.")
        sys.exit(0)

    # 2. Add Remote (if not exists)
    remote_name = "myremote"
    
    # Check if remote exists
    existing_remotes = subprocess.getoutput("dvc remote list")
    if remote_name in existing_remotes:
        print(f"Remote '{remote_name}' already exists. Modifying it.")
        run_command(f"dvc remote modify {remote_name} url {s3_url}")
    else:
        print(f"Adding new remote '{remote_name}'.")
        run_command(f"dvc remote add -d {remote_name} {s3_url}")

    # 3. Configure Credentials (Local config, not committed to git)
    print("Configuring credentials (local only)...")
    run_command(f"dvc remote modify --local {remote_name} access_key_id {access_key}")
    run_command(f"dvc remote modify --local {remote_name} secret_access_key {secret_key}")
    run_command(f"dvc remote modify --local {remote_name} region {region}")

    print("\n=== Success! ===")
    print(f"DVC remote '{remote_name}' configured to {s3_url}.")
    print("You can now run 'dvc push' to upload data to S3.")
    print("Run 'dvc repro' to execute the pipeline.")

if __name__ == "__main__":
    main()
