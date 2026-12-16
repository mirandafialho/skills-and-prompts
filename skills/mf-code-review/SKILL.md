---
name: mf-code-review
description: Review code changes like a senior engineer — bugs, security, performance, conventions, tests and tech debt — for Laravel/PHP, Vue 3, vanilla JavaScript/TypeScript and Node.js projects, then post the review as GitHub PR comments. Use this whenever the user asks to review, check, audit or "take a look at" a PR, a branch, a diff, staged or uncommitted changes, or asks "is this ready to merge?", "anything wrong with my changes?", "revisa esse PR", even if they never say "code review". Also use it before opening a PR or committing when the user wants a second pair of eyes.
---

# Code Review

A base review workflow meant to be shared across many repositories. It stays generic on purpose: anything specific to one project (naming rules, tenancy model, folders not to touch) lives in that project's own overlay file, which this skill reads at step 2.

The goal of a review is to find the problems a careful senior teammate would catch, and to say nothing else. A review with three real findings is worth more than one with thirty where the three are buried. Every finding should be something the author would want to know before merging.

## 1. Work out the scope

Pick what to review from what the user said. If they did not say:

1. If there are uncommitted or staged changes, review those (`git diff --cached` and `git diff`).
2. Otherwise, if the current branch has an open PR (`gh pr view --json number,title,body,baseRefName,headRefName,url`), review that PR.
3. Otherwise, review the current branch against its base.

How to get each diff:

