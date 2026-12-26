# Contributing to RepoScope

Thanks for your interest in improving RepoScope.

## Getting started
```bash
pnpm install
cp .env.example .env.local   # optional: add a GITHUB_TOKEN to raise rate limits
pnpm dev
```

## Workspace conventions
This is a monorepo managed with pnpm workspaces. When adding new dependencies:

- Use `pnpm add -w <package-name>` to add dependencies to the root workspace
- Use `pnpm add -wD <package-name>` to add dev dependencies to the root workspace
- For package-specific dependencies, run `pnpm add <package-name>` from the package directory
- Never modify `pnpm-lock.yaml` directly — let pnpm generate/update it
- Ensure any new workspace packages are listed in `pnpm-workspace.yaml`

## Before opening a pull request
```bash
pnpm audit:self   # tsc --noEmit + next lint + structure check
pnpm build
```

## Pre-commit lifecycle
RepoScope uses Husky and lint-staged to enforce code quality before commits. The pre-commit hook runs the following checks in order:

1. **lint-staged** — fixes and checks staged files with ESLint (`eslint --fix`)
2. **TypeScript check** — runs `tsc --noEmit` to verify type safety
3. **Jest test execution** — runs the relevant test suite to verify no regressions

All three checks must pass before a commit is allowed. If any check fails, the commit is aborted and the developer must fix the issues before retrying.

## Guidelines for adding new audit rules
Every new audit rule must include:

- A machine-readable fixture under `__tests__/broken-*/` (e.g., `__tests__/broken-iiot/`, `__tests__/broken-dbt/`)
  - Fixtures may contain intentional syntax/parsing errors designed to trigger the rule
  - CSV files must use UTF-8 encoding with optional BOM tolerance
- An associated unit test verifying rule violation detection (e.g., `__tests__/unit/iiot-plc-tags.test.ts`)
- The rule YAML definition in `docs/specs/` or the appropriate rules directory
- Updated structure check in `scripts/check-spec-parity.ts` if the rule adds new file types or nodes
- Updated claims in `README.md` if the rule represents a new capability

Example fixture structure:
```
__tests__/broken-iiot/
├── sample_tags_orphan.csv   # fixture for orphan tag detection
└── sample_cross_vendor.csv  # fixture for cross-vendor mapping detection
```

Example unit test structure:
```
__tests__/unit/iiot-plc-tags.test.ts   # verifies orphan detection
__tests__/unit/iiot-cross-vendor.test.ts   # verifies cross-vendor mapping detection
```

## Python script hygiene
- Use Python 3.10+ for all scripts
- Scripts must include a shebang (`#!/usr/bin/env python3`) or be invoked with `python3`
- Use only the Python standard library or dependencies pinned in `requirements.txt` or the project's virtualenv
- All Python scripts must tolerate UTF-8 BOM (Byte-Order Mark) in input files — use `encoding='utf-8-sig'` when opening CSVs
- Virtual environments are recommended (`python3 -m venv .venv` or use the project's `.venv`)
- Do not commit `.venv/` or environment-specific configuration files

## Reporting bugs
Open an issue with the repository URL you audited, the full error message, and the stack trace (if applicable).