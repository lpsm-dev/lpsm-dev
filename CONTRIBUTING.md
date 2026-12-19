# Contributing to lpsm-dev

Edit the biography and projects in `data/profile.json`. Run `task render` and include both generated files. Use synthetic data in the cost example and keep it runnable without credentials.

## Local checks

Use Node.js 22+, Task v3, Lefthook v2 and Gitleaks v8.30 or newer. Review `lefthook.yml` before installing hooks. If you already manage Git hooks, check your existing setup first. Running `task check` manually does not require hook installation.

| Command | When to use it |
| --- | --- |
| `task hooks` | Install the repository hooks once per checkout |
| `task staged` | Before committing, check staged whitespace and scan the index for secrets |
| `task test` | Check the generated profile and run all four policy examples. |
| `task check` | Before pushing, check unstaged whitespace, staged changes and project tests |

The staged scan covers only the index. Review the full diff before opening a pull request.

## Pull requests

1. Branch from the latest main. Keep each change focused.
2. Use a Conventional Commit subject such as `docs: clarify local setup`.
3. Include the motivation, expected behavior, checks run and any untested paths. Use sanitized examples.
4. Request review before merging. English and Portuguese contributions are welcome.

## Security reports

Use the repository’s [private reporting page](https://github.com/lpsm-dev/lpsm-dev/security/advisories/new) if enabled. Otherwise ask the maintainer for a private channel without posting sensitive details. If a credential was exposed, revoke it before sharing a redacted report.

[Notas de configuração em português](CONTRIBUTING.pt-BR.md)
