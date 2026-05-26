# LLM_CHECK.md — Human Response Platform

Project-specific adaptation of the canonical checklist.

## Common Mistakes for This Project

1. **Streaming**: Never implement stream=true in MVP. Always return 400 with clear error.
2. **Token Estimation**: Always label tokens as "estimated". Never claim exact counts.
3. **Placeholder Messages**: Remember to create placeholder messages on request creation.
4. **Concurrent Claims**: Use DB unique constraints, not application locks.
5. **State Validation**: Always validate state transitions before allowing answers.

## Round-End Checklist

### Truthfulness

- [ ] Every command/test I reported as passing was actually run in this environment.
- [ ] Every command NOT run is called out with reason.
- [ ] Bug fix has named root cause in code (file:line).

### Docs and Handoff

- [ ] `README.md` matches current state.
- [ ] `docs/readme.md` describes how project works.
- [ ] `docs/index.md` reflects architectural changes.
- [ ] API docs updated for new endpoints.
- [ ] All agent-authored docs under `docs/`.
- [ ] `docs/LLM_CHECK.md` exists (this file).
- [ ] `CLAUDE.md` at root contains only `@AGENTS.md`.

### Code Hygiene

- [ ] No `.env` or secrets committed.
- [ ] No file exceeds 1000 lines.
- [ ] `.gitignore` covers Python/Node caches.
- [ ] No platform-mismatched binaries staged.

### Build / Test / Lint

- [ ] Backend: `ruff check .` passes
- [ ] Backend: `pytest` passes
- [ ] Frontend: `npm run lint` passes
- [ ] Frontend: `npm run typecheck` passes
- [ ] Docker compose builds without errors

### Infra and Deploy

- [ ] Host ports verified for target machine.
- [ ] Container traffic uses service names.
- [ ] No `localhost` for inter-service comms.

### Handoff

- [ ] Commit message drafted.
- [ ] Push command prepared (or noted not to push).
- [ ] `docs/index.md` updated if architecture changed.

## Current Round Log

Append entries here. Do not rewrite.

- 2026-05-26: Initialized project structure with canonical AGENTS.md submodule.
- 2026-05-26: Created backend models, services, and routers.
- 2026-05-26: Created frontend skeleton with Next.js 14.
- 2026-05-26: Created compose.yaml and Jenkinsfile.
- 2026-05-26: Created documentation (README, docs/index.md, API docs, ops docs).
