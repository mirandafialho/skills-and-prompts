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
├── LICENSE             # MIT license
├── PROMPTS.md          # Reusable prompts for GitHub-based workflows
├── skills/             # Agent skills, one folder per skill
│   └── code-review/
│       ├── SKILL.md    # Skill instructions and metadata
│       └── references/ # Checklists and templates the skill loads on demand
└── docs/               # Supporting notes and documentation
```

### Prompts

[PROMPTS.md](PROMPTS.md) holds ready-to-use prompts for the issue and pull request lifecycle on GitHub:

| Prompt | What it does |
| --- | --- |
| Analyze the Bug | Investigates an issue before any fix and writes a structured analysis for support and developers |
| Fix the Issue | Finds the root cause of an issue and makes the smallest tested fix |
| Update L2 Support | Writes a plain-language status update for the support team |
| Code Review | Reviews a PR against its linked issue and submits one GitHub review |
| Fix the Code from Review | Addresses valid, unresolved review feedback on a PR |
| Move Card to Review | Comments on the issue and moves its project card once a PR is ready |
| Close Out an Issue | Posts a closing summary of what was found and done |

Each prompt uses placeholders such as `<OWNER/REPO>`, `<ISSUE_NUMBER>` and `<LANGUAGE>`; the table at the top of the file explains them. Replace them before use.

### Skills

Skills are folders with a `SKILL.md` file (name, description and instructions) and optional reference files that the agent reads only when needed.

| Skill | What it does |
| --- | --- |
| [code-review](skills/code-review/SKILL.md) | Senior-level review of a PR, branch or local diff for Laravel/PHP and Vue 3/TypeScript projects, with severity-ranked findings posted as GitHub PR comments after confirmation |

The `code-review` skill is generic on purpose. Project-specific rules belong in each project's own `.claude/review-rules.md`, which can be started from [project-rules-template.md](skills/code-review/references/project-rules-template.md).

## Usage

**Prompts:** copy a prompt from [PROMPTS.md](PROMPTS.md), fill in the placeholders, and paste it into your AI assistant.

**Skills (Claude Code):** copy the skill folder into one of the skills directories:

- `~/.claude/skills/<skill-name>/` to use it in every project
- `<project>/.claude/skills/<skill-name>/` to use it in one project only

The agent picks the skill up automatically when a request matches its description.

## Conventions

- One skill per folder under `skills/`, named in kebab-case, with a `SKILL.md` at its root.
- Keep `SKILL.md` focused on the workflow; move long checklists and templates into `references/`.
- Keep prompts and skills generic; put project-specific details in placeholders or project overlay files.
- Prompts that act on GitHub on the user's behalf should say what they must not do (merge, close, push) and mark AI-generated comments as such.

## License

Released under the [MIT License](LICENSE). You are free to use, adapt and share these prompts and skills.
