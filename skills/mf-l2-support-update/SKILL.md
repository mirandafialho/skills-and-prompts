---
name: mf-l2-support-update
disable-model-invocation: true
description: "Post a plain-language status update for the L2 support team on a GitHub issue. It checks every linked PR (reviews, open threads, CI, conflicts, merge, release and deployment) and does not repeat an unchanged update too soon. Use when the user asks to update, notify or post a status for support or L2 on an issue (\"update L2 on #123\", \"post a support update\", \"what should support tell the customer about this issue?\", \"atualiza o suporte sobre a issue 123\"). If the user only wants to see or draft the update, return it without posting."
---

# Update L2 Support

Support engineers answer customers. They need to know where a fix stands and what they can say. They don't need the code. Write for them: plain language, only the technical detail that helps them answer a customer, and nothing stated as fact that the issue and PRs don't show.

## 1. Identify the inputs

- **Issue:** from the user's message, a pasted URL, or the current branch name. If none is clear, ask.
- **Repository:** from the URL, or `gh repo view --json nameWithOwner -q .nameWithOwner`.
- **Language:** what the user asked for; otherwise what the project's instructions set for support updates; otherwise the language of the issue.
- **Update interval:** the shortest time before an unchanged update is posted again. Use what the user or the project's instructions say; otherwise use **3 days**.

## 2. Read the issue and find its PRs

Read the issue with every comment and its linked issues: `gh issue view <n> --json title,body,labels,state,comments,url`.

Find every PR linked to it, from three sources: PRs that will close it, cross-references in its timeline, and PRs mentioned in comments.

```bash
gh api graphql -f owner=<owner> -f repo=<repo> -F number=<n> -f query='
query($owner: String!, $repo: String!, $number: Int!) {
  repository(owner: $owner, name: $repo) {
    issue(number: $number) {
      closedByPullRequestsReferences(first: 20, includeClosedPrs: true) { nodes { number url state } }
      timelineItems(first: 100, itemTypes: [CROSS_REFERENCED_EVENT, CONNECTED_EVENT]) {
        nodes {
          ... on CrossReferencedEvent { source { ... on PullRequest { number url state repository { nameWithOwner } } } }
          ... on ConnectedEvent { subject { ... on PullRequest { number url state } } }
        }
      }
    }
  }
}'
```

If no PR is linked, or it isn't clear which PRs belong to this fix, say so in the update rather than guessing.

## 3. Check each PR

For each PR:

```bash
gh pr view <pr> --json number,title,url,state,isDraft,reviewDecision,reviews,mergeable,mergeStateStatus,statusCheckRollup,mergedAt,mergeCommit,baseRefName
```

- **Review:** `reviewDecision` and the latest review from each reviewer.
- **Unresolved threads:** query `pullRequest(number: <pr>) { reviewThreads(first: 100) { nodes { isResolved isOutdated path } } }` through `gh api graphql`, and count the unresolved ones.
- **Checks:** `gh pr checks <pr>`. Note which are failing or pending.
- **Conflicts:** `mergeable` and `mergeStateStatus`.
- **Released:** for a merged PR, look for release tags that contain the merge commit (`git fetch --tags`, then `git tag --contains <sha>`) and check `gh release list`.
- **Deployed:** only if the repository records deployments (`gh api "repos/<owner>/<repo>/deployments?sha=<sha>"`) or the project's instructions say where deployments are tracked.

If there are several PRs, check whether they depend on each other: they must be merged together, or one must land before another. Look at their descriptions and base branches.

## 4. Decide whether to post

Find the most recent support update on the issue. It is a comment with the `<!-- mf-l2-support-update -->` marker, or an earlier comment that is clearly a support status update.

- **No earlier update, or the status has changed since it:** post the new update.
- **Status unchanged, and at least the update interval has passed:** post an update that says the status is unchanged and why, such as a paused PR or a discussion that is still open.
- **Status unchanged, and the interval has not passed:** do not post. Tell the user when the next update is due, and show them the current status.

## 5. Write the update

If the project's instructions define a template for support updates, use it. Otherwise, use these sections:

- **Status:** one line, such as investigating, fix in progress, awaiting review, changes requested, ready to merge, merged and awaiting release, or released.
- **Situation:** what is affected, who is affected, and the confirmed root cause, if known.
- **What was fixed:** what changes from the customer's point of view, and what remains out of scope or still open.
- **Review:** whether the fix is in a single PR or spread across several. Link each PR and give its state: review pending, changes requested, or approved. If there are several PRs, say whether they must be merged together or in a specific order.
- **Merge and release:** whether each PR is ready to merge (approved, checks passing, no conflicts) and, if recorded, the target release or deployment. Do not promise a date that is not recorded.
- **Next steps for L2:** any workaround to share with customers, what to tell them now, and which event will trigger the next update, such as the merge or the release.

Base every statement on what the issue and PRs show, and mark anything you could not verify.

## 6. Post it

Post the update as one comment on the issue. Write the body to a file and run `gh issue comment <n> --body-file <file>`. End it with this footnote, translated into the update's language:

```markdown
---
<sub>Generated by an AI assistant.</sub>
<!-- mf-l2-support-update -->
```

Give the user the comment URL that `gh` prints.

Do not change labels, move cards, merge PRs or close the issue. If you cannot post the comment, return the proposed update to the user instead.
