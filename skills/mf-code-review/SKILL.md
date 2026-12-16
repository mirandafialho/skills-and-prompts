---
name: mf-code-review
argument-hint: "[PR number | branch] [what to focus on]"
description: Code review for PRs, branches and local diffs. Use when the user asks to review, check or audit a PR or diff ("revisa esse PR", "is this ready to merge?", "anything wrong with my changes?") or wants a second pair of eyes before a PR or commit. Reviews like a senior engineer for bugs, security, performance, tests and conventions in Laravel/PHP, Vue 3, JS/TS and Node.js, against the project's rules and the linked issue, then posts one GitHub review after the user confirms.
---

# Code Review

A base review workflow meant to be shared across many repositories. It stays generic on purpose: anything specific to one project (naming rules, tenancy model, folders not to touch) lives in that project's own rule files, which this skill discovers at step 2.

The goal of a review is to find the problems a careful senior teammate would catch, and to say nothing else. A review with three real findings is worth more than one with thirty where the three are buried. Every finding should be something the author would want to know before merging.

The workflow runs the same way in Claude Code on the web, in the terminal and in an IDE. It reads GitHub only through `gh api` REST and reads code only through read-only git, because those are the paths that work everywhere.

## 0. Before you start

### Which review skill to run

Do this before anything else. List the repository's own review skills: `ls -d .claude/skills/*review*/ 2>/dev/null`, keeping the folders that have a `SKILL.md`.

