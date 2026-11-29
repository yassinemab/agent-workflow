"""Decides which shell commands an agent may run without the user.

These are best-effort parsers over the command text. They catch the usual
forms of each dangerous command; they are a safety net under the rules in
AGENTS.md, not a sandbox.
"""

from __future__ import annotations

import re
import shlex
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from aw.config import BlockedCommand

_OPERATORS = frozenset({"&&", "||", ";", "|", "&", "|&", ";;", "(", ")"})
_WRAPPERS = frozenset({"sudo", "command", "exec", "time", "nohup", "env", "nice"})
SHELLS = frozenset({"sh", "bash", "zsh", "dash"})
_GIT_OPTIONS_WITH_VALUE = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace"})
_ASK_USER = "If the user wants this, ask them to run it themselves."

@dataclass(frozen=True)
class Verdict:
    allowed: bool
    reason: str = ""


ALLOW = Verdict(allowed=True)


def check_command(command: str, blocked: Sequence[BlockedCommand] = ()) -> Verdict:
    """Whether a shell command may run."""
    for rule in blocked:
        if rule.pattern.search(command):
            return Verdict(False, f"Blocked in this project: {rule.reason} {_ASK_USER}")
    for segment in split_segments(command):
        verdict = _check_segment(segment, blocked)
        if not verdict.allowed:
            return verdict
    return ALLOW


def split_segments(command: str) -> list[list[str]]:
    """Split a command line into simple commands (on &&, ||, ;, | and newlines)."""
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:  # unbalanced quotes: fall back to a plain split
        tokens = command.replace("\n", " ; ").split()
    segments: list[list[str]] = [[]]
    for token in tokens:
        if token in _OPERATORS:
            segments.append([])
        else:
            segments[-1].append(token)
    return [segment for segment in segments if segment]


def strip_prefixes(tokens: list[str]) -> list[str]:
    """Drop leading `VAR=value` assignments and wrappers like `sudo` or `env`."""
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", token) or Path(token).name in _WRAPPERS:
            i += 1
        else:
            break
    return tokens[i:]


def shell_c_argument(tokens: list[str]) -> str | None:
    """The command string of `bash -c '<command>'`, or None."""
    if tokens and Path(tokens[0]).name in SHELLS and "-c" in tokens[1:-1]:
        return tokens[tokens.index("-c", 1) + 1]
    return None


def _check_segment(tokens: list[str], blocked: Sequence[BlockedCommand]) -> Verdict:
    tokens = strip_prefixes(tokens)
    if not tokens:
        return ALLOW
    inner = shell_c_argument(tokens)
    if inner is not None:
        return check_command(inner, blocked)
    if Path(tokens[0]).name != "git":
        return ALLOW
    args = _skip_git_global_options(tokens[1:])
    if not args:
        return ALLOW
    checker = _GIT_CHECKS.get(args[0])
    return checker(args[1:]) if checker else ALLOW


def _skip_git_global_options(args: list[str]) -> list[str]:
    """Skip git's global options (`-C path`, `-c key=value`, …); return the rest."""
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if args[i] in _GIT_OPTIONS_WITH_VALUE and i + 1 < len(args) else 1
    return args[i:]


def _has_short_flag(args: list[str], flag: str) -> bool:
    return any(re.fullmatch(rf"-[A-Za-z]*{flag}[A-Za-z]*", arg) for arg in args)


def _positionals(args: list[str]) -> list[str]:
    if "--" in args:
        before = args[: args.index("--")]
        return [arg for arg in before if not arg.startswith("-")]
    return [arg for arg in args if not arg.startswith("-")]


def _deny(what: str, why: str) -> Verdict:
    return Verdict(False, f"Blocked by guard-commands: `{what}` {why} {_ASK_USER}")


def _check_push(args: list[str]) -> Verdict:
    if any(arg.startswith(("--force", "--mirror", "--delete")) for arg in args) or _has_short_flag(
        args, "[fd]"
    ):
        return _deny("git push --force/--delete/--mirror", "rewrites or deletes remote history.")
    refspecs = _positionals(args)[1:]
    if any(spec.startswith("+") for spec in refspecs):
        return _deny("git push +refspec", "is a force push.")
    if any(spec.startswith(":") for spec in refspecs):
        return _deny("git push :branch", "deletes a remote branch.")
    return ALLOW


def _check_reset(args: list[str]) -> Verdict:
    if "--hard" in args:
        return _deny("git reset --hard", "throws away uncommitted work, possibly someone else's.")
    return ALLOW


def _check_stash(args: list[str]) -> Verdict:
    if args and args[0] in {"list", "show"}:
        return ALLOW
    return _deny("git stash", "moves uncommitted work, possibly another session's, out of the tree.")


def _check_checkout(args: list[str]) -> Verdict:
    if "--" in args or "." in args or "--force" in args or _has_short_flag(args, "f"):
        return _deny("git checkout -- <paths>", "overwrites uncommitted changes in those files.")
    return ALLOW


def _check_restore(args: list[str]) -> Verdict:
    staged_only = ("--staged" in args or _has_short_flag(args, "S")) and not (
        "--worktree" in args or _has_short_flag(args, "W")
    )
    if staged_only:
        return ALLOW
    return _deny("git restore", "overwrites uncommitted changes in those files.")


def _check_clean(args: list[str]) -> Verdict:
    dry_run = "--dry-run" in args or _has_short_flag(args, "n")
    if not dry_run and ("--force" in args or _has_short_flag(args, "f")):
        return _deny("git clean -f", "deletes untracked files for good.")
    return ALLOW


def _check_switch(args: list[str]) -> Verdict:
    if "--discard-changes" in args or "--force" in args or _has_short_flag(args, "f"):
        return _deny("git switch --discard-changes", "throws away uncommitted work.")
    return ALLOW


_GIT_CHECKS: dict[str, Callable[[list[str]], Verdict]] = {
    "push": _check_push,
    "reset": _check_reset,
    "stash": _check_stash,
    "checkout": _check_checkout,
    "restore": _check_restore,
    "clean": _check_clean,
    "switch": _check_switch,
}