- **PR by number:** `gh pr view <n> --json number,title,body,baseRefName,headRefName,url,files` and `gh pr diff <n>`. If the PR is not checked out locally, `gh pr checkout <n>` only with the user's OK, since it changes their working tree; otherwise read files with `gh api repos/{owner}/{repo}/contents/<path>?ref=<headRefName>`.
- **Branch vs base:** find the base (`main`, `master` or `develop`; prefer the one the remote's HEAD points to: `git symbolic-ref refs/remotes/origin/HEAD`), then `git diff $(git merge-base HEAD <base>)...HEAD`. Use the merge base so changes that landed on the base branch afterwards don't show up as the author's.
- **Staged/uncommitted:** `git diff --cached` for staged, `git diff` for unstaged; say which one(s) you reviewed.

Note the size. For a very large diff (roughly 1,500+ changed lines), tell the user, review the riskiest areas first (auth, money, data writes, migrations, public endpoints), and say what got less attention. Skip generated and vendored files (`vendor/`, `node_modules/`, lock files, `public/build/`, `dist/`, `build/`, `coverage/`, compiled assets) unless the change is suspicious in itself, such as a lock file changing with no matching manifest change.

## 2. Load project context

Before judging anything, learn how this project does things, because a "problem" is often just the house style.

- Read `CLAUDE.md` (root and any in changed directories) and `.claude/review-rules.md` if they exist. The overlay file's rules **override** the checklists in this skill: if it says "we use `$guarded = []` with FormRequest validation everywhere", don't flag mass assignment on that basis.
- Check versions where they change the advice: `composer.json` (Laravel and PHP version, Pest vs PHPUnit, Larastan/PHPStan level), `package.json` (Vue version, TypeScript, Pinia, Vitest/Jest, ESLint config; for Node, `engines` or `.nvmrc` and `"type": "module"`), `tsconfig.json` (`strict` and related flags).
- Read the PR title and body, linked issue and commit messages to understand **intent**. Review the change against what it is trying to do: a correct implementation of the wrong behaviour is a finding.
- For a PR, find the linked issue (`gh pr view <n> --json closingIssuesReferences`, or an issue referenced in the body) and read it with its comments (`gh issue view <issue> --json title,body,comments`). Its **acceptance criteria** are the bar the change is reviewed against: a criterion the change doesn't meet is a finding. If there is no linked issue, review against the PR description and say so in the review.

If the repo has no overlay file, the review still works; at the end, offer to create one from `references/project-rules-template.md`.

## 3. Load the matching checklists

Read only what the diff touches:

- `*.php`, `routes/`, `database/migrations/`, `config/`, Blade views → `references/laravel.md`
- Any JavaScript or TypeScript (`*.js`, `*.mjs`, `*.cjs`, `*.ts`, `*.tsx`, `*.mts`, `*.cts`, `<script>` in `*.vue`), frontend or backend → `references/javascript-typescript.md`
- `*.vue`, and frontend code in a Vue app (components, composables, Pinia stores) → `references/vue-ts.md`
- Server-side or CLI JS/TS on Node.js (servers, API routes, workers, scripts, `bin/`), and `package.json` dependency changes → `references/nodejs.md`

A Node API in TypeScript gets both `javascript-typescript.md` and `nodejs.md`; a Vue component gets `javascript-typescript.md` and `vue-ts.md`.

The checklists are reminders of what tends to go wrong, not a list to tick off in the output.

## 4. Review

Read the changed hunks, then open the surrounding file whenever a hunk can't be judged alone: a changed function's callers, the model behind a query, the policy behind a controller, the component that passes a prop. Many real bugs live in the interaction between changed and unchanged code, so use `grep`/`rg` to follow call sites.

Look at, in roughly this order of importance:

1. **Correctness:** does it do what the PR says? Edge cases: null/empty, zero, duplicates, timezones, concurrency, partial failure, retries.
2. **Security:** authorization (can user A reach user B's data?), input validation, injection, mass assignment, XSS, secrets, data leaking through API responses or logs.
3. **Performance:** queries in loops, N+1, missing indexes for new filters, unbounded queries, heavy work in a request that belongs in a queue, needless re-renders or deep watchers.
4. **Maintainability and tests:** missing tests for new behaviour or for the bug being fixed, duplication of an existing helper, misleading names, dead code, a new TODO that should be an issue, tech debt the change adds.

What to leave out, because it is noise:

- Anything a linter or formatter in the repo already enforces.
- Pure preference ("I'd name this differently") unless the name is actually misleading.
- Problems in code the change did not touch. If you notice a serious pre-existing issue, mention it once in the summary as pre-existing, not as a finding against this change.

## 5. Verify before reporting

For each candidate finding, try to prove it wrong before keeping it: check whether a middleware, policy, global scope, FormRequest, cast or parent component already handles it. Drop what you can't support. If a finding depends on something you couldn't see (a config value, a different service), keep it only if it matters, and say what you assumed.

If the project has fast checks available, you may run them on the changed files and fold real failures into the review: `php artisan test --filter=...`, `vendor/bin/pest <file>`, `vendor/bin/phpstan analyse <files>`, `npx vue-tsc --noEmit` or `npx tsc --noEmit`, `npx eslint <files>`, `npx vitest run <file>`, `npx jest <file>`, `node --test <file>`. Ask first if they need a database, Docker, or take long.

## 6. Classify

Give each finding one severity:

- **blocker:** will break production, lose or leak data, or open a security hole. Must be fixed before merge.
- **major:** a real bug or risk in a plausible scenario, or a missing test for critical behaviour. Should be fixed before merge.
- **minor:** a smaller issue worth fixing: edge case, maintainability, small performance cost.
- **nit:** optional polish. Keep these few; drop them entirely if there are already many higher findings.

And one category: `correctness`, `security`, `performance`, `tests`, `maintainability`, or `convention`.

## 7. Present the draft review in chat

Always show the review to the user before anything goes to GitHub. For a PR, include the decision you recommend:

- **APPROVE** if there are no blocking findings and you had enough context to assess the change. Non-blocking findings go in the review as suggestions.
- **REQUEST_CHANGES** if there is a confirmed blocker. Each blocker cites the file and line, describes the affected scenario and suggests the smallest fix.
- **COMMENT** if essential context is missing. Say what could not be verified. Do not approve or request changes based on a guess.

Keep findings separate from questions and optional suggestions, so the author can tell what must change. Use this shape:

```
## Review: <PR title or "branch <name> vs <base>" or "staged changes">
<1–3 sentences: what the change does, and your overall verdict — e.g. "Good to merge after the two majors below." / "Needs changes: one blocker.">
Decision: <APPROVE | REQUEST_CHANGES | COMMENT> — <one-line rationale>   (PRs only)
Reviewed against: <linked issue #n and its acceptance criteria | the PR description, no linked issue>

### Findings
1. **[blocker · security]** `app/Http/Controllers/DealController.php:42`
   <What is wrong, in one or two sentences. Why it matters: the concrete scenario where it breaks.>
   Suggested fix: <short explanation or code>

2. ...

### Pre-existing (not caused by this change)
- <only if worth mentioning>

### Not reviewed / assumptions
- <files skipped, things you couldn't verify>
```

Order findings by severity, then by file. Use the language the user writes in, unless the PR description and existing review comments are in another language; then write the PR comments in that language (a PR written in Portuguese gets comments in Portuguese).

If there are no findings, say so plainly and briefly. Don't invent nits to fill the space.

## 8. Post to the PR (after the user confirms)

Posting is visible to the whole team, so only post after the user says to, and only what they approved (they may drop or edit findings first). If there is no PR yet (branch or staged review), keep the review in chat and offer to post it once a PR exists.

Post one review with inline comments, using `gh api` and a JSON payload file so that code and quotes survive intact:

```bash
gh api repos/{owner}/{repo}/pulls/<n>/reviews \
  --method POST \
  --input review.json
```

```json
{
  "commit_id": "<head SHA from: gh pr view <n> --json headRefOid -q .headRefOid>",
  "event": "<the decision the user approved>",
  "body": "<the summary and decision rationale, plus findings that can't be placed on a diff line>\n\n---\n<sub>Generated by an AI assistant.</sub>",
  "comments": [
    {
      "path": "app/Http/Controllers/DealController.php",
      "line": 42,
      "side": "RIGHT",
      "body": "**[blocker · security]** ...\n\n```suggestion\n$deal = $request->user()->deals()->findOrFail($id);\n```"
    }
  ]
}
```

Rules that keep the API call from failing or misleading:

- `line` must be a line that appears in the PR diff on the `RIGHT` side (an added or context line in the new file). For multi-line ranges add `start_line`. A finding about a line outside the diff goes into `body` instead.
- Use a ```` ```suggestion ```` block only when the replacement is exact and complete for the lines the comment covers, because GitHub lets the author apply it with one click.
- Set `event` to the decision from step 7, or to the one the user chose instead. GitHub refuses `APPROVE` and `REQUEST_CHANGES` on your own PR; in that case post with `COMMENT` and put the decision in the body.
- Translate the footnote in `body` into the review's language. It marks the review as AI-generated, since it is posted under the user's account.
- Post one review per run. Don't edit code or merge the PR.
- After posting, give the user the review URL from the response (`html_url`).

If `gh` isn't authenticated, the repo isn't on GitHub, or the review can't be submitted, say so and leave the decision and review in chat, ready to paste.
