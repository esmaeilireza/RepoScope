# Data Model: Fix Package JSON Duplication and Align Rule IDs

**Generated**: 2026-10-31  
**Source**: specs/001-fix-package-json/spec.md  
**Constitution**: .specify/memory/constitution.md v1.0.0

## Entities

### Package.json

- **Description**: The project's npm manifest. Must contain exactly one root JSON object. Contains script definitions including `check:spec-parity`.
- **Fields**:
  - `name`: Package name string
  - `version`: Package version string
  - `scripts`: Object containing script definitions; must include `"check:spec-parity": "tsx scripts/check-spec-parity.ts"`
  - `root_json_validity`: Boolean — `true` if package.json parses cleanly, `false` if EJSONPARSE error
- **Relationships**:
  - Has-one `finding_ruleId` (emitted finding rule identifier)
  - Belongs-to `RoadmapWeek1` (fix procedure context)
- **Validation rules** (from functional requirements):
  - FR-001: Package.json must contain exactly one root JSON object (no trailing duplicate object). The file must parse cleanly with `JSON.parse()`.
  - FR-003: The package.json `"scripts"` block must include `"check:spec-parity": "tsx scripts/check-spec-parity.ts"` per the roadmap Week 1 requirements.

### Rule ID

- **Description**: A string identifier for audit rules. Emitted by TypeScript rules and referenced in YAML configuration. Must resolve identically across both formats per the YAML/TypeScript rule-ID parity principle.
- **Fields**:
  - `id`: String — the rule identifier (e.g., `dataops-atwal-003`, `dataops-env-003`)
  - `source`: String — `TypeScript` or `YAML`, indicating the origin
  - `status`: String — `active`, `suppressed`, or `deprecated`
  - `parity_status`: String — `match` (TypeScript ID ≡ YAML active ID) or `mismatch` (divergence detected)
- **Relationships**:
  - Emitted-by `TypeScriptEmitter` (TypeScript rule that emits this rule ID)
  - Referenced-in `YAMLSpec` (active YAML rule that this ID must match per constitution Principle V)
  - Must-exist-in `specs.json` (project's rule contract registry)
- **Validation rules** (from functional requirements):
  - FR-002: All TypeScript rule emitters must produce rule IDs that resolve identically to their corresponding active YAML rule IDs. A single source of truth for rule IDs must be maintained.
  - FR-004: Every emitted finding ruleId must exist in `specs.json` (project's rule contract registry).

### YAML Spec

- **Description**: Active rule definitions in YAML format under project specification. Provides the canonical source of rule IDs for the project.
- **Fields**:
  - `id`: String — canonical rule identifier (must match TypeScript-emitted ID per parity requirement)
  - `title`: String — human-readable rule title
  - `description`: String — detailed rule description
  - `active`: Boolean — whether this rule is currently active
  - `rule_id`: String — the canonical rule identifier (must match TypeScript-emitted ID)
- **Relationships**:
  - Provides-canonical-ID `RuleID` (TypeScript rule emitters must output this ID)
  - Referenced-by `RuleID` (TypeScript rule that must reference this ID)
  - Part-of `RoadmapWeek1` (engineering tasks for rule-ID alignment)
- **Validation rules** (from functional requirements):
  - FR-002: TypeScript rule emitters must produce rule IDs that resolve identically to their corresponding active YAML rule IDs.

### Roadmap Week 1

- **Description**: The first week's execution plan containing the package.json fix procedure and engineering tasks for rule-ID parity.
- **Fields**:
  - `week_number`: Integer — `1`
  - `fix_procedure`: String — procedure for fixing package.json duplication (delete trailing duplicate `}` and `{` block)
  - `engineering_tasks`: Array of strings — tasks for aligning TypeScript rule IDs with YAML specs
- **Relationships**:
  - Provides-fix-procedure `Packagejson` (the EJSONPARSE fix)
  - Provides-engineering-tasks `RuleID` and `YAMLSpec` (rule-ID alignment tasks)
- **Validation rules** (from assumptions in feature spec):
  - The roadmap Week 1 content provides the authoritative procedure for fixing package.json duplication (delete trailing duplicate object, add check:spec-parity script).
  - The project constitution `.specify/memory/constitution.md` (v1.0.0) governs TypeScript safety and YAML/TypeScript rule-ID parity requirements.

### Relationships Summary

```
Package.json  o---1 Rule ID  o---1 YAML Spec
     ^              ^              ^
     |              |              |
   RoadmapWeek1   |              |
```

### Entity Validation Checklist

- [x] Package.json: FR-001 (single root JSON) and FR-003 (check:spec-parity script) defined
- [x] Rule ID: FR-002 (ID parity with YAML) and FR-004 (exists in specs.json) defined
- [x] YAML Spec: FR-002 (ID parity with TypeScript emitters) defined
- [x] Roadmap Week 1: Assumptions documented and mapped to feature requirements

---

## Phase 0 Cross-Reference

The following NEEDS CLARIFICATION items from the Technical Context must be resolved before finalizing the data model:

1. **Testing framework** (Q1): Jest recommended; final selection during implementation planning
2. **Target platform** (Q2): Web platform — no platform-specific adaptations required
3. **Project type** (Q3): RepoScope audit orchestrator — not a conventional application category

These resolutions are documented in research.md and will be reflected in subsequent artifact generation.

---

## Constitution Alignment

Each entity and validation rule maps to specific constitution principles:

- **Package.json FR-001/FR-003** → Constitution Principle I (Code Quality): Ensures code maintainability and reduces cognitive load
- **Rule ID FR-002/FR-004** → Constitution Principle IV (Strict TypeScript Safety): Catches errors early, establishes strong contract
- **Rule ID/YAML Spec parity** → Constitution Principle V (YAML/TypeScript Rule-ID Parity & No Ungrounded Citations): Prevents configuration-code drift, ensures accountability

---

## Entity Evolution Notes

- Initial entity definitions based on feature spec analysis and constitution principles
- entity definitions will be refined during implementation planning based on NEEDS CLARIFICATION resolutions
- Additional entities may be added if the feature scope expands beyond package.json fix and rule-ID alignment
