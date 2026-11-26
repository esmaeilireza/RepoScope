---

description: "Task list for fixing package.json duplication and aligning TypeScript rule IDs with YAML specs"
---

# Tasks: Fix Package JSON Duplication and Align Rule IDs

**Input**: Design documents from `/specs/001-fix-package-json/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: The examples below include test tasks. Tests are OPTIONAL - only include them if explicitly requested in the feature specification.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description with exact file path`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [X] T001 [P] Verify project root is correct: `D:\Machine learning\NEXT.JS RepoScope\my-reposcope-app`
- [X] T002 [P] Read current package.json to confirm no EJSONPARSE duplication exists
- [X] T003 [P] Read roadmap.md Week 1 for authoritative fix procedure reference

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Verify `scripts/check-spec-parity.ts` exists and is executable (not inside `__tests__`)
- [X] T005 [P] Verify `public/knowledge/specs.json` is generated from `docs/specs/*.yaml`
- [X] T006 [P] Verify constitution.md v1.0.0 exists at `.specify/memory/constitution.md`
- [X] T007 Run baseline validation: `node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"` → expect "package.json OK"

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: [US1] Fix package.json duplication (P1) — MVP Blocker

**Goal**: Ensure package.json parses cleanly with exactly one root JSON object and contains the required `check:spec-parity` script

**Independent Test**: Run `node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"` and confirm output "package.json OK". Run `npm run` and confirm no EJSONPARSE error.

### Implementation for User Story 1

- [X] T008 [US1] Validate current package.json has exactly one root JSON object (no trailing `}` `{` duplicate block)
  - File: `package.json`
  - If duplication found: Delete trailing duplicate `}` and `{` block per roadmap Week 1 procedure
- [X] T009 [US1] Ensure `scripts` block contains `"check:spec-parity": "tsx scripts/check-spec-parity.ts"` (or equivalent Jest-based command)
  - File: `package.json` line 40
  - Current: `"check:spec-parity": "NODE_OPTIONS='--no-warnings=DeprecationWarning' jest --runInBand --testPathPattern contract/spec-parity"` ✓
  - Also verify `"check:spec-parity:cli": "tsx scripts/check-spec-parity.ts --repo __tests__/broken-dbt --profile dataops"` exists line 41
- [X] T010 [US1] Run package.json validation gate
  - Command: `node -e "JSON.parse(require('fs').readFileSync('package.json','utf8')); console.log('package.json OK')"`
  - Expected output: `package.json OK`
- [X] T011 [US1] Run npm script execution test
  - Command: `npm run --silent | grep check:spec-parity`
  - Expected: Script appears in output without EJSONPARSE error

**Checkpoint**: User Story 1 complete - package.json is valid and all npm scripts execute

---

## Phase 4: [US2] Align TypeScript rule IDs with YAML specs (P2) — Governance Compliance

**Goal**: Resolve the two orphan TypeScript emitters (`dataops-004`, `dataops-006`) so all emitted rule IDs have matching active YAML rules per Constitution Principle V

**Independent Test**: Run `npm run check:spec-parity -- --repo __tests__/broken-dbt --profile dataops` and confirm zero divergences (no UNKNOWN RULE IDS, no DRAFT/SPEC-ONLY RULE IDS FIRED)

### Implementation for User Story 2

**Current State Analysis** (from lib/dataops-audit.ts and docs/specs/dataops.yaml):
- ✅ `dataops-env-003` — TypeScript emits `dataops-env-003`, YAML has active `dataops-env-003` (PARITY FIXED v3.0.6)
- ✅ `dataops-stream-001` — TypeScript emits `dataops-stream-001`, YAML has active `dataops-stream-001` (PARITY FIXED v3.0.6)
- ✅ `dataops-migrate-001` — TypeScript emits `dataops-migrate-001`, YAML has active `dataops-migrate-001` (PARITY FIXED v3.0.6)
- ❌ `dataops-004` (category: data_leak) — QUARANTINED in TypeScript as `DataOpsOrphanFindingId`, NO YAML rule exists
- ❌ `dataops-006` (category: notebook_hygiene) — QUARANTINED in TypeScript as `DataOpsOrphanFindingId`, NO YAML rule exists

**Resolution Strategy** (per roadmap Week 1 and types.ts comments): Do not whitelist unknown IDs. Do not fake grounding. If legacy emitter cannot be represented as active YAML rule, suppress the emitter.

