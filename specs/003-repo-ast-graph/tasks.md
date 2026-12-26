---

description: "Task list for Repository AST Graph Ingestion"
---

# Tasks: Repository AST Graph Ingestion

**Input**: Design documents from `/specs/003-repo-ast-graph/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md

**Tests**: Tests are included because the Week 5 exit criteria and acceptance scenarios are explicitly verifiable (spec.md US1–US3, roadmap.md Week 5 "Verification" and "Week 5 exit criteria"). New test files require a FAR per START-OF-WEEK REMINDER rule 8.

**Organization**: Tasks are grouped by user story so each story is independently implementable and testable.

## Format: `[ID] [P?] [Story] Description with exact file path`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

**APPROVAL GATE**: No task below may be executed until this file is reviewed
and approved.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Context verification before any edit

- [x] T001 Verify project root and clean tree: `git rev-parse --show-toplevel` equals `<PROJECT_ROOT>`, `git status --short` is empty
- [x] T002 [P] Read `specs/003-repo-ast-graph/spec.md` — confirm US1 (P1), US2 (P1), US3 (P2) and acceptance scenarios
- [x] T003 [P] Read `specs/003-repo-ast-graph/plan.md` — confirm structure, Constitution Check, complexity tracking
- [x] T004 [P] Read `specs/003-repo-ast-graph/research.md` — confirm the 10 decisions (esp. Decisions 4, 5, 7, 8, 9)
- [x] T005 [P] Read `specs/003-repo-ast-graph/data-model.md` — confirm entities, identity keys, VR-1..VR-6
- [x] T006 [P] Read `.specify/memory/constitution.md` v1.0.0 — note Principles I–VI constraints that apply

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Environment and baseline facts that MUST be confirmed before any user story

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T007 Verify Neo4j reachable with the credentials used by `scripts/kg/seed.py`; if not reachable, STOP and report blocked
- [x] T008 Verify Neo4j server version supports composite uniqueness (`>= 5.7`); record the reported version. If older, record the Python-side guard fallback from `data-model.md` and STOP for re-plan
- [x] T009 [P] Verify Python tooling: `python --version` succeeds and `sqlglot` is importable for `scripts/kg/parse_sql_ast.py`
- [x] T010 [P] Capture the parser baseline: run `python scripts/kg/parse_sql_ast.py __tests__/broken-dbt/models/marts/facts/fct_orders.sql` and record today's top-level JSON keys (`file`, `model_type`, `violations`, optional `skipped_reason`)
- [x] T011 [P] Capture the structural baseline: read `lib/knowledge/structural.ts` (`runStructuralParser` line ~112, `normalizeHits` ~227, `buildStructuralFinding` ~353) and record current finding metadata keys
- [x] T012 [P] Confirm the graph-fragment contract from `data-model.md` (nodes/edges shape, deterministic ordering, `repo_id`/`scan_id` null from the parser) and freeze it as the single source for T016–T019

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 — AST Parser Graph Emission (Priority: P1) — MVP

**Goal**: `scripts/kg/parse_sql_ast.py` emits a deterministic `graph` fragment (`nodes`: Model, Table, Column, Join; `edges`: READS_FROM, JOINS_ON, HAS_COLUMN) without changing any existing output key

**Independent Test**: Run the parser on `__tests__/broken-dbt/models/marts/facts/fct_orders.sql` and on `__tests__/ambiguous-dbt/models/marts/facts/fct_orders.sql`; verify the JSON contains a populated `graph` object with the expected node kinds and edge types, and that two consecutive runs are byte-identical

### Tests for User Story 1

- [x] T013 [P] [US1] Add pytest assertion in `__tests__/test_specs.py` — parser output on `__tests__/broken-dbt/` contains `graph.nodes` with at least one `Model`, one `Table`, one `Column`, and one `Join`
- [x] T014 [P] [US1] Add pytest assertion in `__tests__/test_specs.py` — `graph.edges` contains `READS_FROM`, `JOINS_ON`, and `HAS_COLUMN`, and every edge endpoint string resolves to a node in the same fragment (VR-6)
- [x] T015 [P] [US1] Add pytest assertion in `__tests__/test_specs.py` — two consecutive parses of the same file produce identical `graph` JSON (nodes sorted by `(kind, name)`, edges by `(type, from, to)`)
- [x] T016 [P] [US1] Add pytest assertion in `__tests__/test_specs.py` — a dbt Jinja template still returns `skipped_reason` and `graph` with empty `nodes`/`edges` (research Decision 10)

### Implementation for User Story 1

- [x] T017 [US1] Add graph-fragment dataclasses to `scripts/kg/parse_sql_ast.py` (`GraphNode`, `GraphEdge`, `GraphFragment`) with explicit fields; no untyped dicts
- [x] T018 [US1] Emit `Model` and `Table` nodes in `scripts/kg/parse_sql_ast.py` from the resolved model name/type and the parsed table references (`name`, `alias`)
- [x] T019 [US1] Emit `Column` nodes in `scripts/kg/parse_sql_ast.py` for referenced columns, keyed by `(table, name)`; include columns that appear outside joins
- [x] T020 [US1] Emit `Join` nodes in `scripts/kg/parse_sql_ast.py` as `left_table.right_table` with `left_table`, `right_table`, `line`
- [x] T021 [US1] Emit edges in `scripts/kg/parse_sql_ast.py`: `READS_FROM` (Model→Table), `HAS_COLUMN` (Table→Column), `JOINS_ON` (Join→Column)
- [x] T022 [US1] Sort `graph.nodes` by `(kind, name)` and `graph.edges` by `(type, from, to)` before serialization in `scripts/kg/parse_sql_ast.py`
- [x] T023 [US1] Set `graph.repo_id` and `graph.scan_id` to `null` in `scripts/kg/parse_sql_ast.py` and append `graph` as an additive top-level key; no existing key may change
- [x] T024 [US1] Run the parser over `__tests__/broken-dbt/`, `__tests__/fixed-dbt/`, and `__tests__/ambiguous-dbt/` and confirm exit codes and graph shapes match T012's frozen contract

**Checkpoint**: US1 complete — graph fragments exist, are deterministic, and are proven by tests

---

## Phase 4: User Story 2 — Namespaced Neo4j Ingestion (Priority: P1)

**Goal**: `scripts/kg/ingest_repo_graph.py` writes fragments into Neo4j isolated by `repo_id` + `scan_id`; a re-scan never pollutes a prior scan; no temporary files are created

**Independent Test**: Ingest the same repository twice; run the roadmap Cypher queries with a `scan_id` filter and verify each scan returns only its own nodes, and that scan #1 is unchanged after scan #2

### Tests for User Story 2

- [x] T025 [P] [US2] Add pytest assertion in `__tests__/test_specs.py` — `scripts/kg/schema.cypher` declares constraints for `Repo`, `Scan`, `File`, `Model`, `Table`, `Column`, `Join`
- [ ] T026 [P] [US2] Add pytest assertion in `__tests__/test_specs.py` — two ingestions of the same fixture produce two distinct `Scan` nodes and disjoint `(repo_id, scan_id)` node sets (VR-1, VR-2)
- [ ] T027 [P] [US2] Add pytest assertion in `__tests__/test_specs.py` — ingesting a Jinja-skipped fragment with empty `graph` succeeds and creates no orphan nodes

### Implementation for User Story 2

- [x] T028 [US2] Append the seven constraints and the `scan_by_repo` index from `data-model.md` to `scripts/kg/schema.cypher`; do not modify existing Rule/Concept/Book/Profile constraints
- [ ] T029 [US2] Create `scripts/kg/ingest_repo_graph.py` (FAR-2, approved) with CLI args `--repo` and `--repo-id`; read JSONL fragments from stdin, or from `--input <path>` inside the project root only
- [ ] T030 [US2] Implement `scan_id` generation in `scripts/kg/ingest_repo_graph.py`: `<repo_id>-<YYYYMMDDTHHMMSSZ>-<digest8>` where `digest8` is the first 8 hex chars of SHA-256 over the sorted `(path, content)` pairs (research Decision 4)
- [ ] T031 [US2] Implement `Repo` merge and `Scan` creation in `scripts/kg/ingest_repo_graph.py` with `started_at`, `status="running"`, `source_digest`; set `status="completed"` and `finished_at` on success
- [ ] T032 [US2] Implement per-file transactions in `scripts/kg/ingest_repo_graph.py`: `MERGE` `File`, `Model`, `Table`, `Column`, `Join` on their composite keys, then `MERGE` `CONTAINS`, `DEFINES`, `READS_FROM`, `HAS_COLUMN`, `JOINS_ON`
- [ ] T033 [US2] Enforce namespacing in `scripts/kg/ingest_repo_graph.py`: stamp `repo_id`/`scan_id` on every non-`Repo` node; never `DELETE`, `SET` over, or prune a prior scan (VR-2)
- [ ] T034 [US2] Validate edge endpoints before merging in `scripts/kg/ingest_repo_graph.py`; skip and warn on a dangling endpoint rather than creating an edge to a missing node (VR-6)
- [ ] T035 [US2] Ensure no temporary file is written by `scripts/kg/ingest_repo_graph.py` (stdin/stdout only; no `mktemp`, no writes outside `<PROJECT_ROOT>`)
- [ ] T036 [US2] Run the four acceptance queries from `data-model.md` against `__tests__/broken-dbt` with a `scan_id` filter and record the rows; verify the unfiltered form returns rows from more than one scan after a second ingestion

**Checkpoint**: US2 complete — namespaced, non-destructive, temp-file-free ingestion proven

---

## Phase 5: User Story 3 — Link Structural Findings to AST References (Priority: P2)

**Goal**: Structural findings carry a typed `ast_ref` (kind, file, line, column) that resolves to a node in the same `(repo_id, scan_id)` namespace

**Independent Test**: Inspect structural output from `pnpm reposcope --repo __tests__/broken-dbt --profile dataops` and verify each structural finding includes `metadata.ast_ref` with the expected `kind`/`file`/`line`

### Tests for User Story 3

- [ ] T037 [P] [US3] Add Jest unit test in `__tests__/unit/structural-ast-ref.test.ts` (FAR required) — a structural finding built from a `natural_key_join` hit carries `metadata.ast_ref` with `kind`, `file`, and numeric `line`
- [ ] T038 [P] [US3] Add Jest unit test in `__tests__/unit/structural-ast-ref.test.ts` — `ast_ref` is omitted or typed-null when the hit has no line, and never contains a machine path

### Implementation for User Story 3

- [ ] T039 [US3] Add the `AstRef` interface and the `astRef` field on structural finding metadata to `lib/types.ts` (no `any`, per Constitution IV and research Decision 7)
- [ ] T040 [US3] Populate `ast_ref` in `buildStructuralFinding` in `lib/knowledge/structural.ts` from the originating hit, including `kind`, `file`, `line`, and `column`/`table` when applicable
- [ ] T041 [US3] Replace the dynamic widening used for the new field in `lib/knowledge/structural.ts` with the declared typed field; keep existing metadata keys unchanged for compatibility
- [ ] T042 [US3] Verify no behavior change: `pnpm reposcope --repo __tests__/broken-dbt --profile dataops` and `--repo __tests__/fixed-dbt` produce the same finding counts as before this phase, with `ast_ref` added

**Checkpoint**: US3 complete — every structural finding is traceable to the AST node that produced it

---

## Final Phase: Polish & Week 5 Gate

**Purpose**: Cross-cutting checks and the mandatory end-of-week gate from `roadmap.md` §3

- [ ] T043 [P] `pnpm typecheck` — must exit 0
- [ ] T044 [P] `pnpm test` — all Jest suites pass; record exact counts
- [ ] T045 [P] `pnpm lint` — zero errors; count and report warnings
- [ ] T046 [P] `python -m pytest __tests__/test_specs.py -q -m "not live"` — record pass/fail counts and confirm no new failures
- [ ] T047 `pnpm build` — must succeed; record compiled time and static-page count
- [ ] T048 `python scripts/build_knowledge.py` — must report zero validation warnings
- [ ] T049 `python scripts/kg/seed.py` — must succeed
- [ ] T050 `pnpm check:spec-parity --repo __tests__/broken-dbt --profile dataops` — must pass
- [ ] T051 `pnpm check:spec-parity --repo __tests__/fixed-dbt --profile dataops` — must pass
- [ ] T052 `pnpm reposcope --repo __tests__/broken-dbt --profile dataops` — structural findings unchanged in count
- [ ] T053 `pnpm reposcope --repo __tests__/fixed-dbt --profile dataops` — structural findings unchanged in count
- [ ] T054 `REPOSCOPE_DEBUG=1 pnpm reposcope --repo . --profile webapp` — semantic live-fire still behaves as in Week 4
- [ ] T055 `REPOSCOPE_MODEL=this-model-does-not-exist pnpm reposcope --repo . --profile webapp` — fail-open still yields zero fabricated findings
- [ ] T056 [P] Portability: `git grep -nE '[A-Za-z]:[\/]' -- lib scripts docs specs .opencode AGENTS.md roadmap.md public/knowledge/specs.json reposcope.config.json .gitignore` — only the two exempt OS constants in `roadmap.md` may match
- [ ] T057 [P] Workspace: `git status --short`, `git diff --name-status`, `git ls-files --others --exclude-standard` — all changes inside `<PROJECT_ROOT>`, nothing outside
- [ ] T058 Verify FARs exist for every new file created by this feature (`scripts/kg/ingest_repo_graph.py`, any new test file, `docs/WEEK-5-REPORT.md`)
- [ ] T059 Write `docs/WEEK-5-REPORT.md` (FAR) with the gate results, the six exit criteria, and any deviations — do not claim GREEN unless every gate passes
- [ ] T060 Re-verify the six Week 5 exit criteria from `roadmap.md` and only then state "RepoScope ingests repository SQL ASTs into Neo4j"

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational — P1 MVP
- **US2 (Phase 4)**: Depends on Foundational and on T012 (frozen fragment contract); ingests the output of US1, so it follows US1 in practice
- **US3 (Phase 5)**: Depends on Foundational; independent of US2 at the code level, but its `scan_id` filter validation assumes US2 exists
- **Polish (Final)**: Depends on all user stories complete

### User Story Dependencies

- **US1 (P1)**: no dependencies on other stories — MVP
- **US2 (P1)**: consumes US1's `graph` fragment; can be built against the frozen contract (T012) before US1 finishes
- **US3 (P2)**: modifies `lib/types.ts` and `lib/knowledge/structural.ts`; independent of US1/US2 code, but depends on the `AstRef` shape in `data-model.md`

### Within Each User Story

- Tests first (T013–T016, T025–T027, T037–T038) — they must FAIL before implementation
- Types/models before emitters; emitters before ingestion; ingestion before cross-story verification
- Story complete before moving to the next priority

### Parallel Opportunities

- T002–T006 (Setup reads) run in parallel
- T009–T012 (Foundational baselines) run in parallel after T007/T008
- T013–T016 (US1 tests) run in parallel
- T025–T027 (US2 tests) run in parallel
- T037–T038 (US3 tests) run in parallel
- T043–T046 and T056–T057 in the Final Phase run in parallel

---

## Parallel Example: User Story 1

```text
Task: "Add pytest assertion for graph nodes in __tests__/test_specs.py"
Task: "Add pytest assertion for edge endpoints in __tests__/test_specs.py"
Task: "Add pytest assertion for deterministic ordering in __tests__/test_specs.py"
Task: "Add pytest assertion for Jinja skip in __tests__/test_specs.py"
```

## Parallel Example: User Story 3

```text
Task: "Add Jest unit test for ast_ref on natural_key_join in __tests__/unit/structural-ast-ref.test.ts"
Task: "Add Jest unit test for ast_ref null-line handling in __tests__/unit/structural-ast-ref.test.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2
2. Complete Phase 3 (US1) — parser emits deterministic graph fragments
3. **STOP and VALIDATE**: run T024 and the US1 pytest assertions
4. Only then start Phase 4

