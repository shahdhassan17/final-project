# Contributing

Five people, ten days. These rules exist so we do not lose a day to merge pain.

## Branches

`main` is protected: no direct pushes, everything goes through a pull request.

```
feat/<task-id>-<short-name>     feat/I05-security-report
fix/<task-id>-<short-name>      fix/I02-sg-port
docs/<short-name>               docs/api-contracts
```

Use the task ID from the implementation plan in the branch name, so review and the final
report stay traceable.

## Pull requests

- One task per PR. If a PR touches two tasks, it gets two reviews and two chances to break.
- Keep it under about 400 changed lines where you can.
- The description says which task ID, what changed, and how you tested it.
- CI must be green (lint + tests). Get one review from someone outside your track.
- Squash merge. Delete the branch.

## Commits

Conventional prefixes: `feat:`, `fix:`, `docs:`, `test:`, `chore:`, `refactor:`.
Example: `feat(I05): block plans with SSH open to 0.0.0.0/0`

## Terraform and AWS

- **Only one person applies at a time.** Per the spec (Phase 2, §8.8), live
  applies use remote state with locking and encryption; until that is
  configured, local state is only for `plan`/validation work, whoever runs
  `apply` owns `terraform.tfstate`, and nothing is applied to real AWS
  without an approval bound to the exact plan hash.
- Everyone else runs `plan` only.
- One workspace per environment (`baseline`, `candidate`), and `env` goes into every
  resource name so the two never collide.
- Every experiment ends with `terraform destroy`. Never leave instances running overnight;
  they bill by the hour.
- Never commit `.env`, `*.tfstate`, `tfplan*` or any key. `.gitignore` covers them, but
  check `git status` before you push.

## Local setup

Python and dependencies are managed by [uv](https://docs.astral.sh/uv/)
(workspace root, Python 3.12 pinned in `.python-version`, exact versions in
`uv.lock`). There are no `requirements.txt` files any more.

```bash
uv sync --all-packages   # venv + all member deps (backend + demo-app)
uv run pytest
uv run ruff check .
make run         # uv run uvicorn app.main:app --app-dir backend --reload
```

`make install` additionally installs the pre-commit hooks. On Windows use
the `uv …` commands directly in PowerShell. Copy `.env.example` to `.env`
and fill it in. `.env` is never committed.

## The tools

- Cost and security checks need `checkov` and `infracost` as external
  binaries (not uv dependencies); run `make infra-check` to verify.
  Infracost needs a free API key in `INFRACOST_API_KEY`.
- Both work on plain `.tf` files, so you do not need an AWS account to develop them.