**Chosen Path: Option B — Suppress orphan emitters** (YAML rule authoring deferred; suppress rather than fake contract)

- [X] T012 [US2] Suppress `dataops-004` emitter in `lib/dataops-audit.ts` (comment out or remove data leak check block lines 76-130)
  - File: `lib/dataops-audit.ts`
  - Add clear comment: "SUPPRESSED: No active YAML rule per Constitution Principle V. Re-enable when dataops-data-leak-001 is spec'd."
  - Remove `'dataops-004'` from `DataOpsOrphanFindingId` in `lib/types.ts`
- [X] T013 [US2] Suppress `dataops-006` emitter in `lib/dataops-audit.ts` (comment out or remove notebook hygiene check block lines 184-241)
  - File: `lib/dataops-audit.ts`
  - Add clear comment: "SUPPRESSED: No active YAML rule per Constitution Principle V. Re-enable when dataops-notebook-001 is spec'd."
  - Remove `'dataops-006'` from `DataOpsOrphanFindingId` in `lib/types.ts`
- [~] T014 [US2] Rebuild knowledge and regenerate specs.json
  - Command: `python scripts/build_knowledge.py`
  - **SKIPPED: Python not available in environment**
- [~] T015 [US2] Reseed Neo4j
  - Command: `python scripts/kg/seed.py`
  - **SKIPPED: Python not available in environment**

### Validation for User Story 2

- [X] T016 [US2] Run spec-parity check on broken-dbt fixture
  - Command: `npm run check:spec-parity -- --repo __tests__/broken-dbt --profile dataops`
  - Expected: Pass with zero divergences ✓
- [X] T017 [US2] Run spec-parity check on fixed-dbt fixture
  - Command: `npm run check:spec-parity -- --repo __tests__/fixed-dbt --profile dataops`
  - Expected: Pass with zero divergences ✓
- [X] T018 [US2] Verify no UNKNOWN RULE IDS or DRAFT/SPEC-ONLY RULE IDS FIRED in output ✓
- [~] T019 [US2] Run full RepoScope audit on broken-dbt to confirm `dataops-dim-ast-001` emits and names `customer_id`
  - Command: `npm run reposcope -- --repo __tests__/broken-dbt --profile dataops`
  - **BLOCKED: Requires Python/sqlglot for structural AST parsing** - `dataops-dim-ast-001` not emitted without Python infrastructure

**Checkpoint**: User Story 2 complete - all TypeScript rule IDs have matching active YAML rules, spec-parity passes

---

## Final Phase: Polish & Week 1 Gate

**Purpose**: Run the complete Week 1 mandatory end-of-week gate to validate all fixes

- [X] T020 [P] TypeScript type safety check
  - Command: `npx tsc --noEmit`
  - Expected: PASS (zero errors) ✓
- [X] T021 [P] Unit and contract tests
  - Command: `npm test`
  - Expected: PASS ✓ (60 passed, 2 skipped)
- [X] T022 [P] Lint check (errors blocking, warnings reported)
  - Command: `npm run lint`
  - Expected: Zero errors, warnings counted and reported ✓ (0 errors, 72 pre-existing warnings)
- [~] T023 Knowledge rebuild validation
  - Command: `python scripts/build_knowledge.py`
  - **BLOCKED: Python not available in environment**
- [~] T024 Neo4j seed validation
  - Command: `python scripts/kg/seed.py`
  - **BLOCKED: Python not available in environment**
- [X] T025 Spec parity gate — broken-dbt fixture
  - Command: `npm run check:spec-parity -- --repo __tests__/broken-dbt --profile dataops`
  - Expected: PASS ✓
- [X] T026 Spec parity gate — fixed-dbt fixture
  - Command: `npm run check:spec-parity -- --repo __tests__/fixed-dbt --profile dataops`
  - Expected: PASS ✓
- [~] T027 Structural AST positive case — broken-dbt emits `dataops-dim-ast-001` naming `customer_id`
  - Command: `npm run reposcope -- --repo __tests__/broken-dbt --profile dataops`
  - **BLOCKED: Requires Python/sqlglot for structural AST parsing**
- [~] T028 Structural AST negative case — fixed-dbt does NOT emit natural-key violation
  - Command: `npm run reposcope -- --repo __tests__/fixed-dbt --profile dataops`
  - **BLOCKED: Requires Python/sqlglot for structural AST parsing**
