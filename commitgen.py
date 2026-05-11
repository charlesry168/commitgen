#!/usr/bin/env python3
"""commitgen — generate conventional commit messages from git diff using Claude."""

import os
import sys
import subprocess
import argparse
import httpx
import json

def _api_key() -> str:
    return os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = "claude-haiku-4-5-20251001"
MAX_DIFF_CHARS = 12000


SYSTEM_PROMPT = """You are an expert at writing conventional commit messages.

Given a git diff, produce a commit message following the Conventional Commits spec:
- Format: <type>(<optional scope>): <description>
- Types: feat, fix, docs, style, refactor, perf, test, build, ci, chore
- First line: max 72 chars, imperative mood ("add" not "adds")
- Blank line, then optional body (bullet points for what/why, not how)
- No trailing period on the title line

Respond with ONLY the commit message — no explanation, no markdown, no quotes."""

USER_TEMPLATE = """Here is the git diff to commit:

```diff
{diff}
```

Write a conventional commit message for these changes."""


def get_staged_diff() -> str:
    result = subprocess.run(
        ["git", "diff", "--cached"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        raise RuntimeError(f"git diff failed: {result.stderr}")
    return result.stdout


def get_unstaged_diff() -> str:
    result = subprocess.run(
        ["git", "diff"],
        capture_output=True, text=True
    )
    return result.stdout


def get_branch_name() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True, text=True
    )
    return result.stdout.strip()


def generate_message(diff: str, model: str = MODEL) -> str:
    key = _api_key()
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")

    if len(diff) > MAX_DIFF_CHARS:
        diff = diff[:MAX_DIFF_CHARS] + "\n... (truncated)"

    payload = {
        "model": model,
        "max_tokens": 512,
        "system": SYSTEM_PROMPT,
        "messages": [
            {"role": "user", "content": USER_TEMPLATE.format(diff=diff)}
        ],
    }

    resp = httpx.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json=payload,
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["content"][0]["text"].strip()


def do_commit(message: str) -> bool:
    result = subprocess.run(["git", "commit", "-m", message])
    return result.returncode == 0


def main():
    parser = argparse.ArgumentParser(
        prog="commitgen",
        description="Generate conventional commit messages from git diff using Claude",
    )
    parser.add_argument("--unstaged", action="store_true", help="Use unstaged diff instead of staged")
    parser.add_argument("--commit", action="store_true", help="Commit directly without asking")
    parser.add_argument("--dry-run", action="store_true", help="Print message, don't commit")
    parser.add_argument("--model", default=MODEL, help=f"Claude model to use (default: {MODEL})")
    args = parser.parse_args()

    diff = get_unstaged_diff() if args.unstaged else get_staged_diff()

    if not diff.strip():
        if args.unstaged:
            print("No unstaged changes found.", file=sys.stderr)
        else:
            print("No staged changes found. Use `git add` first, or --unstaged.", file=sys.stderr)
        sys.exit(1)

    print("Generating commit message...", file=sys.stderr)
    try:
        message = generate_message(diff, model=args.model)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"\n{message}\n")

    if args.dry_run:
        return

    if args.commit:
        do_commit(message)
        return

    answer = input("Use this message? [Y/n/e(dit)] ").strip().lower()
    if answer in ("", "y", "yes"):
        do_commit(message)
    elif answer in ("e", "edit"):
        import tempfile
        editor = os.environ.get("EDITOR", "nano")
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write(message)
            fname = f.name
        subprocess.run([editor, fname])
        with open(fname) as f:
            edited = f.read().strip()
        os.unlink(fname)
        if edited:
            do_commit(edited)
    else:
        print("Aborted.")


if __name__ == "__main__":
    main()
