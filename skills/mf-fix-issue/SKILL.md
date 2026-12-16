---
name: mf-fix-issue
description: "Fix a GitHub issue on the right branch. Find the root cause, reproduce it with a failing test where possible, make the smallest change that fixes it within the issue's scope, and run the repository's tests, linters and build. Use when the user asks to fix, solve, resolve or implement an issue or bug (\"fix #123\", \"work on this issue\", \"can you solve this bug?\", \"resolve a issue 123\"). It does not commit, push, open a PR or comment unless asked. To investigate without changing code, use mf-analyze-bug instead."
---

# Fix the Issue

The goal is the smallest correct change that fixes the root cause, with a test that proves it. A fix that also refactors nearby code, or that treats the symptom, is harder to review and riskier to ship. When the issue doesn't give enough to fix it safely, stopping and explaining is the right result, not a failure.

## 1. Identify the issue

- **Issue:** from the user's message, a pasted URL, or the current branch name (such as `fix/123-...`). If none is clear, ask.
- **Repository:** from the URL, or `gh repo view --json nameWithOwner -q .nameWithOwner`.

## 2. Read before editing

- **The issue, with every comment:** `gh issue view <n> --json title,body,labels,comments,url`. Include linked issues and any acceptance criteria.
- **An earlier analysis:** if one exists, from mf-analyze-bug in this conversation or as a comment on the issue, use it as a starting point. Check its claims against the code before relying on them.
- **The repository's instructions and contribution guidelines:** `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`. Note the branch naming rules, the test and lint commands, and any rules about what not to touch.

## 3. Get on the right branch

1. Run `git status` and note any uncommitted changes. They are not yours to lose: never stash, reset, discard or overwrite them without asking.
2. Run `git fetch`, and work out which branch this issue belongs on, following the repository's branch conventions:
   - If you are already on it, check that it is up to date with its remote (`git status -sb`). If it is behind, fast-forward it with `git pull --ff-only`.
   - If a branch for this issue already exists (`gh issue develop --list <n>`, or a local or remote branch whose name has the issue number), switch to it.
   - Otherwise, create one from the up-to-date base branch, named by the conventions.
3. If switching branches would carry over or conflict with uncommitted changes, stop and ask the user how to handle them.

## 4. Find the root cause

Trace the reported behavior through the code to the cause, not just to where it shows. When possible, reproduce the problem first, ideally as a failing test in the project's test framework that captures the expected behavior. A failing test you then make pass is the strongest evidence the fix works.

Stop and explain what you found, without changing code, if:

- the issue is unclear about what should happen;
- you cannot reproduce the problem or find a cause that explains it;
- the expected behavior in the issue conflicts with the current code, the documentation or existing tests.

## 5. Make the fix

- Change the least code that fixes the root cause, within the scope of the issue.
- Do not refactor unrelated code, rename things or add features the issue does not ask for. If you notice another problem, mention it in the summary instead of fixing it.
- Follow the code style and patterns already used around the change.
- Add or update tests for the changed behavior.

## 6. Verify

Run the checks the repository defines for this kind of change: the relevant tests, the linters and static analysis, and the build. Find them in the instructions, in `composer.json` or `package.json` scripts, in a `Makefile`, or in the CI workflow files under `.github/workflows/`. Start with the tests closest to the change, then widen. Ask first if a check needs a database, Docker or a long run.

If a check fails, work out whether your change caused it. Fix what you caused. Report failures that were already there without fixing them.

## 7. Summarize

Tell the user:

- **Root cause:** what was wrong and why, with file and line references.
- **Change:** what you changed and why this is the right place to change it.
- **Verification:** which tests and checks you ran and their results, including the test that reproduces the bug.
- **Not verified or out of scope:** anything you couldn't check, and related problems you noticed but left alone.

Do not commit, push, open a PR or comment on the issue unless the user asks.
