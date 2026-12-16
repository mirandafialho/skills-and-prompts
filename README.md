# Skills and Prompts

A personal collection of the prompts and agent skills I use day to day as an AI engineer, kept in one place so they can be versioned, reused and improved over time.

## Purpose

Good prompts and skills take many rounds of iteration to get right. This repository keeps those refined versions out of chat histories and scattered notes, so that:

- **They are reusable.** Each prompt or skill can be copied into a new session or project without being rewritten from memory.
- **They are versioned.** Changes are tracked, so it is clear what changed, why, and whether a revision behaved better than the last one.
- **They stay consistent.** The same workflows (fixing issues, reviewing PRs, updating support teams) run the same way across every repository I work on.
- **They are shareable.** Teammates can pick up a prompt or install a skill instead of starting from scratch.

## Contents

```
.
├── .claude-plugin/     # Plugin and marketplace manifests (plugin mf-skills)
├── LICENSE             # MIT license
├── PROMPTS.md          # Reusable prompts for GitHub-based workflows
├── skills/             # Agent skills, one folder per skill
│   ├── mf-analyze-bug/
│   ├── mf-close-out-issue/
│   ├── mf-code-review/
│   │   ├── SKILL.md    # Skill instructions and metadata
│   │   ├── references/ # Checklists and templates the skill loads on demand
│   │   └── scripts/    # Helper scripts (review line validator, Python and Node)
│   ├── mf-fix-issue/
│   ├── mf-fix-review-feedback/
│   ├── mf-l2-support-update/
│   └── mf-move-card-to-review/
└── docs/               # Supporting notes and documentation
```

### Prompts

[PROMPTS.md](PROMPTS.md) holds ready-to-use prompts for the issue and pull request lifecycle on GitHub:

| Prompt | What it does | Skill version |
| --- | --- | --- |
| Analyze the Bug | Investigates an issue before any fix and writes a structured analysis for support and developers | `mf-analyze-bug` |
| Fix the Issue | Finds the root cause of an issue and makes the smallest tested fix | `mf-fix-issue` |
| Update L2 Support | Writes a plain-language status update for the support team | `mf-l2-support-update` |
| Code Review | Reviews a PR against its linked issue and submits one GitHub review | `mf-code-review` |
| Fix the Code from Review | Addresses valid, unresolved review feedback on a PR | `mf-fix-review-feedback` |
| Move Card to Review | Comments on the issue and moves its project card once a PR is ready | `mf-move-card-to-review` |
| Close Out an Issue | Posts a closing summary of what was found and done | `mf-close-out-issue` |

Each prompt uses placeholders such as `<OWNER/REPO>`, `<ISSUE_NUMBER>` and `<LANGUAGE>`; the table at the top of the file explains them. Replace them before use.

### Skills

Skills are folders with a `SKILL.md` file (name, description and instructions) and optional reference files that the agent reads only when needed.

| Skill | What it does |
| --- | --- |
| [mf-analyze-bug](skills/mf-analyze-bug/SKILL.md) | Investigates an issue before any fix and writes a structured analysis for support and developers, without changing code |
| [mf-fix-issue](skills/mf-fix-issue/SKILL.md) | Finds the root cause of an issue on the right branch and makes the smallest tested fix |
| [mf-l2-support-update](skills/mf-l2-support-update/SKILL.md) | Checks every linked PR and posts a plain-language status update for L2 support, without repeating an unchanged update too soon |
| [mf-code-review](skills/mf-code-review/SKILL.md) | Senior-level review of a PR, branch or local diff for Laravel/PHP, Vue 3, JavaScript/TypeScript and Node.js projects, checked against the project's rules and the linked issue's acceptance criteria, and posted as one GitHub review after confirmation. Works on Claude Code on the web |
| [mf-fix-review-feedback](skills/mf-fix-review-feedback/SKILL.md) | Addresses valid, unresolved review feedback on a PR and explains what it skipped and why |
| [mf-move-card-to-review](skills/mf-move-card-to-review/SKILL.md) | Comments on the linked issue and moves its project card to review once a PR is waiting for review |
| [mf-close-out-issue](skills/mf-close-out-issue/SKILL.md) | Posts the closing summary on an issue (what was found, what was done, release status) without closing it |