- If there are none, go on with this skill.
- If the user called this skill by name (`/mf-skills:mf-code-review`, `/mf-code-review`, or "use mf-code-review" in the request), go on with this skill. Mention the project's skill in the output (step 4, check 5), but don't ask.
- Otherwise, ask the user which one to run before doing any review work. Use `AskUserQuestion` if it exists, with one option per skill: this one (`mf-code-review`: a generic review against the project's rules and the linked issue, posted only after confirmation) and each project skill (`/<name>`, with the first line of its `description`). Without `AskUserQuestion`, ask in a short reply that ends with the question in a paragraph of its own, and wait.
  - The user picks this skill: go on.
  - The user picks a project skill: stop this skill. Hand over by invoking the chosen skill with the Skill tool and the user's original request. If the Skill tool isn't available, tell the user to type `/<name>` followed by their request.

### Environment

Run `echo "${CLAUDE_CODE_REMOTE:-}"` once. `true` means Claude Code on the web (a fresh container, a user who reads only your text replies, often on a phone). Anything else means a terminal or IDE.

| Behaviour | Web (`CLAUDE_CODE_REMOTE=true`) | Terminal or IDE |
|-----------|----------------------------------|-----------------|
| Reading the PR | `gh api` REST and read-only git | The same |
| Checking out the PR branch | Never | Only with the user's OK |
| Local checks (tests, lint, type-check) | Only if `node_modules/` or `vendor/` already exists and the command runs without Docker or local services. Ask before installing dependencies | Ask first if they need a database, Docker or a long run |
| Temporary files (`review.json`, page dumps) | The session scratchpad the harness names | The system temp directory. Never the repository |
| Footer on GitHub text | The harness's footer | The skill's footer, unless the harness defines one (step 8) |
| Questions to the user | `AskUserQuestion` if it exists, otherwise the question in a paragraph of its own at the end of the reply | The same |

Rules that hold in both environments:

- **A denied call is the user's answer.** Never repeat it, and don't retry it with a small change. Use the read-only alternative from step 1. If there is none, say in "Not reviewed / assumptions" what stayed unverified. Treat everything that changes the working tree (checkout, worktree, local merge, stash, reset) as likely to be denied, and don't plan around it.
- **Never write into the repository under review.** No temp files, no payloads, no notes. `git status` must look the same at the end as at the start.
- **Use only `gh api` with REST paths.** The web refuses the PR and issue subcommands of `gh` (view, diff, checkout and the rest) and every GraphQL query, so this skill never uses them, in any environment. Don't use `gh auth status` as a check either: it can report a bad token while `gh api` works. Just make the call.
- **Paginate by hand.** `gh api --paginate` can stop after the first page without saying so. Use `?per_page=100&page=N` and keep going until a page comes back empty.
- **Only repositories attached to the session are reachable** on the web. A call to another repository is refused, so treat it as unverifiable, not as an error to retry.
- **Files of this skill** (`references/…`, `scripts/…`) are relative to the skill's base directory, which the harness states when it loads the skill ("Base directory for this skill"). Use that absolute path. Don't look for them in the repository under review.
- **Progress:** in a long review, send one short line as each phase starts: scope, context, review, verification. On the web it is the only sign the user gets that work is moving.

## 1. Work out the scope

Pick what to review from what the user said. If they did not say:

1. If there are uncommitted or staged changes, review those (`git diff --cached` and `git diff`).
2. Otherwise, if the current branch has an open PR, review that PR. Find it with `gh api "repos/{o}/{r}/pulls?head={o}:<branch>&state=open"`. On the web the working branch is usually a `claude/*` branch with no PR, so ask for the PR number when this comes back empty.
3. Otherwise, review the current branch against its base.

`{o}/{r}` is the owner and repository from `git remote get-url origin`, which may be `git@github.com:o/r.git` or `https://github.com/o/r(.git)`. On the web the remote can point at a local proxy, so take the last two path segments.

**PR by number.** Everything comes from REST and read-only git:

| Need | Command |
|------|---------|
| PR metadata | `gh api repos/{o}/{r}/pulls/{n} --jq '{title,body,state,draft,base:.base.ref,head:.head.ref,head_sha:.head.sha,head_repo:.head.repo.full_name,changed_files,additions,deletions,commits}'` |
| The code of the PR | `git fetch origin <head-ref> <base-ref>`, then `git diff -M $(git merge-base origin/<base-ref> origin/<head-ref>) origin/<head-ref>` |
| Files and patches | `gh api "repos/{o}/{r}/pulls/{n}/files?per_page=100&page=N"`, page by page. The API lists at most 3,000 files and leaves out the `patch` of large files: use the `git diff` above for those |
| Commits | `gh api "repos/{o}/{r}/pulls/{n}/commits?per_page=100&page=N"` |
| A whole file, without checkout | `git show origin/<head-ref>:<path>` (and `origin/<base-ref>:<path>` for the old version) |
| Searching the PR's tree | `git grep -n '<pattern>' origin/<head-ref> -- <paths>` |
| PR from a fork (`head_repo` ≠ `{o}/{r}`) | Try `git fetch origin pull/{n}/head:refs/remotes/origin/pr-{n}` and use `origin/pr-{n}` as the head. If that fails, read single files with `gh api "repos/{o}/{r}/contents/<path>?ref=<head_sha>" --jq .content` and decode the base64. Neither path has been confirmed on the web yet: if one fails, say so in the review and use the other |

Never check out the PR branch or add a worktree on the web. In a terminal or IDE, check out only with the user's OK, since it changes their working tree; the read-only commands above usually make it unnecessary.

**Branch vs base.** Find the base (`main`, `master` or `develop`; prefer the one the remote's HEAD points to: `git symbolic-ref refs/remotes/origin/HEAD`), then `git diff -M $(git merge-base HEAD <base>)...HEAD`. Use the merge base so changes that landed on the base branch afterwards don't show up as the author's.

**Staged or uncommitted.** `git diff --cached` for staged, `git diff` for unstaged. Say which one(s) you reviewed.

Note the size. For a very large diff (roughly 1,500+ changed lines), tell the user, review the riskiest areas first (auth, money, data writes, migrations, public endpoints), and say what got less attention. Skip generated and vendored files (`vendor/`, `node_modules/`, lock files, `public/build/`, `dist/`, `build/`, `coverage/`, compiled assets) unless the change is suspicious in itself, such as a lock file changing with no matching manifest change.

## 2. Load project context

Before judging anything, learn how this project does things, because a "problem" is often just the house style.

### Project rules

Read rule files with the **Read tool**, not with `cat` or `git show`. Claude Code loads path-scoped rules (`.claude/rules/` and anything linked into it) only when a matching file is read or edited through Read or Edit. Reading code with `git show` in Bash loads no rules at all, so this step is what brings them in. They are in the checked-out working tree, so read them there. If a rule file changed in the PR itself, read the PR's version with `git show` as well.

1. **Global files.** Read the ones that exist: `CLAUDE.md` (root, plus any in the changed directories), `AGENTS.md`, `.claude/review-rules.md` and `.github/copilot-instructions.md`.
2. **Path-scoped files.** List `.github/instructions/*.instructions.md` and `.claude/rules/**/*.md`, following symlinks (`find -L .claude/rules .github/instructions -name '*.md'`). Read the frontmatter of each one. Load the file when one of its globs matches a changed file: `paths:` is a list of globs, and `applyTo:` is one string of globs separated by commas. A file with no `paths:` or `applyTo:` applies everywhere.
3. **Linked norms.** Follow links in those files to contracts and norms (for example `docs/contract/…` or a writing guide). Load only what applies to the code, to the tests, or to the text of the review itself.
4. **Precedence.** Project rules override the checklists in this skill. If they say "we use `$guarded = []` with FormRequest validation everywhere", don't flag mass assignment on that basis.
5. **Record what you loaded.** List every rule file you loaded under "Not reviewed / assumptions" in the output, so the user can tell what the review was measured against.

If the repo has none of these files, the review still works. At the end, offer to create `.claude/review-rules.md` from `references/project-rules-template.md`.

### Versions

Check versions where they change the advice. `composer.json`: Laravel and PHP version, Pest vs PHPUnit, Larastan/PHPStan level. `package.json`: Vue version, TypeScript, Pinia, Vitest/Jest and ESLint config; for Node, `engines` or `.nvmrc` and `"type": "module"`. `tsconfig.json`: `strict` and related flags. On the web, read them from the PR's head (`git show origin/<head-ref>:package.json`) when the PR changes them.

### Intent and linked issues

Read the PR title and body, the commit messages and the linked issues to understand **intent**. Review the change against what it is trying to do: a correct implementation of the wrong behaviour is a finding.

Find linked issues without GraphQL, in this order:

1. **Closing keywords in the PR body.** `close`, `closes`, `closed`, `fix`, `fixes`, `fixed`, `resolve`, `resolves` and `resolved` (any case), followed by `#n`, `o/r#n` or an issue URL.
2. **Timeline.** `gh api "repos/{o}/{r}/issues/{n}/timeline?per_page=100&page=N"` and look for `connected` and `cross-referenced` events whose `source.issue` is an issue, not a PR. This catches issues linked from the sidebar. It hasn't been confirmed on the web yet: if it is refused, carry on with what step 1 found and say so.
3. **Read each issue** with `gh api repos/{o}/{r}/issues/{i}` and `gh api "repos/{o}/{r}/issues/{i}/comments?per_page=100&page=N"`. When the issue points to a parent issue or epic ("Part of #n", "Parte da epic #n", a sub-issue parent), read that too for the bigger goal.

The issue's **acceptance criteria** are the bar the change is reviewed against, and every criterion gets a row in the output table (step 7). If there is no linked issue, review against the PR description and say so.

## 3. Load the matching checklists

Read only what the diff touches, from the skill's base directory:

- `*.php`, `routes/`, `database/migrations/`, `config/`, Blade views → `references/laravel.md`
- Any JavaScript or TypeScript (`*.js`, `*.mjs`, `*.cjs`, `*.ts`, `*.tsx`, `*.mts`, `*.cts`, `<script>` in `*.vue`), frontend or backend → `references/javascript-typescript.md`
- `*.vue`, and frontend code in a Vue app (components, composables, Pinia stores) → `references/vue-ts.md`
- Server-side or CLI JS/TS on Node.js (servers, API routes, workers, scripts, `bin/`), and `package.json` dependency changes → `references/nodejs.md`

A Node API in TypeScript gets both `javascript-typescript.md` and `nodejs.md`; a Vue component gets `javascript-typescript.md` and `vue-ts.md`.

The checklists are reminders of what tends to go wrong, not a list to tick off in the output. Where a project rule says something different, the project rule wins.

## 4. Review

Read the changed hunks, then open the surrounding file whenever a hunk can't be judged alone: a changed function's callers, the model behind a query, the policy behind a controller, the component that passes a prop. Many real bugs live in the interaction between changed and unchanged code, so follow call sites with `git grep` on the PR's head.

Look at, in roughly this order of importance:

1. **Correctness:** does it do what the PR says? Edge cases: null/empty, zero, duplicates, timezones, concurrency, partial failure, retries.
2. **Security:** authorization (can user A reach user B's data?), input validation, injection, mass assignment, XSS, secrets, data leaking through API responses or logs.
3. **Performance:** queries in loops, N+1, missing indexes for new filters, unbounded queries, heavy work in a request that belongs in a queue, needless re-renders or deep watchers.
4. **Maintainability and tests:** missing tests for new behaviour or for the bug being fixed, duplication of an existing helper, misleading names, dead code, a new TODO that should be an issue, tech debt the change adds.

What to leave out, because it is noise:

- Anything a linter or formatter in the repo already enforces.
- Pure preference ("I'd name this differently") unless the name is actually misleading.
- Problems in code the change did not touch. If you notice a serious pre-existing issue, mention it once in the summary as pre-existing, not as a finding against this change.

### Checks for a PR

Run these for every PR review, not only when something looks off:

1. **Existing reviews and comments.** Read `gh api "repos/{o}/{r}/pulls/{n}/reviews?per_page=100&page=N"`, `gh api "repos/{o}/{r}/pulls/{n}/comments?per_page=100&page=N"` and `gh api "repos/{o}/{r}/issues/{n}/comments?per_page=100&page=N"`. Bots such as Copilot count too. Don't raise again, as new, a point that someone already made and the author fixed or answered. If you disagree with the author's answer, say so and give the evidence. Summarise what earlier reviews covered in the output.
2. **CI on the head.** Read `gh api "repos/{o}/{r}/commits/<head_sha>/check-runs?per_page=100&page=N" --jq '.check_runs[] | {name,status,conclusion,html_url}'`. Report every check that failed, was skipped, was cancelled or is still pending. A green check is evidence for the acceptance-criteria table.
3. **A base that moved.** If the PR merged the base after the testing described in its body, or the base got new commits since the merge base, simulate the merge without touching the working tree: `git merge-tree --write-tree origin/<head-ref> origin/<base-ref>`. The first line of the output is a tree id (conflicts are listed after it). Search that tree for what the PR may now break, such as an old import or a renamed symbol: `git grep -n '<pattern>' <tree-id>`.
4. **A rule newer than the PR.** For each project rule a finding relies on, find when it entered the base: `git log origin/<base-ref> -S'<a distinctive phrase of the rule>' --format='%h %ad' --date=short -- <rule-file>`. Compare that date with the PR's commit dates (from the commits endpoint). If the rule arrived after the commits, say so in the finding ("this rule landed on <date>, after these commits"). The author couldn't have followed it, so the tone becomes "worth aligning" rather than "you missed this".
5. **The project's own review tooling.** If the repo has a review skill (`.claude/skills/*review*/`) or review agents (`.claude/agents/`), mention it in the output by name. Never invoke it yourself. The only hand-over is the one the user chooses in step 0.

## 5. Verify before reporting

For each candidate finding, try to prove it wrong before keeping it: check whether a middleware, policy, global scope, FormRequest, cast or parent component already handles it. Drop what you can't support. If a finding depends on something you couldn't see (a config value, a different service), keep it only if it matters, and say what you assumed.

If the project has fast checks available, you may run them on the changed files and fold real failures into the review: `php artisan test --filter=...`, `vendor/bin/pest <file>`, `vendor/bin/phpstan analyse <files>`, `npx vue-tsc --noEmit` or `npx tsc --noEmit`, `npx eslint <files>`, `npx vitest run <file>`, `npx jest <file>`, `node --test <file>`. Follow the environment table in step 0. These run on the checked-out tree, so for a PR that isn't checked out they test the wrong code: lean on the CI check runs from step 4 instead, and say so.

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
- **COMMENT** if essential context is missing, or an acceptance criterion couldn't be verified. Say what could not be verified. Do not approve or request changes based on a guess.

The user may read this on a phone and never sees tool output. So the verdict and decision come in the first three lines, and the draft must stand on its own: say what you ran and what it showed, instead of "see above" or "as the command output shows".

Keep findings separate from questions and optional suggestions, so the author can tell what must change. Use this shape:

```
## Review: <PR title or "branch <name> vs <base>" or "staged changes">
Decision: <APPROVE | REQUEST_CHANGES | COMMENT> — <one-line rationale>   (PRs only)
<1–2 sentences: what the change does, and your overall verdict — e.g. "Good to merge after the two majors below." / "Needs changes: one blocker.">
Reviewed against: <linked issue #n and its acceptance criteria | the PR description, no linked issue>

### Acceptance criteria
| Criterion | Status | Evidence |
|-----------|--------|----------|
| <criterion, short> | met | <check run `name` on <short sha>, command and result, or file:line> |
| <criterion> | diverges | <what differs from the criterion, and whether the PR description acknowledges it> |
| <criterion> | not met | <what is missing> |
| <criterion> | not verifiable | <what would be needed to verify it> |

### Findings
1. **[blocker · security]** `app/Http/Controllers/DealController.php:42`
   <What is wrong, in one or two sentences. Why it matters: the concrete scenario where it breaks.>
   Suggested fix: <short explanation or code>

2. ...

### Earlier reviews and CI
- <who reviewed already, what they raised, what is resolved or still open>
- <checks that failed, were skipped or are pending; "all N checks passed on <short sha>" otherwise>

### Pre-existing (not caused by this change)
- <only if worth mentioning>

### Not reviewed / assumptions
- Rules loaded: <the rule files from step 2>
- <files skipped, calls that were denied, things you couldn't verify>
- <the project's own review skill or agents, if any: "This repo also has /<name>.">
```

Status values in the criteria table are exactly `met`, `diverges`, `not met` or `not verifiable`, and every row has evidence. Leave the table out only for a review with no PR and no issue.

Order findings by severity, then by file. Write the chat draft in the language the user writes in. Text meant for GitHub follows the PR's language: a PR written in Portuguese gets comments in Portuguese (step 8).

If there are no findings, say so plainly and briefly. Don't invent nits to fill the space.

## 8. Post to the PR (after the user confirms)

Posting is visible to the whole team, so only post after the user says to, and only what they approved (they may drop or edit findings first). If there is no PR yet (branch or staged review), keep the review in chat and offer to post it once a PR exists.

**Language and style of published text.** Write it in the PR's language. If the project has a writing norm (found in step 2, for example `docs/contract/writing.md`), apply it to everything you publish: sentence length, punctuation, terms.

**Footer.** Every review body and comment you publish carries exactly one footer:

1. If the session's harness defines a footer for GitHub text (Claude Code on the web does, for example `---` followed by `_Generated by [Claude Code](https://claude.ai/code)_`), use the harness's footer, as the harness words it, in the review `body`. Add it to each inline comment too if the harness asks for it on every comment.
2. If the harness defines none, end the `body` with `\n\n---\n<sub>Generated by an AI assistant.</sub>`, translated into the review's language. It marks the review as AI-generated, since it is posted under the user's account.
3. Never put two footers in the same text.

**Steps.**

1. **Write the payload** to the scratchpad (web) or the system temp directory, never the repository, with the Write tool. Don't build it with a shell heredoc or `echo`: quotes, backticks and `$` in code would get mangled.

   ```json
   {
     "commit_id": "<head_sha from step 1>",
     "event": "<the decision the user approved>",
     "body": "<summary, decision rationale, criteria table, and findings that can't sit on a diff line>\n\n<footer>",
     "comments": [
       {
         "path": "app/Http/Controllers/DealController.php",
         "line": 42,
         "side": "RIGHT",
         "body": "**[blocker · security]** ...\n\n```suggestion\n$deal = $request->user()->deals()->findOrFail($id);\n```"
       },
       {
         "path": "resources/js/stores/deals.ts",
         "start_line": 10,
         "start_side": "RIGHT",
         "line": 14,
         "side": "RIGHT",
         "body": "**[minor · correctness]** ..."
       }
     ]
   }
   ```

2. **Validate every line before posting.** Run the validator from the skill's base directory. It uses `python3`, or `node` when Python isn't available, and needs only `gh`:

   ```bash
   python3 <base-dir>/scripts/review_lines.py validate {o}/{r} <n> <tmp>/review.json
   # or: node <base-dir>/scripts/review_lines.mjs validate {o}/{r} <n> <tmp>/review.json
   ```

   It pages through `pulls/{n}/files` and checks that `commit_id` is still the PR's head. It also checks that every `line` and `start_line` is a `RIGHT`-side line of that file's patch (an added or context line), and that ranges carry `start_side` and `side`. It exits 1 on any problem. A line outside the diff makes GitHub reject the whole review with a 422. Run it again with `--move-out-of-diff` to move those comments into `body` (with their `path:line`), then re-run without the flag until it passes. If the head moved, the PR changed after your review: tell the user before posting anything.

3. **Post** one review:

   ```bash
   gh api repos/{o}/{r}/pulls/<n>/reviews --method POST --input <tmp>/review.json
   ```

4. **Check where the comments landed:**

   ```bash
   python3 <base-dir>/scripts/review_lines.py anchors {o}/{r} <n> <review_id>
   ```

   It reads `pulls/{n}/comments` and keeps the ones whose `pull_request_review_id` is this review. Don't use `pulls/{n}/reviews/{id}/comments` for this: it returns `line: null` even when the comment is anchored. Report any comment that didn't land where you meant it.

5. **Hand over the links:** the review's `html_url` and each comment's `html_url`.

Rules that keep the review accurate:

- Use a ```` ```suggestion ```` block only when the replacement is exact and complete for the lines the comment covers, because GitHub lets the author apply it with one click.
- Set `event` to the decision from step 7, or to the one the user chose instead. GitHub refuses `APPROVE` and `REQUEST_CHANGES` on your own PR; in that case post with `COMMENT` and put the decision in the body.
- Post one review per run. Don't edit code, push or merge the PR.
- Delete nothing in the repository afterwards, because nothing was written there.

If `gh api` fails, the repo isn't on GitHub, or the review can't be submitted, say so and leave the decision and review in chat, ready to paste.
