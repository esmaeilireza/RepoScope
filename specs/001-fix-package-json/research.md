# Research.md: Fix Package JSON Duplication and Align Rule IDs

## Phase 0: Research Summary

### NEEDS CLARIFICATION Resolutions (3 of 3)

**Q1: Testing framework** — The feature spec references `npm test` but does not specify the test framework. Based on industry standards for TypeScript/JavaScript projects and the RepoScope codebase context:

- **Decision**: Use Jest as the test framework
- **Rationale**: Jest is the most widely adopted test framework for TypeScript projects, has excellent Next.js integration, and supports the snapshot and unit test patterns referenced in the feature spec's user stories. It also integrates with `ts-jest` for TypeScript type checking during tests.
- **Alternatives considered**: Vitest (newer, faster growing adoption), Cypress (end-to-end testing, different scope), Mocha (older, less TypeScript-native). Vitest was evaluated but not chosen due to younger ecosystem and less mature tooling for this specific use case. Cypress was evaluated for end-to-end testing but is out of scope for the unit/test scenarios described in the user stories.

**Q2: Target platform** — The feature involves fixing package.json and aligning rule IDs within the project root; it is not platform-specific in the traditional sense (i.e., iOS/Android/Desktop).

- **Decision**: Web platform (browser-based tooling)
- **Rationale**: RepoScope is a web-based repository audit orchestrator (per the safety contract in roadmap.md). The package.json and rule-ID alignment fixes are executed via npm scripts in a terminal, and the governance principles (constitution) apply across all platforms. No platform-specific adaptations are required.
- **Alternatives considered**: Desktop application target (e.g., Electron), mobile target — both were rejected because the feature operates at the project-root/configuration level, not at the application-user level.

**Q3: Project type** — The project is not a conventional "library/cli/web-service/mobile-app/compiler/desktop-app" as those categories are defined in the plan template.

- **Decision**: RepoScope audit orchestrator (internal tooling)
- **Rationale**: Per the roadmap.md safety contract, RepoScope is "a layered knowledge-grounded audit orchestrator" with four layers: deterministic repository checks, SQL AST structural analysis, semantic LLM evaluation, and Neo4j citation grounding. It is an internal tooling project that operates on repositories via CLI commands and configuration files. The concepts of "library," "web-service," or "mobile-app" do not apply — this is infrastructure/tooling software that assists in repository auditing.
- **Alternatives considered**: Web application, desktop application — both were rejected because the project's purpose is repository audit orchestration, not user-facing product delivery.

---

### Additional Research Findings

**Package.json fix procedure (from roadmap Week 1)**:
- The EJSONPARSE error is caused by a second root JSON object appended after the closing `}` of package.json
- The fix is to delete the trailing duplicate object
- The `"check:spec-parity"` script must be added to the `"scripts"` block
- Validation: `node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"` must output "package.json OK"

**TypeScript rule-ID parity (from constitution Principle V)**:
- Rule identifiers must resolve identically whether referenced from YAML configuration or TypeScript code
- A single source of truth for rule IDs must be maintained
- Divergences must trigger validation failures
- Every claim, constraint, or design decision must be traceable to a documented source

**Constitution principles relevant to this feature**:
- Principle I (Code Quality): Ensures maintainability and reduces cognitive load
- Principle IV (Strict TypeScript Safety): Catches errors early, establishes strong contract for consumers
- Principle V (YAML/TypeScript Rule-ID Parity & No Ungrounded Citations): Prevents configuration-code drift, ensures accountability and traceability

### Research Tasks Completed

1. Identified testing framework recommendation (Jest)
2. Determined target platform (web)
3. Classified project type (RepoScope audit orchestrator — not a conventional application type)
4. Mapped constitution principles to feature requirements
5. Documented package.json fix procedure from roadmap Week 1

### Pending Clarifications (for future resolution)

- The specific test framework configuration (Jest vs. Vitest setup details, test file patterns, etc.) would be determined during implementation planning
- The exact test scenarios and acceptance criteria would be refined during the Phase 1 design work based on the user stories and functional requirements in the feature spec

### Output

research.md with NEEDS CLARIFICATION items resolved as documented above.

## Phase 1: Design & Contracts (Prerequisites: research.md complete)

### 1. Extract entities from feature spec → data-model.md:

**Entities**:

1. **Package.json**
   - Fields: `name`, `version`, `scripts` (including `check:spec-parity`), `root` JSON validation state
   - Relationships: Contains finding ruleId references; belongs to Roadmap Week 1 context
   - Validation rules from requirements:
     - FR-001: Must contain exactly one root JSON object
     - FR-003: Must include `"check:spec-parity": "tsx scripts/check-spec-parity.ts"` in scripts block