The skills fill in the prompts' placeholders themselves: the repository comes from `gh`, the issue or PR from the request or the current branch, and the comment language from the project's instructions or the issue. Skills that post to GitHub add a hidden `<!-- mf-... -->` marker to their comments, so later runs can find them and avoid duplicates.

`mf-l2-support-update`, `mf-move-card-to-review` and `mf-close-out-issue` post to GitHub without asking first, so they set `disable-model-invocation: true`: they run only when you type their slash command (for example `/mf-close-out-issue 123`), never on their own.

The `mf-code-review` skill is generic on purpose. It reads each project's own rules: `CLAUDE.md`, `AGENTS.md`, `.github/copilot-instructions.md`, path-scoped `.github/instructions/*.instructions.md` and `.claude/rules/`, and `.claude/review-rules.md`, which can be started from [project-rules-template.md](skills/mf-code-review/references/project-rules-template.md).

**Claude Code on the web:** `mf-code-review` uses only `gh api` REST calls and read-only git, so it works in web sessions, where the `gh pr`, `gh issue` and GraphQL commands are refused. The other skills still use those commands and work only in the terminal or IDE for now.

**Projects with their own review skill:** when a repository has a review skill of its own (for example `.claude/skills/<project>-review/`), Claude may pick that one for a plain "review this PR". To run this one, call it by name:

```
/mf-skills:mf-code-review 123 focus on the migration
```

When `mf-code-review` is picked and the project has its own review skill, it first asks which one you want to run, unless you called it by name. It can't ask when the project's skill is picked instead, because then it never loads. To get the question in that case too, add this line to the project's `CLAUDE.md`, which is always loaded:

```markdown
When asked to review a PR or a diff and more than one review skill is available (for example this project's review skill and mf-code-review), ask which one to run before starting.
```

## Usage

**Prompts:** copy a prompt from [PROMPTS.md](PROMPTS.md), fill in the placeholders, and paste it into your AI assistant.

**Skills (Claude Code):** the skills need the [GitHub CLI](https://cli.github.com/) (`gh`), signed in; `mf-move-card-to-review` also needs the `project` scope (`gh auth refresh -s project`). `mf-code-review` also uses `python3` or `node` to check review comments before it posts them.

Install every skill as one plugin, `mf-skills`, from this repository's marketplace:

```
/plugin install mf-skills --marketplace mirandafialho/skills-and-prompts
```

On older Claude Code versions, run `/plugin marketplace add mirandafialho/skills-and-prompts` and then `/plugin install mf-skills@mirandafialho-skills`. The plugin ships each skill's whole folder, `references/` and `scripts/` included, from the `main` branch.

For Claude Code on the web, enable the plugin in the settings of the repository you work in (`.claude/settings.json`), so every web session on that repository loads it:

```json
{
  "extraKnownMarketplaces": {
    "mirandafialho-skills": {
      "source": { "source": "github", "repo": "mirandafialho/skills-and-prompts" }
    }
  },
  "enabledPlugins": { "mf-skills@mirandafialho-skills": true }
}
```

Without the plugin, copy a skill folder into `~/.claude/skills/<skill-name>/` (every project) or `<project>/.claude/skills/<skill-name>/` (one project). Copy the whole folder, not only `SKILL.md`.

The agent picks a skill up automatically when a request matches its description.

## Conventions

- All skills ship in the `mf-skills` plugin (`.claude-plugin/`). Bump `version` in `plugin.json` and `marketplace.json` when a skill changes.
- One skill per folder under `skills/`, named in kebab-case with the `mf-` prefix (for example `mf-code-review`), with a `SKILL.md` at its root. The folder name and the `name` field in `SKILL.md` must match.
- Keep `SKILL.md` focused on the workflow; move long checklists and templates into `references/`.
- Keep prompts and skills generic; put project-specific details in placeholders or project overlay files.
- Prompts that act on GitHub on the user's behalf should say what they must not do (merge, close, push) and mark AI-generated comments as such.

## License

Released under the [MIT License](LICENSE). You are free to use, adapt and share these prompts and skills.