### Incremental Delivery

1. Setup + Foundational → baseline captured
2. US1 → graph fragments proven → validate
3. US2 → namespaced ingestion proven → validate re-scan isolation
4. US3 → `ast_ref` linkage proven → validate finding counts unchanged
5. Final Phase → full Week 5 gate + Week 5 report

### Scope Guard

- Do not begin Week 6 (table-level lineage) from this task list.
- Do not change rule YAML, rule IDs, or Layer 2 detection semantics.
- Do not write the graph as a side effect of `pnpm reposcope` (research Decision 8).
- Do not create files outside `<PROJECT_ROOT>`; do not add a new top-level directory.

---

## Notes

- `[P]` tasks touch different files and have no incomplete dependencies.
- `[Story]` labels map each task to a spec.md user story.
- New files require a FAR (rule 8): `scripts/kg/ingest_repo_graph.py` (FAR-2, approved), `scripts/kg/schema.cypher` is a modification (no FAR), any new test file (FAR required), `docs/WEEK-5-REPORT.md` (FAR required).
- Every gate result must be pasted from a real command run; never fabricate counts.

---

## Execution Log

**Session**: 2026-12-10 — Phase 1 verification + plan-Phase-2 schema step (T028)

### Phase 1 — Setup (complete)

- **T001** Project root = `<PROJECT_ROOT>` (matches).
  `git status --short` is not literally empty: the approved `specs/003-repo-ast-graph/` folder is
  untracked and two in-scope Week 5 source files are modified. Ruling R1.
