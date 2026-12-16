#!/usr/bin/env node
// Check a GitHub PR review payload against the PR's diff, and check where posted comments landed.
//
// Twin of review_lines.py, with the same commands, output and exit codes. Needs Node.js 18+ and the
// GitHub CLI (`gh`), and no npm packages. Only REST calls are made, and pages are fetched by hand
// (`per_page=100&page=N`) because `gh api --paginate` can stop early in some environments.
//
// Usage:
//   review_lines.mjs validate <owner/repo> <pr> <review.json> [--move-out-of-diff]
//   review_lines.mjs anchors  <owner/repo> <pr> <review_id>
//
// See review_lines.py for what each command checks.

import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";

const HUNK_RE = /^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@/;
const MAX_PAGES = 100;
const USAGE = `Usage:
  review_lines.mjs validate <owner/repo> <pr> <review.json> [--move-out-of-diff]
  review_lines.mjs anchors  <owner/repo> <pr> <review_id>`;

// RIGHT-side (new file) lines that appear in the patch, added or context, mapped to their hunk index.
export function rightSideLines(patch) {
  const lines = new Map();
  let current = 0;
  let hunk = -1;
  for (const row of patch.split("\n")) {
    const match = HUNK_RE.exec(row);
    if (match) {
      current = Number(match[1]);
      hunk += 1;
      continue;
    }
    if (hunk < 0 || row.startsWith("-")) continue;
    if (row.startsWith("+") || row.startsWith(" ")) {
      lines.set(current, hunk);
      current += 1;
    }
  }
  return lines;
}

function fail(message) {
  console.error(`error: ${message}`);
  process.exit(2);
}

function ghApi(path) {
  let out;
  try {
    out = execFileSync("gh", ["api", path], { encoding: "utf8", maxBuffer: 512 * 1024 * 1024, stdio: ["ignore", "pipe", "pipe"] });
  } catch (error) {
    if (error.code === "ENOENT") fail("the GitHub CLI (gh) was not found on PATH");
    const message = String(error.stderr || error.stdout || error.message).trim();
    fail(`gh api ${path} failed: ${message}`);
  }
  return JSON.parse(out);
}

function ghPages(path) {
  const separator = path.includes("?") ? "&" : "?";
  const items = [];
  for (let page = 1; page <= MAX_PAGES; page += 1) {
    const batch = ghApi(`${path}${separator}per_page=100&page=${page}`);
    if (!batch.length) return items;
    items.push(...batch);
  }
  fail(`stopped after ${MAX_PAGES} pages of ${path}`);
}

const isInt = (value) => Number.isInteger(value);

// Returns [problems, movable]. Movable problems are fixed by moving the comment into the body.
function checkComment(comment, files) {
  const { path, line } = comment;
  const startLine = comment.start_line ?? null;
  if (!path || !isInt(line)) return [["needs `path` and an integer `line`"], false];
  if (!files.has(path)) return [[`\`${path}\` is not one of the PR's files`], true];
  const patch = files.get(path);
  if (patch == null) {
    return [[`\`${path}\` has no patch in the API (large or binary file), so the line can't be checked`], true];
  }

  const problems = [];
  let movable = false;
  const right = rightSideLines(patch);
  if (!right.has(line)) {
    problems.push(`line ${line} is not a RIGHT-side line of the diff`);
    movable = true;
  }
  if (comment.side !== "RIGHT") problems.push(`\`side\` must be "RIGHT" (got ${JSON.stringify(comment.side ?? null)})`);
  if (startLine !== null) {
    if (!isInt(startLine) || startLine >= line) {
      problems.push("`start_line` must be an integer smaller than `line`");
    } else if (!right.has(startLine)) {
      problems.push(`start_line ${startLine} is not a RIGHT-side line of the diff`);
      movable = true;
    } else if (right.has(line) && right.get(startLine) !== right.get(line)) {
      problems.push(`start_line ${startLine} and line ${line} are in different hunks`);
      movable = true;
    }
    if (comment.start_side !== "RIGHT") {
      problems.push(`\`start_side\` must be "RIGHT" (got ${JSON.stringify(comment.start_side ?? null)})`);
    }
  }
  return [problems, movable];
}

// Split text into [content, footer] at its last "\n---\n"; footer is "" when there is none.
function footerSplit(text) {
  const index = text.lastIndexOf("\n---\n");
  return index < 0 ? [text, ""] : [text.slice(0, index), text.slice(index)];
}

