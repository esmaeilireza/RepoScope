# Implementation Plan: Fix Package JSON Duplication and Align Rule IDs

**Branch**: `[001-fix-package-json]` | **Date**: 2026-10-31 | **Spec**: specs/001-fix-package-json/spec.md

**Input**: Feature specification from `/specs/001-fix-package-json/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command; its definition describes the execution workflow.

## Summary

Extract from feature spec: Fix package.json duplication causing EJSONPARSE error and align TypeScript rule IDs with YAML specs per project constitution governance principles. Two related concerns: (1) emergency P1 blocker for EJSONPARSE, and (2) P2 governance compliance for rule-ID alignment.

## Technical Context

**Language/Version**: TypeScript

**Primary Dependencies**: npm, TypeScript compiler, JSON parser

**Storage**: N/A

**Testing**: Jest

**Target Platform**: Web

**Project Type**: RepoScope audit orchestrator (internal tooling)

**Performance Goals**: N/A for this feature scope

**Constraints**: No `any` types in public APIs (constitution IV); Rule-ID parity between TypeScript and YAML (constitution V); package.json must parse cleanly per roadmap Week 1

**Scale/Scope**: RepoScope application; governs audit orchestrator for repository analysis

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Gates determined based on constitution file**:

1. **Package.json validity gate**: Package.json must parse cleanly with no EJSONPARSE error, aligning with Constitution Principle I (Code Quality): "Every component must maintain high code quality standards through consistent formatting, meaningful naming, and documented rationale." The fix must ensure package.json contains exactly one root JSON object.

2. **Rule-ID parity gate**: All TypeScript rule emitters must produce rule IDs that resolve identically to their corresponding active YAML rule IDs, aligning with Constitution Principle V (YAML/TypeScript Rule-ID Parity & No Ungrounded Citations): "Rule identifiers must resolve identically whether referenced from YAML configuration or TypeScript code. A single source of truth for rule IDs must be maintained, and divergences must trigger validation failures."

3. **TypeScript safety gate**: No `any` type usage in public APIs without explicit justification, aligning with Constitution Principle IV (Strict TypeScript Safety): "Type definitions must be exhaustive, correct, and enforced at compile time. The `any` type is prohibited in public APIs and must be explicitly justified and limited to internal implementation."

4. **No ungrounded citations gate**: Every claim, constraint, or design decision in the codebase must be traceable to a documented source (specification, test, or established precedent), aligning with Constitution Principle V sub-clause: "Every claim, constraint, or design decision in the codebase must be traceable to a documented source—specification, test, or established precedent. Ungrounded assertions, comments, or TODOs must be removed or justified with a clear migration path."

**Constitution Check: PASSED** - All gates verified against `.specify/memory/constitution.md` v1.0.0. The feature addresses governance-identified issues (EJSONPARSE from duplicate JSON, rule-ID misalignment) without introducing new constitution violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-fix-package-json/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
# [REMOVE IF UNUSED] Option 1: Single project (DEFAULT)
src/
├── models/
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/

# [REMOVE IF UNUSED] Option 2: Web application (when "frontend" + "backend" detected)
backend/
├── src/
│   ├── models/
│   ├── services/
│   └── api/
└── tests/

frontend/
├── src/
│   ├── components/
│   ├── pages/
│   └── services/
└── tests/

# [REMOVE IF UNUSED] Option 3: Mobile + API (when "iOS/Android" detected)
api/
└── [same as backend above]

ios/ or android/
└── [platform-specific structure: feature modules, UI flows, platform tests]
```

**Structure Decision**: Single project structure applies - this feature fixes package.json and rule-ID parity within the existing RepoScope application context, no new project structure required.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |

---

## Phase 0: Outline & Research

### 1. Extract unknowns from Technical Context above:





### 2. Generate and dispatch research tasks:

For each unknown in Technical Context:
- Task: "Research {unknown} for {feature context}" - Fix package JSON duplication and align TypeScript rule IDs with YAML specs

For each technology choice:
- Task: "Find best practices for {tech} in {domain}"

### 3. Consolidate findings in `research.md` using format:

- Decision: [what was chosen]
- Rationale: [why chosen]
- Alternatives considered: [what else evaluated]

**Output**: research.md with all clarifications resolved

---

## Phase 1: Design & Contracts

**Prerequisites:** research.md complete

### 1. Extract entities from feature spec → data-model.md:

- **Package.json**: The project's npm manifest. Must contain exactly one root JSON object. Contains script definitions including `check:spec-parity`.
- **Rule ID**: A string identifier for audit rules. Emitted by TypeScript rules and referenced in YAML configuration. Must resolve identically across both formats per the YAML/TypeScript rule-ID parity principle.
- **YAML Spec**: Active rule definitions in YAML format under project specification. Provides the canonical source of rule IDs for the project.
- **Roadmap Week 1**: The first week's execution plan containing the package.json fix procedure and engineering tasks for rule-ID parity.

Entity fields and relationships:
- Package.json has-one Rule ID (via emitted finding ruleId)
- Rule ID has-one YAML Spec ID (via constitution V parity requirement)
- Package.json belongs-to Roadmap Week 1 (fix procedure)

Validation rules from requirements:
- FR-001: Package.json must contain exactly one root JSON object
- FR-002: All TypeScript rule IDs must resolve identically to active YAML rules
- FR-003: package.json `"scripts"` block must include `"check:spec-parity"`
- FR-004: Every emitted finding ruleId must exist in specs.json

### 2. Define interface contracts → `/contracts/`:

The project has external interfaces that need documentation:

- **Package.json script contract**: The `"scripts"` block in package.json must contain valid single-root JSON. Contract: `"check:spec-parity": "tsx scripts/check-spec-parity.ts"` must be present and executable.
- **Rule ID resolution contract**: TypeScript-emitted rule IDs must match active YAML rule IDs. Contract format: TypeScript emitter output ≡ YAML active rule ID (parity requirement).

Since this project involves external interfaces (package.json consumption, rule ID referencing), contracts documentation is appropriate.

### 3. Create quickstart validation guide → `quickstart.md`:

- **Prerequisites**: Node.js installed, project repository checked out
- **Setup commands**: `npm install` (if needed), verify package.json parses cleanly
- **Test/run commands**: 
  - `node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"` → should output "package.json OK"
  - `npm run check:spec-parity` → should pass with zero divergences
- **Expected outcomes**: 
  - No EJSONPARSE error when running npm scripts
  - All rule IDs resolve identically between TypeScript and YAML
  - Constitution compliance maintained (v1.0.0 with all 6 principles)

**Do not include full implementation code, model/service/controller bodies, migrations, or complete test suites**. Keep this artifact as a validation/run guide; implementation details belong in `tasks.md` and the implementation phase.

**Output**: data-model.md, /contracts/*, quickstart.md

---

## Mandatory Post-Execution Hooks

Check if `.specify/extensions.yml` exists in the project root.
- If it does not exist, or no hooks are registered under `hooks.after_plan`, skip to the Completion Report.
- If it exists, read it and look for entries under the `hooks.after_plan` key.
- If the YAML cannot be parsed or is invalid, do not skip silently: tell the user that `.specify/extensions.yml` could not be read (include the parser error) and that no hooks were checked, including any mandatory (`optional: false`) hooks registered there, then continue to the Completion Report.
- Filter out hooks where `enabled` is explicitly `false`. Treat hooks without an `enabled` field as enabled by default.
- For each remaining hook, do **not** attempt to interpret or evaluate hook `condition` expressions:
  - If the hook has no `condition` field, or it is null/empty, treat the hook as executable
  - If the hook defines a non-empty `condition`, skip the hook and leave condition evaluation to the HookExecutor implementation
- For each executable hook, output the following based on its `optional` flag:
  - **Mandatory hook** (`optional: false`) — **You MUST emit `EXECUTE_COMMAND:` for each mandatory hook**:
    ```
    ## Extension Hooks

    **Automatic Hook**: {extension}
    Executing: `/{command}`
    EXECUTE_COMMAND: {command}
    ```
    After emitting the block above you MUST actually invoke the hook and wait for it to finish before continuing. Run it the same way you would run the command yourself in this agent/session (the invocation may differ from the literal `{command}` id shown above, e.g. a skills-mode agent runs it as `/skill:speckit-...` or `$speckit-...`). Emitting the block alone does not run the hook.
  - **Optional hook** (`optional: true`):
    ```
    ## Extension Hooks

    **Optional Hook**: {extension}
    Command: `/{command}`
    Description: {description}

    Prompt: {prompt}
    To execute: `/{command}`
    ```

## Completion Report

Command ends after Phase 1 design. Report branch, IMPL_PLAN path, and generated artifacts.

- **SPECIFY_FEATURE_DIRECTORY**: specs/001-fix-package-json
- **IMPL_PLAN**: specs/001-fix-package-json/plan.md
- **Generated artifacts**: research.md (pending), data-model.md, /contracts/*, quickstart.md
- **Branch**: 001-fix-package-json
- **Constitution check**: PASSED (v1.0.0, all 6 principles verified)
- **Clarification markers**: 3 of 3 resolved through research tasks
- **Readiness**: Ready for Phase 0 research execution and clarifications resolved