- **T002** `spec.md` confirmed — US1 (P1), US2 (P1), US3 (P2); acceptance scenarios present.
- **T003** `plan.md` confirmed — structure, Constitution Check (6 gates), Complexity Tracking (2 rows). Ruling R3.
- **T004** `research.md` confirmed — 10 decisions present; Decisions 4, 5, 7, 8, 9 read in full.
- **T005** `data-model.md` confirmed — 7 entities, identity keys, VR-1..VR-6, 4 acceptance queries.
- **T006** `constitution.md` v1.0.0 confirmed — Principles I, II, III, IV, V apply (V covers both
  rule-ID parity and no-ungrounded-citations).

### Phase 2 — Foundational (complete)

- **T007** PASS — Neo4j reachable at `bolt://localhost:7687` (seed.py defaults), edition `community`.
- **T008** PASS — server version **5.26.0** >= 5.7, composite uniqueness supported; Python-side fallback not needed.
- **T009** PASS — `Python 3.14.2`; `sqlglot 30.24.0` importable.
- **T010** PASS — pre-feature parser (`git show HEAD:scripts/kg/parse_sql_ast.py`) on
  `__tests__/broken-dbt/models/marts/facts/fct_orders.sql` returns
  `cte_count, dialect, file, grain_declared, join_count, model_type, parse_error, select_columns,
  skipped_reason, violation_count, violations` (`model_type=fact`, 1 violation). Ruling R4.