function moveIntoBody(payload, moved) {
  let [content, footer] = footerSplit(payload.body || "");
  const blocks = moved.map((comment) => {
    let text = comment.body || "";
    const [commentContent, commentFooter] = footerSplit(text);
    if (footer && commentFooter.trim() === footer.trim()) text = commentContent;
    let anchor = comment.path ?? "?";
    if (comment.start_line != null) anchor += `:${comment.start_line}-${comment.line}`;
    else if (comment.line != null) anchor += `:${comment.line}`;
    return `**\`${anchor}\`**\n\n${text.trim()}`;
  });
  content = content.replace(/\n+$/, "") + (content.trim() ? "\n\n" : "") + blocks.join("\n\n");
  payload.body = content + (footer ? `\n${footer}` : "");
}

function where(comment) {
  return comment.start_line != null
    ? `${comment.path}:${comment.start_line}-${comment.line}`
    : `${comment.path}:${comment.line}`;
}

function validate(repo, pr, payloadPath, move) {
  const payload = JSON.parse(readFileSync(payloadPath, "utf8"));
  const pull = ghApi(`repos/${repo}/pulls/${pr}`);
  const head = pull.head.sha;
  const files = new Map(ghPages(`repos/${repo}/pulls/${pr}/files`).map((f) => [f.filename, f.patch ?? null]));

  let failed = false;
  if (payload.commit_id !== head) {
    failed = true;
    console.log(`HEAD  commit_id ${payload.commit_id} is not the PR head ${head}: the PR changed since the review, re-check before posting`);
  }
  if (!["APPROVE", "REQUEST_CHANGES", "COMMENT"].includes(payload.event)) {
    failed = true;
    console.log(`EVENT event must be APPROVE, REQUEST_CHANGES or COMMENT (got ${JSON.stringify(payload.event ?? null)})`);
  }

  const kept = [];
  const moved = [];
  (payload.comments || []).forEach((comment, index) => {
    const [problems, movable] = checkComment(comment, files);
    if (!problems.length) {
      console.log(`OK    #${index} ${where(comment)}`);
      kept.push(comment);
    } else if (move && movable) {
      console.log(`MOVED #${index} ${where(comment)} -> body (${problems.join("; ")})`);
      moved.push(comment);
    } else {
      failed = true;
      console.log(`FAIL  #${index} ${where(comment)}: ${problems.join("; ")}`);
      kept.push(comment);
    }
  });

  if (moved.length) {
    payload.comments = kept;
    moveIntoBody(payload, moved);
    writeFileSync(payloadPath, `${JSON.stringify(payload, null, 2)}\n`, "utf8");
    console.log(`Rewrote ${payloadPath}: ${moved.length} comment(s) moved into the body.`);
  }

  console.log(`Result: ${failed ? "problems found, do not post yet" : "ready to post"}`);
  return failed ? 1 : 0;
}

function anchors(repo, pr, reviewId) {
  const comments = ghPages(`repos/${repo}/pulls/${pr}/comments`)
    .filter((c) => String(c.pull_request_review_id) === String(reviewId));
  let failed = false;
  for (const c of comments) {
    const span = c.start_line == null ? `${c.line}` : `${c.start_line}-${c.line}`;
    const lost = c.line == null;
    failed ||= lost;
    console.log(`${lost ? "LOST" : "OK  "} ${c.path}:${span} ${c.html_url}`);
  }
  console.log(`${comments.length} comment(s) in review ${reviewId}${failed ? "; some have no line (outdated or not anchored)" : ""}`);
  return failed ? 1 : 0;
}

function main(argv) {
  const args = argv.filter((a) => !a.startsWith("--"));
  const flags = new Set(argv.filter((a) => a.startsWith("--")));
  const unknown = [...flags].filter((f) => f !== "--move-out-of-diff");
  if (unknown.length) fail(`unknown option(s): ${unknown.sort().join(", ")}`);
  if (args.length === 4 && args[0] === "validate") return validate(args[1], args[2], args[3], flags.has("--move-out-of-diff"));
  if (args.length === 4 && args[0] === "anchors" && !flags.size) return anchors(args[1], args[2], args[3]);
  console.error(USAGE);
  return 2;
}

if (import.meta.url === `file://${process.argv[1]}` || process.argv[1]?.endsWith("review_lines.mjs")) {
  process.exitCode = main(process.argv.slice(2));
}
