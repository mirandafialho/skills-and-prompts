#!/usr/bin/env python3
"""Check a GitHub PR review payload against the PR's diff, and check where posted comments landed.

No dependencies beyond Python 3.8+ and the GitHub CLI (`gh`), which must be able to call `gh api`.
Only REST calls are made, and pages are fetched by hand (`per_page=100&page=N`) because
`gh api --paginate` can stop early in some environments.

Usage:
  review_lines.py validate <owner/repo> <pr> <review.json> [--move-out-of-diff]
  review_lines.py anchors  <owner/repo> <pr> <review_id>

validate
  Checks that `commit_id` is the PR's current head, and that every comment's `path` is in the PR
  and its `line` / `start_line` are RIGHT-side lines (added or context) of that file's patch, in
  the same hunk, with `side` / `start_side` set to RIGHT. Exit code 0 when everything is fine,
  1 when something is not. With --move-out-of-diff, comments that can't be anchored are moved
  into the review `body` (before its footer) and the payload file is rewritten in place.

anchors
  Lists the comments of one posted review from `pulls/{n}/comments` (filtered by
  `pull_request_review_id`), with path, start_line, line and URL. `pulls/{n}/reviews/{id}/comments`
  is not used because it returns `line: null`. Exit code 1 if a comment has no line.

A twin of this script, review_lines.mjs, does the same with Node.js.
"""

import json
import re
import subprocess
import sys

HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
MAX_PAGES = 100


def right_side_lines(patch):
    """RIGHT-side (new file) lines that appear in the patch, added or context, mapped to their hunk index."""
    lines = {}
    current = 0
    hunk = -1
    for row in patch.split("\n"):
        match = HUNK_RE.match(row)
        if match:
            current = int(match.group(1))
            hunk += 1
            continue
        if hunk < 0 or row.startswith("-"):
            continue
        if row.startswith("+") or row.startswith(" "):
            lines[current] = hunk
            current += 1
    return lines


def gh_api(path):
    try:
        result = subprocess.run(["gh", "api", path], capture_output=True)
    except FileNotFoundError:
        fail("the GitHub CLI (gh) was not found on PATH")
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip() or result.stdout.decode("utf-8", "replace").strip()
        fail("gh api {} failed: {}".format(path, message))
    return json.loads(result.stdout.decode("utf-8"))


def gh_pages(path):
    separator = "&" if "?" in path else "?"
    items = []
    for page in range(1, MAX_PAGES + 1):
        batch = gh_api("{}{}per_page=100&page={}".format(path, separator, page))
        if not batch:
            return items
        items.extend(batch)
    fail("stopped after {} pages of {}".format(MAX_PAGES, path))


def fail(message):
    print("error: " + message, file=sys.stderr)
    sys.exit(2)


def check_comment(comment, files):
    """Return (problems, movable). Movable problems are fixed by moving the comment into the body."""
    path = comment.get("path")
    line = comment.get("line")
    start_line = comment.get("start_line")
    if not path or not isinstance(line, int):
        return ["needs `path` and an integer `line`"], False
    if path not in files:
        return ["`{}` is not one of the PR's files".format(path)], True
    patch = files[path]
    if patch is None:
        return ["`{}` has no patch in the API (large or binary file), so the line can't be checked".format(path)], True

    problems = []
    movable = False
    right = right_side_lines(patch)
    if line not in right:
        problems.append("line {} is not a RIGHT-side line of the diff".format(line))
        movable = True
    if comment.get("side") != "RIGHT":
        problems.append('`side` must be "RIGHT" (got {})'.format(json.dumps(comment.get("side"))))
    if start_line is not None:
        if not isinstance(start_line, int) or start_line >= line:
            problems.append("`start_line` must be an integer smaller than `line`")
        elif start_line not in right:
            problems.append("start_line {} is not a RIGHT-side line of the diff".format(start_line))
            movable = True
        elif line in right and right[start_line] != right[line]:
            problems.append("start_line {} and line {} are in different hunks".format(start_line, line))
            movable = True
        if comment.get("start_side") != "RIGHT":
            problems.append('`start_side` must be "RIGHT" (got {})'.format(json.dumps(comment.get("start_side"))))
    return problems, movable


