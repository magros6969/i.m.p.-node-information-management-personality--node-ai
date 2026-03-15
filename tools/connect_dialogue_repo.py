import argparse
import os
import shutil
import subprocess

def main():
    parser = argparse.ArgumentParser(description="Connect or clone a dialogue repository for I.M.P-Node.")
    parser.add_argument("target", help="Local folder path or git URL.")
    parser.add_argument("--dest", default="external_dialogue_repo", help="Destination folder for git clone mode.")
    args = parser.parse_args()

    target = args.target
    if os.path.isdir(target):
        print(f"Local dialogue repository ready: {os.path.abspath(target)}")
        return

    if target.startswith("http://") or target.startswith("https://") or target.endswith(".git"):
        if os.path.isdir(args.dest):
            subprocess.run(["git", "-C", args.dest, "pull"], check=True)
        else:
            subprocess.run(["git", "clone", target, args.dest], check=True)
        print(f"Repository cloned into: {os.path.abspath(args.dest)}")
        return

    raise SystemExit("Target was neither a local folder nor a git URL.")

if __name__ == "__main__":
    main()