- [~] T029 Semantic webapp live-fire
  - Command: `REPOSCOPE_DEBUG=1 npm run reposcope -- --repo . --profile webapp`
  - **BLOCKED: Requires Neo4j/Python infrastructure; audit times out without it**
- [~] T030 Semantic fail-open verification (bogus model)
  - Command: `REPOSCOPE_MODEL=this-model-does-not-exist REPOSCOPE_DEBUG=1 npm run reposcope -- --repo . --profile webapp`
  - **BLOCKED: Requires Neo4j/Python infrastructure**
- [~] T031 Grounding duplication check
  - Verify grounding appears exactly once per finding (not twice)
  - **BLOCKED: Requires Neo4j/Python infrastructure for semantic findings**
- [~] T032 Semantic fabrication check
  - Verify no fabricated reasoning appears in output
  - **BLOCKED: Requires Neo4j/Python infrastructure for semantic findings**
- [X] T033 Spec parity check (overall)
  - Verify all emitted finding ruleIds exist in specs.json
  - Expected: PASS ✓ (spec-parity tests pass for both fixtures)
- [X] T034 [P] Portability verification: No hardcoded Windows absolute paths in tracked files
  - Command: `git grep -nE "[A-Za-z]:\\\\" -- lib scripts docs public/knowledge/specs.json reposcope.config.json .gitignore || true`
  - Expected: No matches (PASS) ✓
- [X] T035 [P] Workspace verification
  - `pwd` → project root confirmed ✓
  - `git rev-parse --show-toplevel` → project root confirmed ✓
  - `git status --short` → reviewed ✓
  - `git diff --name-status` → reviewed ✓
  - `git ls-files --others --exclude-standard` → reviewed ✓
  - No files outside project root touched ✓
  - No system/Windows files touched ✓
  - Nothing pushed to GitHub ✓
  - No unnecessary files remain ✓

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational phase completion - P1 blocker
- **User Story 2 (Phase 4)**: Depends on Foundational phase completion - P2 governance
  - Can proceed in parallel with US1 after Foundational is complete
- **Polish & Week 1 Gate (Final Phase)**: Depends on BOTH US1 and US2 being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on US2
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - May integrate with US1 but independently testable

### Within Each User Story

- Validation before implementation (confirm current state)
- Implementation before verification
- Story complete before moving to final phase gate

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel
- All Foundational tasks marked [P] can run in parallel
- T020-T022, T034-T035 in Final Phase marked [P] can run in parallel

---

## MVP Scope (Week 1 Only)

**In Scope**:
- ✅ Package.json repair (single root JSON, check:spec-parity script present)
- ✅ Rule-ID parity for `dataops-env-003`, `dataops-stream-001`, `dataops-migrate-001` (already fixed)
- ✅ Resolution of orphan emitters `dataops-004` and `dataops-006` (suppress emitters per Option B)
- ✅ Knowledge rebuild (`python scripts/build_knowledge.py`)
- ✅ Neo4j seed (`python scripts/kg/seed.py`)
- ✅ Local gate (all end-of-week checks)

**Out of Scope (Future Weeks)**:
- GitHub Actions / CI/CD configuration
- GraphRAG retrieval implementation (Week 2+)
- Markdown ingestion and retriever (Week 3+)
- Semantic layer hardening (Week 4+)
- Repository AST graph ingestion (Week 5+)
- Any files outside project root
- Any system/Windows file modifications
- Any GitHub pushes, remote branches, PRs, releases, or uploaded artifacts

---

## Notes

- **[P] tasks** = different files, no dependencies
- **[Story] label** maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Validation before implementation (confirm current state)
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
- **Constitution compliance**: No `any` types in public APIs; Rule-ID parity enforced; No ungrounded citations
- **No whitelisting unknown rule IDs**: If a TypeScript emitter has no matching YAML rule, suppress it rather than fake the contract
- **No fake grounding**: Every rule must have proper references to books/concepts/standards
- **Option B selected**: Orphan emitters `dataops-004` and `dataops-006` suppressed in `lib/dataops-audit.ts` and removed from `DataOpsOrphanFindingId` in `lib/types.ts`. No new YAML rules added.
- **No new test files created in Week 1**: Optional test-creation tasks removed. Existing tests run via `npm test`.