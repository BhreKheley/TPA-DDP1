# Contributing to MakSi

Every member commits from their own laptop and GitHub account, so each contribution shows up under the right name on GitHub.

## One-time setup

```bash
git config user.name "Your Full Name"
git config user.email "the-email-on-your-github-account@example.com"
git config commit.template .gitmessage
```

GitHub only counts a commit as yours when `user.email` matches an email on your GitHub account (Settings → Emails).

## Workflow

1. Update `main`: `git switch main && git pull`.
2. Create a branch: `feat/<topic>`, `fix/<topic>`, or `docs/<topic>`.
3. Commit small, one change per commit.
4. Run the checks: `pip install -r requirements-dev.txt`, then `pytest` and `flake8 . --select=E9,F63,F7,F82`.
5. Push and open a pull request into `main`. Another member reviews it.
6. Merge with a merge commit, not squash, so every author's commits stay in the history.

## Commit messages

English, [Conventional Commits](https://www.conventionalcommits.org/) style. The template in `.gitmessage` shows the format when you run `git commit` without `-m`.

```
<type>(<scope>): <summary in the imperative, no period>
```

| type | use for |
| --- | --- |
| `feat` | a new feature users can see |
| `fix` | a bug fix |
| `refactor` | code change with no behavior change |
| `test` | tests only |
| `docs` | README, docs/ |
| `style` | CSS and visual changes |
| `chore` / `ci` | dependencies, config, deploy, GitHub Actions |

Scopes: `core`, `app`, `ui`, `data`, `brand`, `deps`, `deploy`, `docs`.

All commit messages are in English.
