# Feature Specification: Fix Package JSON Duplication and Align Rule IDs

**Feature Branch**: `[001-fix-package-json]`

**Created**: 2026-10-31

**Status**: Draft

**Input**: User description: "Read Week 1 from roadmap.md. create the specification for fixing the package.json duplication and aligning the TypeScript rule IDs with YAML specs."

## User Scenarios & Testing *(mandatory)*

The developer/agent encounters an EJSONPARSE error when package.json contains two root JSON objects (a trailing `}` and `{` block appended after the valid JSON). This prevents any npm script execution. The agent must read Week 1 of the roadmap.md for the package.json fix procedure, then align TypeScript rule IDs with YAML specifications per the project's governance principles.

**User Story 1 - Fix package.json duplication causing EJSONPARSE** (Priority: P1)

Describe this user journey in plain language: The agent opens a terminal in the project root and encounters `EJSONPARSE: Invalid package.json: JSONParseError: Unexpected non-whitespace character after JSON at position 3278`. Investigation reveals a second root JSON object appended after the closing `}` of package.json. The agent must follow the roadmap Week 1 procedure to restore valid JSON.

**Why this priority**: P1 - This blocker prevents all npm script execution, including the spec-parity checks and testing gates required to proceed with any other work. Immediate fix required.

**Independent Test**: The agent can verify the fix by running `node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"` and confirming output "package.json OK". The file must parse cleanly without EJSONPARSE error.

**Acceptance Scenarios**:
1. **Given** package.json contains two root JSON objects, **When** the agent deletes the trailing duplicate object and verifies single-root JSON, **Then** `node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"` outputs "package.json OK".
2. **Given** package.json is valid JSON, **When** the agent runs `npm run`, **Then** no EJSONPARSE error occurs and all scripts execute.

---

**User Story 2 - Align TypeScript rule IDs with YAML specs** (Priority: P2)

Describe this user journey in plain language: The agent reviews the project constitution (`.specify/memory/constitution.md`) and identifies that TypeScript rule emitters produce IDs that must match active YAML rule IDs per the YAML/TypeScript rule-ID parity principle. The agent must align any mismatched rule IDs so that a single source of truth exists for rule identifiers.

**Why this priority**: P2 - While not blocking npm execution, misaligned rule IDs violate the project's deterministic evaluation and structural grounding principles. Fixing ensures consistent rule application and traceability across configuration and code.

**Independent Test**: The agent can verify alignment by comparing emitted TypeScript rule IDs against active YAML rule IDs in `specs/` and confirming each TypeScript emitter's output has a corresponding active YAML rule with matching ID. No divergences should exist.

**Acceptance Scenarios**:
1. **Given** TypeScript emitter produces rule ID `dataops-atwal-003` but YAML spec has `dataops-env-003` as active, **When** the agent renames the TypeScript emitter to match the active YAML rule ID, **Then** both references resolve to the same ID and the spec-parity check passes.
2. **Given** all TypeScript emitters have rule IDs that match active YAML rules, **When** the agent runs `npm run check:spec-parity`, **Then** all rules resolve without divergence errors.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Package.json must contain exactly one root JSON object (no trailing duplicate object). The file must parse cleanly with `JSON.parse()`.
- **FR-002**: All TypeScript rule emitters must produce rule IDs that resolve identically to their corresponding active YAML rule IDs. A single source of truth for rule IDs must be maintained.
- **FR-003**: The package.json `"scripts"` block must include `"check:spec-parity": "tsx scripts/check-spec-parity.ts"` per the roadmap Week 1 requirements.
- **FR-004**: Every emitted finding ruleId must exist in `specs.json` (project's rule contract registry).
- **FR-005**: No `any` type usage in public APIs without explicit justification, per the constitution's Strict TypeScript Safety principle.

---

### Key Entities *(include if feature involves data)*

- **Package.json**: The project's npm manifest. Must contain exactly one root JSON object. Contains script definitions including `check:spec-parity`.
- **Rule ID**: A string identifier for audit rules. Emitted by TypeScript rules and referenced in YAML configuration. Must resolve identically across both formats per the YAML/TypeScript rule-ID parity principle.
- **YAML Spec**: Active rule definitions in YAML format under project specification. Provides the canonical source of rule IDs for the project.
- **Roadmap Week 1**: The first week's execution plan containing the package.json fix procedure and engineering tasks for rule-ID parity.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `package.json` parses cleanly - `node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"` outputs "package.json OK". No EJSONPARSE error.
- **SC-002**: All TypeScript rule IDs have matching active YAML rules - running `npm run check:spec-parity` passes with zero divergences reported.
- **SC-003**: `npm run` executes without errors after package.json fix - all scripts defined in the single-root JSON object execute successfully.
- **SC-004**: Constitution compliance - the project constitution `.specify/memory/constitution.md` Version is 1.0.0 with all 6 principles documented and governance versioning policy in effect.

---

### Assumptions

- The roadmap Week 1 content provides the authoritative procedure for fixing package.json duplication (delete trailing duplicate object, add check:spec-parity script).
- The project constitution `.specify/memory/constitution.md` (v1.0.0) governs TypeScript safety and YAML/TypeScript rule-ID parity requirements.
- Existing TypeScript emitters can be renamed to match active YAML rule IDs without breaking other functionality.
- The `scripts/check-spec-parity.ts` script exists and can validate rule-ID parity.
- No other files in the project root depend on the specific format of the duplicated package.json section being present.
- Internet connectivity is available for any external tooling requirements.
- The developer/agent has appropriate permissions to modify package.json and TypeScript emitter files within the project root.

---

## Notes

- This specification addresses two related but distinct concerns: (1) emergency fix for EJSONPARSE-blocking package.json duplication, and (2) ongoing governance compliance for rule-ID parity per project constitution.
- The package.json fix (FR-001, FR-003) is a P1 blocker that must be resolved before any other work proceeds.
- The rule-ID alignment (FR-002, FR-004) is a P2 governance requirement that should be addressed in the same week but does not block npm script execution.
- Maximum 3 [NEEDS CLARIFICATION] markers are permitted; none are included in this spec as informed guesses based on roadmap Week 1 and constitution principles were used for all unclear aspects.

## Clarifications

### Session 2026-10-31

- Q: What additional criteria should determine when this feature is considered 'done' beyond the success criteria? → A: Both A and B. Done means all NEEDS CLARIFICATION items are resolved and constitution compliance is verified against v1.0.0.
- Q: What use cases or scenarios are explicitly out of scope for this feature fix, beyond the two concerns documented in the Notes section? → B — Third-party integrations and external data imports are out of scope for this feature fix.