- **T011** PASS — current metadata keys for a `natural_key_join` hit: `layer, parser, kind, hit,
  structural, violationKind, column, tableAlias, line, context`; finding-level `file`, `line`,
  `metadata`; no `ast_ref` yet (as expected).
- **T012** PASS — fragment contract frozen from `data-model.md`: `graph.{repo_id:null, scan_id:null,
  nodes, edges}`, nodes sorted by `(kind,name)`, edges by `(type,from,to)`; Jinja skip → empty arrays.

### Plan Phase 2 — Schema step (T028 complete)

- **T028** PASS — `scripts/kg/schema.cypher` declares the seven repo constraints (`repo_id`,
  `scan_id`, `file_identity`, `model_identity`, `table_identity`, `column_identity`, `join_identity`)
  plus the `scan_by_repo` index. Existing `rule_id`, `concept_name`, `book_title`, `profile_name`
  constraints are unchanged. All 12 statements applied to the live server with **0 failures**;
  `SHOW CONSTRAINTS` / `SHOW INDEXES` confirm each one.

### Rulings

- **R1 (T001 clean tree)** — registered on intent, not literal emptiness. The approved spec folder
  cannot be tracked until a commit is permitted, and Safety Rule 14 forbids committing before the
  end-of-week gate is green. Verified instead that every `git status --short` entry is inside the
  project root and in scope, with no scratch/log/backup files. Cost if wrong: a dirty tree could go
  unnoticed; mitigated by the final T057 sweep.
