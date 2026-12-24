# Local checks

Install Task, Lefthook, Gitleaks, Python 3, Node.js, yamllint and actionlint on PATH.

Review existing Git hooks first. Preserve personal scripts and retire any
old framework launcher before running `task setup` in this checkout.
Run `lefthook validate` and `lefthook run pre-commit` to test the install.

`task staged` checks whitespace and secrets in the index. Lefthook adds
file checks on commit, checks the commit message and runs `task check`
before push. File linters read the working copy of staged paths.
Use `task gate:changed` to check the branch diff and run all tests.
