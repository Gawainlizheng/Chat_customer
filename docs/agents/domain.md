# Domain Docs

This project uses a **single-context** layout.

## Structure

- **`CONTEXT.md`** at the repo root — describes the project's domain language, architecture, and key concepts
- **`docs/adr/`** — architectural decision records (ADRs) documenting past decisions

## For agent skills

Skills like `improve-codebase-architecture`, `diagnose`, and `tdd` read `CONTEXT.md` to:
- Learn the project's domain language and terminology
- Understand the architecture and key components
- Make informed decisions about refactoring and design

Skills read `docs/adr/` to:
- Understand past architectural decisions and their rationale
- Avoid re-litigating settled decisions
- Maintain consistency with the project's design philosophy

## Getting started

1. Create `CONTEXT.md` at the repo root with:
   - Project overview
   - Key domain concepts and terminology
   - Architecture overview
   - Tech stack and key dependencies

2. Create `docs/adr/` and add ADRs for major decisions (use the [ADR template](https://adr.github.io/madr/))

See the [ADR GitHub repo](https://github.com/adr/madr) for templates and examples.