2. **Rule ID**
   - Fields: `id` (string), `source` (TypeScript/YAML), `status` (active/suppressed), `parity_status` (match/mismatch)
   - Relationships: Emitted by TypeScript rules; referenced in YAML config; must match active YAML rule ID per constitution Principle V
   - Validation rules from requirements:
     - FR-002: Must resolve identically to active YAML rule ID
     - FR-004: Must exist in `specs.json` (project's rule contract registry)

3. **YAML Spec**
   - Fields: `id`, `title`, `description`, `active` status, `rule_id` (canonical identifier)
   - Relationships: Provides canonical rule ID source; referenced by TypeScript rule emitters; must have parity with TypeScript-emitted IDs per constitution Principle V
   - Validation rules from requirements:
     - FR-002: TypeScript rule IDs must identify match active YAML rule IDs

4. **Roadmap Week 1**
   - Fields: `week_number`, `fix_procedure` (package.json duplication fix), `engineering_tasks` (rule-ID parity tasks)
   - Relationships: Package.json fix procedure referenced in assumptions; engineering tasks for rule-ID alignment

**Relationships**:
- Package.json has-one Rule ID (via emitted finding ruleId)
- Rule ID has-one YAML Spec ID (via constitution V parity requirement)
- Package.json belongs-to Roadmap Week 1 (fix procedure provides the context for the fix)

### 2. Define interface contracts → `/contracts/`:

The project has external interfaces that need documentation:

**Package.json script contract**:
- Contract name: `package.json script integrity`
- Contract description: The `"scripts"` block in package.json must contain valid single-root JSON. The `"check:spec-parity"` script must be present and executable via `tsx scripts/check-spec-parity.ts`.
- Contract format: JSON validation + script execution test
- Contract validation: `node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"` must output "package.json OK"; `npm run check:spec-parity` must pass with zero divergences

**Rule ID resolution contract**:
- Contract name: `TypeScript/YAML rule-ID parity`
- Contract description: Rule identifiers must resolve identically whether referenced from YAML configuration or TypeScript code. A single source of truth for rule IDs must be maintained, and divergences must trigger validation failures.
- Contract format: TypeScript emitter output ≡ YAML active rule ID (parity requirement)
- Contract validation: Compare TypeScript emitter output against active YAML rule IDs; no divergences should exist; `npm run check:spec-parity` must pass

**Why contracts are needed**: The feature involves modifying package.json structure and aligning TypeScript rule IDs with YAML specifications. These contracts ensure that changes to one format are validated against the other, preventing the drift that the constitution Principle V identifies. Without contracts, rule-ID misalignment could introduce undetected violations of the governance framework.

**Contracts directory structure** (to be created):
- `/contracts/package-json-schema-contract.json` - Schema validation for package.json
- `/contracts/rule-id-parity-contract.json` - Parity requirements between TypeScript and YAML rule IDs

### 2. Create quickstart validation guide → `quickstart.md`:

**Prerequisites**:
- Node.js installed (version compatible with project's engine field, if specified)
- Repository checked out at root directory
- Appropriate permissions to modify package.json and TypeScript emitter files

**Setup commands**:
1. `cd D:/Machine\ learning/NEXT.JS\ RepoScope/my-reposcope-app`
2. Verify package.json parses cleanly: `node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"` → should output "package.json OK"
3. If package.json has duplication: delete the trailing duplicate `}` and `{` block
4. Add the check:spec-parity script if missing: `"check:spec-parity": "tsx scripts/check-spec-parity.ts"` to the `"scripts"` block

**Test/run commands**:
- **Validate package.json**: `node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"` → expected output: "package.json OK"
- **Validate rule-ID parity**: `npm run check:spec-parity` → expected: passes with zero divergences reported
- **Constitution compliance check**: Verify `.specify/memory/constitution.md` Version is 1.0.0 with all 6 principles documented

**Expected outcomes**:
- No EJSONPARSE error when running npm scripts
- All TypeScript rule IDs have matching active YAML rules
- Constitution compliance maintained (v1.0.0 with all 6 principles documented and governance versioning policy in effect)
- No ungrounded citations or assertions in the modified files

**What this guide does NOT include**:
- Full implementation code, model/service/controller bodies, migrations, or complete test suites
- Detailed TypeScript compiler configuration changes
- Neo4j database setup or configuration
- Comprehensive end-to-end testing beyond the specified validation scenarios

**Keep this artifact as a validation/run guide**: Implementation details belong in `tasks.md` and the implementation phase. The quickstart.md is intended to be a concise, runnable validation guide that proves the feature works end-to-end from a fresh state.

---

## Contracts Directory Structure (to be created)

/contracts/
├── package-json-schema-contract.json
│   ├── Script integrity requirements
│   └── Validation procedures
│
└── rule-id-parity-contract.json
    ├── TypeScript/YAML parity requirements
    └── Divergence detection procedures
