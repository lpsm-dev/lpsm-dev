"""Produce one immutable branch. Only the private App opens pull requests."""
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlencode

FILES = {
    "changelog": ("CHANGELOG.md",),
    "commits": ("README.md", "data/commits.json"),
    "metrics": ("metrics/github-metrics.svg",),
}


def command(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=120).stdout.strip()


def git(*args):
    return command("git", *args)


def api(path):
    return json.loads(command("gh", "api", path))


def pending(repo, kind, run):
    prefix = "heads/automation/" + kind + "-"
    refs = api(f"repos/{repo}/git/matching-refs/{prefix}")
    runs = [int(m[1]) for item in refs
            if (m := re.fullmatch("refs/" + prefix + r"([1-9][0-9]{0,19})", item["ref"]))]
    if not runs:
        return False
    if int(run) <= max(runs):
        raise SystemExit("Start a fresh run instead of replaying an old update")
    head = repo.split("/")[0] + ":" + prefix.removeprefix("heads/") + str(max(runs))
    query = urlencode({"state": "all", "head": head, "base": "main"})
    prs = api(f"repos/{repo}/pulls?" + query)
    return not prs or any(p["state"] == "open" or
                          (kind == "changelog" and not p["merged_at"]) for p in prs)


def propose(kind, preflight, env):
    repo, run, sha = env["GITHUB_REPOSITORY"], env["GITHUB_RUN_ID"], env["GITHUB_SHA"]
    if (kind not in FILES or not re.fullmatch("[A-Za-z0-9-]+/[A-Za-z0-9._-]+", repo)
            or not re.fullmatch("[1-9][0-9]{0,19}", run) or not re.fullmatch("[0-9a-f]{40}", sha)
            or env["GITHUB_REF"] != "refs/heads/main" or env["GITHUB_SERVER_URL"] != "https://github.com"
            or git("rev-parse", "HEAD") != sha):
        raise ValueError("Expected an unchanged main checkout and a fixed file set")
    if pending(repo, kind, run):
        if kind == "changelog":
            raise SystemExit("Merge the previous changelog PR before publishing another release")
        print("An update of this type already awaits review")
        return
    if preflight:
        return
    paths = FILES[kind]
    if kind == "changelog" and not Path(paths[0]).exists():
        return
    for name in paths:
        path = Path(name)
        if (path.resolve() != Path.cwd() / path or not path.is_file()
                or not 0 < path.stat().st_size <= 10_000_000):
            raise ValueError("Expected a regular generated file")
    if git("diff", "--cached", "--name-only"):
        raise ValueError("The checkout already has staged files")
    git("add", "--", *paths)
    changed = set(git("diff", "--cached", "--name-only").splitlines())
    if not changed:
        print("No generated changes")
        return
    if not changed <= set(paths):
        raise ValueError("Unexpected staged files")
    git("diff", "--cached", "--check")
    git("-c", "user.name=github-actions[bot]", "-c",
        "user.email=41898282+github-actions[bot]@users.noreply.github.com",
        "commit", "-m", f"chore({kind}): refresh generated content")
    ref = f"refs/heads/automation/{kind}-{run}"
    git("-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
        "push", f"https://github.com/{repo}.git", "HEAD:" + ref)
    print("Queued for review:", ref)


if __name__ == "__main__":
    try:
        propose(os.environ["KIND"], os.environ["PREFLIGHT"] == "true", os.environ)
    except subprocess.SubprocessError:
        raise SystemExit("Git or GitHub request failed. Check the checkout, generated diff and permissions.") from None