- **R2 (pre-existing WIP)** — `scripts/kg/parse_sql_ast.py` already carries 226 uncommitted lines that
  emit `graph` (`GraphNode`/`GraphEdge`/`GraphFragment`, `_extract_graph`). It pre-dates this
  execution and is left untouched (non-destructive), but **no Phase 3 task is registered complete**.
  Phase 3 will run from T013 with tests written first. Cost if wrong: Phase 3 starts from partially
  written code; the RED test run will expose it.
- **R3 (decision count)** — tasks say "10 decisions", plan §Phase 0 says "Eight decisions".
  `research.md` contains 10; treated as the authority. Cost if wrong: none to code.
- **R4 (T010 key list)** — the task lists only `file, model_type, violations, skipped_reason`; the
  real output has 11 keys. The real run is recorded. Cost if wrong: none.

### Not done in this step

T025–T036 (US2), T037–T042 (US3), T043–T060 (gate) remain open. No commit was made (Safety Rule 14).

---

### File Addition Requests (logged before write)

- **FAR-4 — `__tests__/test_parse_sql_ast_graph.py`** (approved 2026-12-10)
  - **Purpose**: comprehensive isolated pytest coverage of `scripts/kg/parse_sql_ast.py` AST graph
    extraction (US1) — CTEs/subqueries, join condition extraction (`left_col`, `right_col`,
    `operator`), fully-qualified vs. unqualified column resolution, and graceful invalid-SQL handling.
  - **Why an existing file cannot be used**: `__tests__/test_specs.py` is the high-level
    architectural/spec-parity acceptance suite; deep parser edge-case tests there would break
    cohesion. `pytest.ini` already discovers `__tests__/test_*.py`, so no new structure is invented.
  - **Expected lifetime**: permanent.
  - **Cleanup plan**: none — not a temporary file.
  - **Risk**: low — test-only module; one additional file discovered by pytest.
  - **Ruling R5**: T013–T016 name `__tests__/test_specs.py`; this approved FAR relocates them to the
    dedicated file. The assertions remain equivalent (and stronger).
    *Cost if wrong*: the approved task text no longer matches the file layout; tracked here.

