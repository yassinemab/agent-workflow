## What

Tools to make agents work more consistently across the entire development lifecycle. Built it because I realized my agents were delivering inconsistent quality across different repos (and even within a repo it fluctuated). It's built on the "leave the code better than you found it" principle. Agents ask questions and define acceptance criteria before building, get an independent review and prove it works before ending the turn. It also contains a self-improvement loop, so a spotted mistake becomes a new rule and a new eval case.

## How a request gets routed

Before doing anything, the agent picks one of four paths and says which in one line ("Small change: ..."). The path depends on how many decisions the request leaves open, not on how many lines of code it needs. When the agent is unsure, it takes the bigger path. You can always override it with "quick fix" or "do the full flow".

| Path | For | What happens |
|---|---|---|
| Quick | A question, a rename, a typo, a label | It answers or makes the edit. Targeted tests if code changed |
| Small | A change you fully specified, in one or two files, or a bug with an obvious local cause | Test first, then the change, then targeted tests. No spec, no reviewers |
| Medium | A new feature with about five open decisions or fewer that fits existing patterns. A new nullable field or table is fine | One round of questions, at most about eight acceptance criteria, a short design inside the spec, one approval, then build and one review round |
| Large | Changes to existing data, a new pattern or dependency, emails, payments or other external side effects, concurrency, security, LLM features | The full flow below, with a separate design step and the full test suite at the end |

I added the medium path after a day of using the workflow. Every feature went through the full flow, so a small feature still got three question rounds, 30-plus acceptance criteria and three review rounds. Now the heavy process is only for work where a mistake is expensive.

Routing happens through the skill descriptions and the path table in `global/AGENTS.md`. You don't name skills. A report of wrong behavior goes to `fix-bug` even when it's phrased as a question ("why is this total wrong?"), and a review request always goes to fresh reviewers instead of the agent judging its own work. The routing evals below check this.

## How a feature gets built

1. `scope-feature` asks you questions until "done" is clear, written as testable acceptance criteria.
2. `design-feature` picks the simplest design and records big decisions as ADRs.
3. `build-feature` builds it test-first, in small slices.
4. `review-change` has fresh reviewers check the code against the standards and the spec.
5. `feature-qa` tries it in the running app.
6. `ship` commits it, but only when you ask.
7. `retro` turns mistakes into new rules or checks, after you approve them.

Bugs go through `fix-bug`: reproduce it first, then fix it. You don't have to name the skills. Describe what you want, and the right one starts.

Features that use an LLM or an agent also get `agent-harness`. It picks the simplest setup that works (one call, a chain of prompts, or a real agent) and adds its own checks to scoping, design, building and review.

## The experts

The main session makes the decisions and gives the final verdict. The narrower jobs go to subagents that start with a fresh context, so they judge the result without knowing how it was written. They run on Sonnet, or on Haiku for plain searching, so the expensive model is only used where it matters.

- `standards-reviewer` checks a change against the design principles, the known AI failure patterns (duplication, invented APIs, weakened tests, missing error handling and so on), and the typing rules. It can't edit code.
- `spec-reviewer` checks the change against the acceptance criteria: missing behavior, wrong behavior, and code that no criterion asked for. It can't edit code either.
- `verifier` runs the checks and each criterion's check and reports pass or fail with evidence. It is required when a criterion needs a manual check.
- A harness auditor joins the review when the change touches LLM or agent code. It runs `agent-harness` in audit mode.
- Three design sketchers run in parallel on large features. One aims for the smallest change, one for the best fit with the codebase, one for the strongest guarantees. The main session picks one or combines them.
- Three QA personas in `feature-qa` use the running app like different kinds of users. They get a list of suspected bugs from a code pass first, so they know what to try.
- A design reviewer in `check-design` looks at the running app against the project's own design system.

The agent checks every reviewer finding against the code before it reaches you and drops the ones that don't hold. After the fixes, one reviewer checks only the fixed lines. There's a second full round only when a fix changed the design.

## Evals

Most of this repo is markdown, so why add evals? Because a skill only helps if the agent actually picks it. The agent decides that by reading the skill descriptions, and a small change in wording can make it skip a step. I wanted to know for sure whether a request reaches the right skill.

There are 23 cases. All of them run a Claude Code session in a fake repo and check which skill is loaded first. For example, "the invoice total comes out as 15 instead of 1.50, can you look into it?" has to go to fix-bug, even though it never says "bug". Small tasks, like a rename, must skip the full flow.

There are also quality evals that check whether the workflow actually makes the work better. They run 3 test cases 5 times with and without the workflow, and score every run with a blind judge that picks which run performed better. I built this for consistency, so the spread and the worst run matter more than the average.

## What's inside

- `global/`: the rules every agent follows
- `skills/`: one skill per step above, plus a few helpers
- `agents/`: read-only reviewer and verifier agents
- `hooks/`: block dangerous commands (force push, `git reset --hard`, pushing to `main`), and warn when a test gets weaker
- `evals/`: routing evals (do requests reach the right skill?) and quality evals (is the work better with the workflow?)

## Install

You need Python 3.10+, git and Claude Code. Tested only on macOS.

```bash
git clone https://github.com/yassinemab/agent-workflow ~/agent-workflow
python3 ~/agent-workflow/install.py --dry-run   # see what it will change
python3 ~/agent-workflow/install.py
```

It has to live in `~/agent-workflow`. The installer links the rules and skills into `~/.claude` (and `~/.agents` for Codex) and adds the hooks to `~/.claude/settings.json`. It backs up anything it replaces.

To tell `bin/run-checks` how to run a project's tests, and which extra commands to block there, give that project a `workflow.json` (see `profiles/README.md`).

## Good to know

- The hooks are a safety net, not a sandbox.
- They run on your machine on every tool call, so read changes to `hooks/` before you pull them.
- Codex follows the rules and skills, but doesn't run the hooks.
- `bin/run-evals` runs real Claude sessions, so it uses your subscription.

## Credits

Ideas from [mattpocock/skills](https://github.com/mattpocock/skills) and Cursor's [pstack](https://github.com/cursor/plugins/tree/main/pstack). `skills/check-design` paraphrases six public design skills, listed in its checklist. `skills/unslop` is adapted from [blader/humanizer](https://github.com/blader/humanizer) (MIT).
