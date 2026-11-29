---
name: build-feature
description: Implement an approved spec and design, test-first, one thin vertical slice at a time. For each slice it writes the failing test for an acceptance criterion, watches it fail for the right reason, writes the least typed code that passes, refactors while green and runs the checks. It never weakens a test to get green, stops and raises it when the spec turns out wrong, collects flaws in adjacent code for the user instead of fixing them on the spot, and ends with an independent review and a per-criterion pass/fail report with evidence. Use this when the user approves a design, says "build it", "implement it", "go ahead", "start coding", or asks to implement a spec or a slice. Not without an approved spec (run scope-feature first), and not for bug fixes (use fix-bug).
---

# Build feature

Turn the approved spec into working code with tests, without scope creep, test weakening or silent deviations. Follow the global rules in `AGENTS.md`, especially §2 (principles), §4 (tests), §5 (types), §7 (scope) and §8 (adjacent code).

## 0. Preconditions

- An **approved spec with a design** (the profile's report folder, or `~/.claude/reports/<repo>/scope-feature/`): acceptance criteria, test seams, test plan and slices (on the medium path, the spec's five-line design covers these). If any of these is missing or not approved, stop and run `scope-feature` / `design-feature` first. Say so in one line.
- **Know the checks:** `~/agent-workflow/bin/run-checks --list` shows the project's full suite; the profile lists single-module test commands and **known baseline failures**. If the profile lists no baseline failures, run the full suite once before you start, so you know the baseline and won't blame (or miss) failures later.
- **Shared checkout:** another session may be editing the same working tree. Never stash, reset, restore or switch branches; touch only the files your slice needs.

Copy the slices from the spec into your task list, one item each, plus "review" and "report" at the end. Tick each one off as soon as it's done, so the user can follow progress.

**LLM features:** implement `agent-harness`'s standards first (stop reason, scoping in code, gated idempotent writes, logging every step, bounds). Unit tests with a fake model client prove the plumbing; the eval set from the spec proves the answers. Rerun the evals whenever the prompt, model or tools change. They cost real model calls, so they're not part of `run-checks`.

## 1. For each slice: red, green, refactor

1. **Red.** Write the tests for this slice's acceptance criteria at the agreed seam, named after the behavior (`test_second_approval_does_not_create_a_second_invoice`). Expected values are literals from the spec. Test through the public entry point a caller would use, with the spec's own examples and every input form it allows (a "number" means a whole number and a decimal). Run them once and **watch each fail for the right reason**: an assertion about the missing behavior, not an import error, a typo or a broken fixture. A test that passes before the code exists proves nothing; fix the test. Don't write tests for later slices yet.
2. **Green.** Write the least code that makes them pass, following the design: the components, transaction boundaries, race guards and reuse it names. Type everything (`AGENTS.md` §5). Don't add what no criterion asks for.
3. **Refactor** while everything is green: remove duplication you introduced, improve names, simplify. Behavior stays the same, and tests stay unchanged.
4. **Check** the slice: run the tests of the modules you touched, then the type checker and linter on the changed files if the project has them. Then tick the slice off.

When a test you didn't write starts failing, the code is wrong until proven otherwise. Find out why. Change that test only if the spec deliberately changed the behavior it checks, and name that decision in your report. Never delete, skip or loosen a test, change an expected value or widen a tolerance to get green. If the `flag-test-edits` hook warns you, take it seriously.

## 2. When reality disagrees with the spec

If the code shows the spec or design is wrong or incomplete (an invariant the design missed, an API that doesn't exist, a dependency that needs a newer version, a criterion that conflicts with another), pick the fix you'd recommend.

- **Keep going** when the fix can be undone and doesn't change what the user sees beyond the spec: a dependency bump, an extra guard, a renamed internal field, a placeholder for a key or credential you don't have. Apply it, log it in the spec's "Build changes" section (what, why, evidence at `file:line`) and list it in the report. Missing keys and credentials never block the build; they go under "not done".
- **Stop and ask** only when the fix changes user-visible behavior the spec didn't cover, drops or changes a criterion, or can't be undone (a migration of existing data, an external side effect). Give what you found, the evidence and your recommendation. After agreement, update the spec (and the ADR if it's a decision), then continue.

Never improvise silently: every deviation is in "Build changes".

Check every API, function, parameter and flag you use against its source or docs before relying on it (`AGENTS.md` §7).

## 3. Adjacent code

While building, note design flaws in code you didn't write that the feature touches or depends on (`AGENTS.md` §8), with `file:line`, but don't fix them. Check the profile's Known debt list first. They go into the final report with the required six points.

## 4. Finish

1. **Clean up:** remove debug output, commented-out code, unused imports, parameters and helpers you added, and anything no criterion needed.
2. **Review:** run `review-change` on this conversation's changes. Fix the must-fix findings that are in your own change and run the targeted tests. Report the rest.
3. **Checks, once, on the final tree:** on the large path, `~/agent-workflow/bin/run-checks`; on the medium path, the targeted tests (`AGENTS.md` §4). Compare failures with the profile's known baseline; any other failure is yours to fix.
4. **Verify the criteria:** fill in the spec's Verification table, one row per acceptance criterion: pass / fail / not verified, with the evidence (the test name and its result, the query output, the UI check). In Claude Code, the `verifier` sub-agent can do this independently; it is required when the criteria include manual checks. Never mark a criterion as passing without having run its check.
5. **Report** in chat, following `AGENTS.md` §11: what was built, the criteria table, the checks command and result (including baseline failures), the failure-pattern self-check, adjacent-code findings with the six points, any rule proposals, and what's not done or not verified.
6. Suggest the next steps that fit: `feature-qa` to try it in the running app, `check-design` for UI work, `ship` when the user wants to commit. Don't commit or push unless the user asks.
