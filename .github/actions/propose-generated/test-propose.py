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

    def test_workflows(self):
        workflows = Path(__file__).resolve().parents[2] / "workflows"
        for kind in ("metrics", "commits"):
            text = (workflows / (kind + ".yaml")).read_text()
            for required in ("kind: " + kind, "persist-credentials: false", "permissions: {}", "timeout-minutes:"):
                self.assertIn(required, text)
            for forbidden in ("git push", "[skip ci]", "METRICS_TOKEN", "&& 'commit'"):
                self.assertNotIn(forbidden, text)


if __name__ == "__main__":
    unittest.main()
