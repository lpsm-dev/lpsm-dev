import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import propose as p


class Publishing(unittest.TestCase):
    def setUp(self):
        original = Path.cwd()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, original)
        git_env = {key: os.environ.pop(key) for key in list(os.environ) if key.startswith("GIT_")}
        self.addCleanup(os.environ.update, git_env)
        os.chdir(temp.name)
        p.git("init", "-b", "main")
        p.git("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "--allow-empty", "-m", "base")
        self.env = dict(GITHUB_REPOSITORY="org/project", GITHUB_RUN_ID="42", GITHUB_REF="refs/heads/main",
                        GITHUB_SERVER_URL="https://github.com", GITHUB_SHA=p.git("rev-parse", "HEAD"))
        Path("CHANGELOG.md").write_text("release notes\n")
        Path("private.txt").write_text("not part of the commit\n")

    @patch("propose.api", return_value=[])
    def test_only_pushes_expected_files_and_branch(self, api):
        command = p.command
        pushes = []

        def execute(*args):
            if "push" in args:
                pushes.append(args[-1])
                return ""
            return command(*args)

        with patch("propose.command", side_effect=execute):
            p.propose("changelog", True, self.env)
            self.assertEqual(pushes, [])
            p.propose("changelog", False, self.env)
        self.assertEqual(pushes, ["HEAD:refs/heads/automation/changelog-42"])
        self.assertEqual(p.git("diff", "--name-only", "HEAD^", "HEAD"), "CHANGELOG.md")

    @patch("propose.api")
    def test_overlap_and_closed_pr(self, api):
        for prs in ([], [{"state": "open"}], [{"state": "closed", "merged_at": None}]):
            api.side_effect = [[{"ref": "refs/heads/automation/changelog-1"}], prs]
            with self.assertRaises(SystemExit):
                p.propose("changelog", True, self.env)

    @patch("propose.api", return_value=[])
    def test_rejects_mixed_changes_and_untrusted_inputs(self, api):
        with self.assertRaises(ValueError):
            p.propose("../files", False, self.env)
        with self.assertRaises(ValueError):
            p.propose("changelog", False, dict(self.env, GITHUB_REF="refs/heads/other"))
        p.git("add", "private.txt")
        with self.assertRaises(ValueError):
            p.propose("changelog", False, self.env)

    @patch("propose.api")
    def test_rejects_retained_or_older_run_numbers(self, api):
        for previous in (42, 43):
            api.side_effect = [[{"ref": f"refs/heads/automation/changelog-{previous}"}],
                               [{"state": "closed", "merged_at": "merged"}]]
            with self.assertRaises(SystemExit):
                p.propose("changelog", True, self.env)

    def test_fixture_ignores_an_inherited_git_dir(self):
        caller = Path(__file__).resolve().parents[3]
        git_dir = caller / ".git"
        if not git_dir.exists():
            self.skipTest("fixture isolation is checked from a git checkout")
        head = p.command("git", "-C", str(caller), "rev-parse", "HEAD")
        resolved = p.command("git", "-C", str(caller), "rev-parse", "--absolute-git-dir")
        previous = {key: os.environ.get(key) for key in ("GIT_DIR", "GIT_WORK_TREE")}
        os.environ["GIT_DIR"] = resolved
        os.environ["GIT_WORK_TREE"] = str(caller)
        try:
            self.setUp()
            self.assertEqual(p.command("git", "-C", str(caller), "rev-parse", "HEAD"), head)
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

    def test_workflows(self):
        workflows = Path(__file__).resolve().parents[2] / "workflows"
        for kind in ("metrics", "commits"):
            text = (workflows / (kind + ".yaml")).read_text()
            for required in ("kind: " + kind, "persist-credentials: false", "permissions: {}", "timeout-minutes:"):
                self.assertIn(required, text)
            for forbidden in ("git push", "[skip ci]", "METRICS_TOKEN", "&& 'commit'"):
                self.assertNotIn(forbidden, text)
        metrics = (workflows / "metrics.yaml").read_text()
        self.assertIn("65836723097537a54cd8eb90f61839426b4266b6", metrics)
        self.assertIn("scripts/run-metrics.sh", metrics)
        self.assertIn("/renders/metrics/github-metrics.svg", metrics)
        self.assertNotIn("ubuntu-latest", metrics)
        self.assertNotIn("lowlighter/metrics@", metrics)
        self.assertIn("actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce", metrics)
        runner = Path(__file__).resolve().parents[3] / "scripts/run-metrics.sh"
        script = runner.read_text()
        self.assertIn("PUPPETEER_SKIP_CHROMIUM_DOWNLOAD=true", script)
        self.assertIn("npm ci --omit=dev --ignore-scripts --no-audit --no-fund", script)
        self.assertIn("npm rebuild sharp --foreground-scripts", script)
        self.assertIn("INPUT_", script)
        self.assertIn("<default-value>", script)


if __name__ == "__main__":
    unittest.main()
