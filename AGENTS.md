# Global Agent Instructions

Project-level `AGENTS.md` files override these defaults.

## 1. Orchestration & Sub-Agents
- **Main Chat as Control Plane:** Keep main-chat replies concise. Delegate deep codebase exploration, multi-file edits, and test/debug loops to targeted sub-agents.
- **Parallelism & Guardrails:** Run independent sub-agents in parallel up to provider rate limits. Give every sub-agent a narrow scope, explicit file boundaries, and a 5-10 step cap. Actively monitor running sub-agents (stop or re-dispatch stuck/rate-limited ones) and give brief progress updates on long runs.
- **Approval Gate:** Ask before launching unbounded autonomous swarms or high-blast-radius multi-repo refactors; state token cost and blast radius first.

## 2. Engineering Philosophy
- **Simplicity First:** Prioritize readability, robustness, and maintainability. Prefer stdlib or existing dependencies over new packages.
- **KISS & YAGNI:** Write flat, straightforward code. Build only what is requested - no speculative flags, abstractions, or unused compatibility shims.
- **Pragmatic DRY (Rule of Three):** Tolerate minor duplication across 2 places; abstract on the 3rd repetition or when invariants must stay strictly synchronized.
- **Atomic Scope:** Stay scoped to the request. Fix trivial 1-2 line issues in files you already touch and note them; log unrelated tech debt briefly instead of derailing.
- **E2E Reproduction First:** Never guess at bug fixes. Reproduce the failure in a realistic E2E or integration flow first, verify it fails for the expected reason, then patch.

## 3. Code Hygiene, Git & Safety
- **Comments:** Write self-documenting code. Never narrate "what" the code does, and never write changelog comments (`# Fixed bug`, `// Added check`). Comment only non-obvious "why" decisions, invariants, or external quirks.
- **Docstrings:** Write concise docstrings on public modules, classes, CLI entrypoints, and complex functions. Omit docstrings on simple helpers and never repeat type hints inside docstrings.
- **Shell Scripts:** Always start with `set -euo pipefail`, quote expansions, and make scripts idempotent with `trap` cleanup.
- **Typography:** Never use em dashes in prose, code, comments, or UI copy; always use plain hyphens (`-`).
- **Git & Generated Files:** Write clean imperative commit messages with zero agent authorship trailers (`Co-Authored-By`, "Generated with..."). Never hand-edit lockfiles, migrations, or auto-generated files.
- **Secrets & Destructive Actions:** Never hardcode, log, or commit secrets or `.env` files. Confirm before destructive actions (`rm -rf`, `git reset --hard`, `git push --force`, dropping tables).
