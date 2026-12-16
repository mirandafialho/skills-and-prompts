# Project review rules template

Copy this into a repository as `.claude/review-rules.md` and fill it in. The mf-code-review skill reads it before every review, and these rules override its generic checklists. Delete any section that doesn't apply. Keep it short: rules here should be the things a new teammate would get wrong in their first PRs.

You don't need this file if the project already keeps its rules elsewhere. The skill also reads `CLAUDE.md`, `AGENTS.md` and `.github/copilot-instructions.md`, plus path-scoped rules in `.github/instructions/*.instructions.md` (`applyTo:`) and `.claude/rules/**/*.md` (`paths:`), and the norms those files link to. Put only what is specific to reviewing here, and link to the rest instead of copying it.

```markdown
# Review rules for <project name>

## Context
- What the app does, in one or two lines.
- Stack and versions that matter (e.g. Laravel 11, PHP 8.3, Vue 3.5, PostgreSQL 16, Redis).
- Review language: <Portuguese / English> for PR comments.

## Architecture conventions
- Where business logic goes (e.g. Actions / Services, not controllers).
- How requests are validated (e.g. always a FormRequest).
- How API responses are shaped (e.g. API Resources, error format).
- Frontend: where API calls live (e.g. services/ or composables/), store conventions.

## Multi-tenancy and authorization
- How tenant isolation works (e.g. global scope on `account_id`, `BelongsToAccount` trait).
- Which models must always be scoped.
- How permissions are checked (policies, a permissions package, middleware).

## Database
- Migration rules (e.g. indexes CONCURRENTLY on big tables, no data backfills in migrations).
- Tables known to be large.

## Tests
- Framework (Pest / PHPUnit / Vitest) and what every PR is expected to include.

## Don't flag
- Patterns that look wrong but are intentional here (e.g. `$guarded = []` because every write goes through a FormRequest's `validated()`).

## Never touch / be careful
- Legacy areas, generated code, files owned by another team.
```
