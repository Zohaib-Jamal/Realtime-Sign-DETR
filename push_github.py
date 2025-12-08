import os
import subprocess
import sys

def run_command(command, check=True):
    """Run a shell command."""
    print(f"Running: {command}")
    try:
        subprocess.run(command, check=check, shell=True)
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {e}")
        # Don't exit immediately allows for some graceful failures (like remote already existing)

def main():
    print("=== Push Code to GitHub (Data Excluded) ===")
    print("This script will push your code and DVC metadata to GitHub.")
    print("Your actual images/labels are stored in S3 and referenced by DVC files.")
    
    # 1. Ask for Credentials
    gh_user = input("Enter GitHub Username: ").strip()
    gh_token = input("Enter GitHub Personal Access Token: ").strip()
    repo_url = input("Enter Repository URL (https://github.com/...): ").strip()
    branch = input("Enter Branch Name [default: feature/dvc-pipeline]: ").strip() or "feature/dvc-pipeline"

    if not all([gh_user, gh_token, repo_url]):
        print("Error: Missing required GitHub details.")
        sys.exit(1)

    # 2. Configure Remote
    # Construct authed URL
    if "https://" in repo_url:
        clean_url = repo_url.replace("https://", "")
        auth_url = f"https://{gh_user}:{gh_token}@{clean_url}"
    else:
        auth_url = f"https://{gh_user}:{gh_token}@{repo_url}"
    
    print("\nConfiguring git remote 'origin'...")
    # Remove existing origin if present
    try: 
        subprocess.run("git remote remove origin", shell=True, check=False, stderr=subprocess.DEVNULL)
    except: pass
    
    run_command(f"git remote add origin {auth_url}")

    # 3. Checkout, Add, Commit, Push
    print(f"\nPreparing to push to branch: {branch}")
    
    # Create or switch branch
    run_command(f"git checkout -b {branch} || git checkout {branch}")
    
    # Add files (Gitignore excludes data/images)
    run_command("git add .")
    
    # Commit
    msg = "Update DVC pipeline and code"
    run_command(f'git commit -m "{msg}" || echo "Nothing to commit"')
    
    # Push
    print(f"Pushing to GitHub...")
    run_command(f"git push -u origin {branch}")

    print("\n=== Success! ===")
    print(f"Code pushed to {repo_url} on branch {branch}.")
    print("NOTE: To retrieve data on another machine, clone this repo and run:")
    print("  python -m dvc pull")

if __name__ == "__main__":
    main()