def footer_split(text):
    """Split text into (content, footer) at its last '\\n---\\n'; footer is '' when there is none."""
    index = text.rfind("\n---\n")
    if index < 0:
        return text, ""
    return text[:index], text[index:]


def move_into_body(payload, moved):
    body = payload.get("body") or ""
    content, footer = footer_split(body)
    blocks = []
    for comment in moved:
        text = comment.get("body") or ""
        comment_content, comment_footer = footer_split(text)
        if footer and comment_footer.strip() == footer.strip():
            text = comment_content
        anchor = comment.get("path", "?")
        if comment.get("start_line") is not None:
            anchor += ":{}-{}".format(comment["start_line"], comment.get("line"))
        elif comment.get("line") is not None:
            anchor += ":{}".format(comment["line"])
        blocks.append("**`{}`**\n\n{}".format(anchor, text.strip()))
    content = content.rstrip("\n") + ("\n\n" if content.strip() else "") + "\n\n".join(blocks)
    payload["body"] = content + ("\n" + footer if footer else "")


def validate(repo, pr, payload_path, move):
    with open(payload_path, encoding="utf-8") as handle:
        payload = json.load(handle)

    pull = gh_api("repos/{}/pulls/{}".format(repo, pr))
    head = pull["head"]["sha"]
    files = {f["filename"]: f.get("patch") for f in gh_pages("repos/{}/pulls/{}/files".format(repo, pr))}

    failed = False
    commit_id = payload.get("commit_id")
    if commit_id != head:
        failed = True
        print("HEAD  commit_id {} is not the PR head {}: the PR changed since the review, re-check before posting".format(
            commit_id, head))
    if payload.get("event") not in ("APPROVE", "REQUEST_CHANGES", "COMMENT"):
        failed = True
        print("EVENT event must be APPROVE, REQUEST_CHANGES or COMMENT (got {})".format(json.dumps(payload.get("event"))))

    kept, moved = [], []
    for index, comment in enumerate(payload.get("comments") or []):
        problems, movable = check_comment(comment, files)
        where = "{}:{}".format(comment.get("path"), comment.get("line"))
        if comment.get("start_line") is not None:
            where = "{}:{}-{}".format(comment.get("path"), comment.get("start_line"), comment.get("line"))
        if not problems:
            print("OK    #{} {}".format(index, where))
            kept.append(comment)
            continue
        if move and movable:
            print("MOVED #{} {} -> body ({})".format(index, where, "; ".join(problems)))
            moved.append(comment)
            continue
        failed = True
        print("FAIL  #{} {}: {}".format(index, where, "; ".join(problems)))
        kept.append(comment)

    if moved:
        payload["comments"] = kept
        move_into_body(payload, moved)
        with open(payload_path, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        print("Rewrote {}: {} comment(s) moved into the body.".format(payload_path, len(moved)))

    print("Result: {}".format("problems found, do not post yet" if failed else "ready to post"))
    return 1 if failed else 0


def anchors(repo, pr, review_id):
    comments = [
        c for c in gh_pages("repos/{}/pulls/{}/comments".format(repo, pr))
        if str(c.get("pull_request_review_id")) == str(review_id)
    ]
    failed = False
    for c in comments:
        line = c.get("line")
        span = str(line) if c.get("start_line") is None else "{}-{}".format(c["start_line"], line)
        status = "OK  " if line is not None else "LOST"
        failed = failed or line is None
        print("{} {}:{} {}".format(status, c.get("path"), span, c.get("html_url")))
    print("{} comment(s) in review {}{}".format(
        len(comments), review_id, "; some have no line (outdated or not anchored)" if failed else ""))
    return 1 if failed else 0


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in argv if not a.startswith("--")]
    flags = {a for a in argv if a.startswith("--")}
    unknown = flags - {"--move-out-of-diff"}
    if unknown:
        fail("unknown option(s): " + ", ".join(sorted(unknown)))
    if len(args) == 4 and args[0] == "validate":
        return validate(args[1], args[2], args[3], "--move-out-of-diff" in flags)
    if len(args) == 4 and args[0] == "anchors" and not flags:
        return anchors(args[1], args[2], args[3])
    print(next(p for p in __doc__.split("\n\n") if p.startswith("Usage:")), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
