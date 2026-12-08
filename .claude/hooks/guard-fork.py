#!/usr/bin/env python3
"""PreToolUse(Bash) guard: this repo is a fork; nothing may write to the original.

Allowed write target: github.com/dreeves-atlas/*. Blocks:
  - `git push` to any remote/URL that does not resolve to dreeves-atlas
  - `gh` commands that name the original owners (superxc3, vial-kb)
  - `gh pr create` without an explicit `--repo/-R dreeves-atlas/...` (gh defaults a fork's PR
    to the parent repo)
Exit 2 blocks the call and shows the reason to Claude.
"""
import json
import re
import shlex
import subprocess
import sys

OWN = "dreeves-atlas"
UPSTREAM_OWNERS = ("superxc3", "vial-kb")
OWN_URL = re.compile(r"github\.com[:/]" + re.escape(OWN) + r"/", re.I)


def block(msg):
    print(f"BLOCKED (fork guard): {msg}\n"
          f"This repo is a fork; only {OWN}/* may be written to. Never touch superxc3/vial-web "
          f"or vial-kb/vial-web.", file=sys.stderr)
    sys.exit(2)


def git(*args):
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return ""


def push_url(remote):
    if re.match(r"^(https?://|git@|ssh://)", remote):
        return remote
    return git("remote", "get-url", "--push", remote)


def default_push_remote():
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    for key in (f"branch.{branch}.pushRemote", "remote.pushDefault", f"branch.{branch}.remote"):
        val = git("config", "--get", key)
        if val:
            return val
    return "origin"


def segments(cmd):
    # split on shell separators so `cd x && git push` is seen
    for part in re.split(r"&&|\|\||;|\||\n", cmd):
        try:
            yield shlex.split(part)
        except ValueError:
            yield part.split()


def check_git_push(tokens):
    i = tokens.index("push")
    args = tokens[i + 1:]
    opts_with_value = {"--repo", "-o", "--push-option", "--receive-pack", "--exec"}
    remote, skip = None, False
    for a in args:
        if skip:
            skip = False
            continue
        if a in opts_with_value:
            skip = True
            continue
        if a.startswith("--repo="):
            remote = a.split("=", 1)[1]
            break
        if a.startswith("-"):
            continue
        remote = a
        break
    remote = remote or default_push_remote()
    url = push_url(remote)
    if not url or not OWN_URL.search(url):
        block(f"git push target '{remote}' resolves to '{url or 'unknown'}', not {OWN}.")


def check_gh(tokens, raw):
    low = raw.lower()
    for owner in UPSTREAM_OWNERS:
        if re.search(r"(^|[\s/=:'\"])" + owner + r"/", low):
            block(f"gh command references {owner}/.")
    if len(tokens) >= 3 and tokens[1] == "pr" and tokens[2] == "create":
        repo = None
        for j, t in enumerate(tokens):
            if t in ("--repo", "-R") and j + 1 < len(tokens):
                repo = tokens[j + 1]
            elif t.startswith("--repo="):
                repo = t.split("=", 1)[1]
        if not repo or not repo.lower().startswith(OWN + "/"):
            block(f"gh pr create needs an explicit --repo {OWN}/vial-web (gh would target the parent).")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    cmd = (data.get("tool_input") or {}).get("command") or ""
    for raw, tokens in ((" ".join(t), t) for t in segments(cmd)):
        if not tokens:
            continue
        # strip leading env assignments / wrappers
        while tokens and (re.match(r"^\w+=", tokens[0]) or tokens[0] in ("sudo", "env", "command", "time")):
            tokens = tokens[1:]
        if not tokens:
            continue
        name = tokens[0].rsplit("/", 1)[-1]
        if name == "git" and "push" in tokens:
            check_git_push(tokens)
        elif name == "gh":
            check_gh(tokens, raw)
        elif name == "git" and "remote" in tokens and any(o in raw.lower() for o in UPSTREAM_OWNERS) \
                and ("set-url" in tokens and "--push" in tokens):
            block("pointing a push URL at the original repo.")


if __name__ == "__main__":
    main()
