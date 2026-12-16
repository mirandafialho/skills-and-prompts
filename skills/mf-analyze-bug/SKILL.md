---
name: mf-analyze-bug
description: "Investigate a GitHub issue before anyone starts a fix and write a structured bug analysis for support and developers. The analysis covers actual vs expected behavior, the rules that govern the feature, code findings marked confirmed or suspected, next steps and what to tell the customer. Read-only, it changes no code. Use when the user asks to analyze, investigate, triage or diagnose an issue or bug (\"analyze issue #123\", \"what's going on with this bug?\", \"is this a bug or expected behavior?\", \"analisa a issue 123\"), or wants the root cause before deciding on a fix. To fix the issue, use mf-fix-issue instead."
---

# Analyze the Bug

Work as a principal support engineer looking at an issue before anyone starts a fix. The analysis has two readers: support, who need to know what to tell the customer, and the developer who picks up the fix, who needs to know where to look. Its value depends on being honest about evidence. A wrong root cause stated with confidence costs more than "not yet known".

Do not change code at any point in this skill.

## 1. Identify the issue

- **Issue:** from the user's message, a pasted URL, or the current branch name (such as `fix/123-...`). If none is clear, ask.
- **Repository:** from the URL, or `gh repo view --json nameWithOwner -q .nameWithOwner`.
- **Language of the analysis:** what the user asked for; otherwise what the project's instructions set for GitHub comments; otherwise the language the issue is written in.

## 2. Gather the context

- **The issue, with every comment:** `gh issue view <n> --json title,body,author,labels,createdAt,comments,url`.
- **Linked issues and PRs:** those mentioned in the body and comments, plus those in the timeline:

  ```bash
  gh api graphql -f owner=<owner> -f repo=<repo> -F number=<n> -f query='
  query($owner: String!, $repo: String!, $number: Int!) {
    repository(owner: $owner, name: $repo) {
      issue(number: $number) {
        closedByPullRequestsReferences(first: 20, includeClosedPrs: true) { nodes { number title url state } }
        timelineItems(first: 100, itemTypes: [CROSS_REFERENCED_EVENT, CONNECTED_EVENT]) {
          nodes {
            ... on CrossReferencedEvent { source { ... on Issue { number title url state } ... on PullRequest { number title url state } } }
            ... on ConnectedEvent { subject { ... on Issue { number title url state } ... on PullRequest { number title url state } } }
          }
        }
      }
    }
  }'
  ```

- **Attachments:** logs, screenshots and exports. Read what you can reach and list what you couldn't open under Observations.
- **Acceptance criteria**, if the issue or a linked issue has them.
- **The repository's instructions:** `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`, and the documentation for the affected feature. Look for a template for bug analyses.

## 3. Trace the behavior

Follow the reported behavior through the code:

1. Find the entry point: the route, controller, command, job, event listener or UI action the customer triggers.
2. Follow the path the request takes, including middleware, policies, validation, services, queries and the components that render the result.
3. Find the conditions that produce what the customer sees: the branch taken, the data shape, the configuration value, the permission.

To find the change that introduced the problem, use `git log -S '<snippet>'`, `git log -L <start>,<end>:<file>` or `git blame` on the lines involved, and check whether the timing matches when the reports started.

When possible, confirm the problem with evidence: run the existing tests that cover the area, read logs, or query local data read-only. Do not add or edit files in the repository. If confirming the problem needs a new test, describe that test under Next steps.

Keep two lists as you go: what you **confirmed** (you saw it in code, a test, a log or data) and what you **inferred** (it fits, but you did not see it). Do not state a root cause that the evidence does not support. If the report is incomplete or the problem cannot be reproduced, say what is missing rather than guessing.

## 4. Write the analysis

If the project's instructions define a template for bug analyses, use it. Otherwise, use these sections:

- **Summary:** two or three sentences on the problem, who is affected, and how severe it is.
- **Actual behavior:** what happens today, with the steps, inputs and environment that produce it.
- **Expected behavior:** what should happen, and where that expectation comes from: the issue, the documentation, the acceptance criteria, or existing tests. If these sources disagree, or none exists, say so rather than choosing one.
- **Behavior rules:** the business rules, validations, permissions, configuration and edge cases that govern this feature, and which of them the current behavior breaks.
- **Code findings:** the files, functions and lines involved, the probable root cause, and the change that introduced the problem if the history shows it. Mark each finding **confirmed** or **suspected**.
- **Next steps:** whether this is a bug, expected behavior, a configuration problem or a feature request; what a fix should change, its scope and risk, and the tests it needs; and any open question for the reporter or the product owner.
- **Customer guidance:** what support can tell the customer now, any safe workaround, and what to ask them for, such as logs, IDs or exact steps. Do not promise a fix or a date.
- **Observations:** related risks, other affected areas, possible duplicates or similar issues, and anything you could not verify.

Link files as `path/to/file.php:42` so developers can jump to them.

## 5. Return it

Return the analysis in chat. Do not edit code, change labels, move cards or comment on the issue unless the user asks.

If the user asks you to post it, post it as one comment on the issue. Write the body to a file and run `gh issue comment <n> --body-file <file>` so the formatting survives. End the comment with this footnote, translated into the comment's language:

```markdown
---
<sub>Generated by an AI assistant.</sub>
<!-- mf-analyze-bug -->
```

The HTML marker is invisible on GitHub. It lets later runs find this analysis. Give the user the comment URL that `gh` prints.
