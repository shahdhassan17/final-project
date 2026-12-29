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

- **Only one person applies at a time.** Remote state is out of scope, so the state file
  is local: whoever runs `apply` owns `terraform.tfstate` and must not lose it mid-run.
- Everyone else runs `plan` only.
- One workspace per environment (`baseline`, `candidate`), and `env` goes into every
  resource name so the two never collide.
- Every experiment ends with `terraform destroy`. Never leave instances running overnight;
  they bill by the hour.
- Never commit `.env`, `*.tfstate`, `tfplan*` or any key. `.gitignore` covers them, but
  check `git status` before you push.

## Local setup

```bash
make install     # venv + deps + pre-commit hooks
make run         # API on http://127.0.0.1:8000
make test
make lint
```

Copy `.env.example` to `.env` and fill it in. `.env` is never committed.

## The tools

- Cost and security checks need `checkov` (`pip install checkov`) and `infracost`
  (see https://www.infracost.io/docs/#quick-start). Infracost needs a free API key in
  `INFRACOST_API_KEY`.
- Both work on plain `.tf` files, so you do not need an AWS account to develop them.