- **FAR-5 — `__tests__/unit/structural-ast-ref.test.ts`** (approved 2026-12-17) — new Jest unit test required by T037/T038 typed `metadata.ast_ref` verification; inside `<PROJECT_ROOT>`; no temporary files; no machine paths; no production behavior change by itself; SHA256 `A007E6157943AF591E30E04DEBABF10C2429A371FB55737A498DEB4A5E69DC42`.

---

### Phase 3 — User Story 1 (complete)

**FAR-4 file**: `__tests__/test_parse_sql_ast_graph.py` (19 tests).

- **RED** (before implementation): `pytest __tests__/test_parse_sql_ast_graph.py -q`
  → **5 failed, 14 passed**. Failures were `KeyError: 'conditions'` (four join-condition tests) and
  `assert set() == {('orders', 'customer_id'), ...}` (unqualified resolution). The 14 passing tests
  characterize pre-existing WIP behavior (R2/R5).
- **GREEN**: `pytest -v __tests__/test_parse_sql_ast_graph.py`
  → **19 passed in 1.23s** (100%).
- **T024**: parser exit code is 0 on all three fixtures. `broken-dbt` emits Model/Table/Column/Join
  and READS_FROM/JOINS_ON/HAS_COLUMN; `fixed-dbt` and `ambiguous-dbt` are Jinja templates and emit
  `skipped_reason` + empty arrays. The non-`graph` payload is **identical to HEAD** for all three
  fixtures (verified with `git show HEAD:scripts/kg/parse_sql_ast.py`), proving the fragment is
  additive and no existing key changed.

### Rulings (Phase 3)

- **R6 (join-condition shape)** — conditions live on the `Join` node as
  `conditions: [{left_col, right_col, operator}]`, always present (empty array when the ON clause
  has no column-to-column comparison). Columns are qualified with the resolved base table name.
  *Cost if wrong*: consumers expecting the fields directly on the node must read `conditions[]`.
- **R7 (unqualified resolution)** — unqualified columns resolve only when the statement has one
  SELECT scope, one physical table, and no CTE; otherwise they are omitted rather than guessed
  (Constitution V). *Cost if wrong*: some unambiguous-but-nested columns are not represented.
- **R8 (full-suite failures)** — `pytest __tests__ -q -m "not live"` reports **8 failed, 67 passed,
  3 skipped, 7 deselected, 1 xfailed, 1 xpassed**. All 8 failures are in `test_specs.py`
  (general-rule YAML coverage, TS rule-ID parity, notes corpus inventory, router corpus,
  industrial-ml subareas, TS rule implementation) and cannot be caused by this change:
  `test_specs.py` never invokes `parse_sql_ast.py` and never reads `schema.cypher`. Reported by
  name; not fixed (out of Week 5 scope). *Cost if wrong*: an unrelated regression could hide in
  that list.

### Phase 4 — T025 (complete; US2 remains in progress)

- **T025 PASS** — `test_schema_declares_namespaced_ast_constraints` added to
  `__tests__/test_parse_sql_ast_graph.py`; it asserts the exact seven namespaced constraints
  (`repo_id`, `scan_id`, `file_identity`, `model_identity`, `table_identity`,
  `column_identity`, `join_identity`) already present from T028. AST suite 20 passed; offline
  suite 78 passed, 3 skipped, 7 deselected, 1 xfailed, 0 failed. No schema statement was
  applied and Neo4j was not mutated.
- **R9 (T025 test location)** — the task names `__tests__/test_specs.py`, but this batch's allowed
  scope permits test changes only in `__tests__/test_parse_sql_ast_graph.py`. The assertion is
  relocated there, consistent with R5, and remains exact. *Cost if wrong*: the task text and the
  file layout differ; tracked here and in the Week 5 report.
- **Not done**: T026–T036 (US2), T037–T042 (US3), T043–T060 (final gate) remain open. The full
  section 3 gate must still be re-run before Week 5 can be called complete.
