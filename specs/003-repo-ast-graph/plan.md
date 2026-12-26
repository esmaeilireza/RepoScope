# Implementation Plan: Repository AST Graph Ingestion

**Branch**: `[003-repo-ast-graph]` | **Date**: 2026-12-09 | **Spec**: specs/003-repo-ast-graph/spec.md

**Input**: Feature specification from `/specs/003-repo-ast-graph/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command; its definition describes the execution workflow.

## Summary

Move RepoScope from "SQL AST violation detection" to "repository structure represented as graph nodes and edges". The existing sqlglot-based parser (`scripts/kg/parse_sql_ast.py`) keeps emitting its current violation payload and additionally emits a deterministic `graph` fragment (`nodes` and `edges`). A new ingestion script (`scripts/kg/ingest_repo_graph.py`) writes those fragments into Neo4j under a `repo_id` + freshly generated `scan_id` namespace, so repeated scans coexist without polluting each other. Structural findings are extended with typed `ast_ref` metadata that points back to the exact graph node (kind, file, line, column). Layer 2 detection semantics and rule YAML are unchanged.

## Technical Context

**Language/Version**: Python 3.11+ for `scripts/kg/` tooling (sqlglot already present); TypeScript 5.x for the finding-metadata path (`lib/knowledge/structural.ts`, `lib/types.ts`)

**Primary Dependencies**: `sqlglot` (existing parser), Neo4j 5.x Python driver usage pattern already established by `scripts/kg/seed.py`, `pytest` for Python acceptance tests, `jest`/`ts-jest` for TypeScript unit tests

**Storage**: Neo4j graph at the endpoint/credentials already configured for `scripts/kg/seed.py`; no new store, no local database file

**Testing**: existing acceptance suite `__tests__/test_specs.py` (offline subset), Jest unit tests for `ast_ref` metadata, plus the four Cypher acceptance queries mandated by `roadmap.md` Week 5

**Target Platform**: Node.js CLI (`scripts/reposcope-audit.ts`) + Python `scripts/kg/` tooling; Next.js UI unchanged

**Project Type**: layered audit orchestrator — Layer 1 deterministic, Layer 2 SQL AST structural, Layer 3 semantic LLM, Layer 4 citation grounding. This feature extends Layer 2's output surface and adds a graph writer beside the existing knowledge-graph writers.

**Performance Goals**: parser stays linear in file size; one Neo4j transaction per file; deterministic node/edge ordering so two runs over identical input produce byte-identical fragments; re-scan cost proportional to changed files only if a later optimization is approved (not required this week)

**Constraints**: no temporary files in the project root (graph fragments travel over stdin/stdout); no writes outside `<PROJECT_ROOT>`; no `any` in public TypeScript APIs (Constitution IV); no rule-ID or YAML changes (Constitution V); nothing pushed to GitHub; prior scans must never be deleted or mutated

**Scale/Scope**: 7 node labels (Repo, Scan, File, Model, Table, Column, Join), 5 edge types (HAS_SCAN, CONTAINS, DEFINES, READS_FROM, HAS_COLUMN, JOINS_ON), and the three dbt fixtures as graph inputs. ~40 rules and the remaining knowledge-graph labels are untouched.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Gates determined based on `.specify/memory/constitution.md` v1.0.0**:

1. **Code Quality gate** (Principle I): the parser extension must reuse the existing `parse_sql_ast.py` structures rather than fork a second parser; no dead code, no untyped Python; the ingestion script must be independently runnable and documented. PASS by design — plan reuses both.
2. **Deterministic Evaluation gate** (Principle II): node and edge ordering must be fixed (sorted by kind, then name/path), and the graph content must be identical for identical input. Scan identity is intentionally unique per run; the *content* is reproducible while the *scan label* is not, and this distinction is recorded in `research.md` Decision 4. PASS with the documented distinction.
3. **Structural Grounding gate** (Principle III): every structural finding must be traceable to the AST node that produced it. This feature is the mechanism that satisfies the gate, via `ast_ref`. PASS by construction.
4. **Strict TypeScript Safety gate** (Principle IV): `ast_ref` must be a typed interface (`AstRef`), not `any`. `buildStructuralFinding` currently widens with `as any`; the new field must be added to the `Finding` type rather than appended dynamically. PASS, with the existing widening treated as debt to remove in this feature's scope.
5. **YAML/TypeScript Rule-ID Parity gate** (Principle V): no rule IDs, profiles, or YAML files change. PASS trivially.
6. **No Ungrounded Citations gate** (Principle V): `ast_ref` may only reference nodes that exist in the emitted fragment for the same `scan_id`; the ingester must reject or skip dangling references rather than invent them. PASS by validation rule VR-4.

**Post-Phase-1 re-check**: no gate was weakened by the design. One tension (determinism vs. per-run scan identity) is resolved explicitly in `research.md` Decision 4 and recorded in Complexity Tracking below.

## Project Structure

### Documentation (this feature)

```text
specs/003-repo-ast-graph/
  spec.md                     (existing — user stories, acceptance scenarios)
  checklists/requirements.md  (this plan phase — quality checklist)
  plan.md                     (this file)
  research.md                 (Phase 0 decisions)
  data-model.md               (Phase 1 entities, edges, namespacing)
  tasks.md                    (NOT YET CREATED — Phase 2, pending approval)
```

### Source Code (repository root)

```text
scripts/kg/
  parse_sql_ast.py            MODIFY  — add `graph` fragment to the JSON output
  ingest_repo_graph.py        ADD     — namespaced Neo4j writer (FAR-2, approved)
  schema.cypher               MODIFY  — Repo/Scan/File/Model/Table/Column/Join
                                        constraints (FAR-3, approved)

lib/knowledge/
  structural.ts               MODIFY  — carry ast_ref through to the finding

lib/
  types.ts                    MODIFY  — typed AstRef interface on Finding metadata

__tests__/
  test_specs.py               MODIFY  — acceptance assertions for graph output
                                        and ast_ref (Phase 2, after tasks.md)
```

**Structure Decision**: the feature lives in the existing `scripts/kg/` graph
tooling directory and the existing structural layer. No new top-level
directory is created; the only new directory in the repository is the spec
folder `specs/003-repo-ast-graph/`, following the established
`specs/00N-<feature>/` pattern.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| `scan_id` differs on every run while graph content must be deterministic (Principle II tension) | Prior scans must survive a re-scan, so scan identity cannot be a pure function of input alone | Deterministic `scan_id` would either overwrite the previous scan (fails the "do not pollute prior scans" exit criterion) or require destructive deletes |
| `HAS_COLUMN` edge added beyond the roadmap's example edges | Without it, `Column` nodes are reachable only through `Join`, so "which columns exist" is unanswerable unless joined | Deriving columns from `Join:JOINS_ON` only would answer a different question than the Week 5 goal statement |

## Phase 0 — Research

See `research.md`. Eight decisions are recorded: parser reuse, fragment
contract, namespacing scheme, scan identity, transport without temp files,
Neo4j write strategy, `ast_ref` typing, and non-coupling of CLI rendering
from Neo4j writes. No unresolved NEEDS CLARIFICATION items remain.

## Phase 1 — Design

See `data-model.md`. It defines the seven node labels and six edge types
with their identity keys, the composite uniqueness constraints required for
namespace isolation, the scan lifecycle, and validation rules VR-1..VR-6
that map to the spec's acceptance scenarios and to the Week 5 exit criteria.

## Phase 2 — Task Outline (breakdown deferred)

The task breakdown (`tasks.md`) is intentionally not created in this step.
When approved, it will be derived from this plan in dependency order:

1. Extend `parse_sql_ast.py` to emit `graph` and add deterministic ordering.
2. Add `Repo`/`Scan`/`File`/`Model`/`Table`/`Column`/`Join` constraints to
   `schema.cypher`.
3. Create `scripts/kg/ingest_repo_graph.py` with stdin transport and
   per-file transactions.
4. Add typed `AstRef` to `lib/types.ts` and populate it in
   `buildStructuralFinding`.
5. Add acceptance assertions and run the Week 5 Cypher queries.
6. Run the full Mandatory End-of-Week Gate and paste the Week End Report.

## Next Step

Await approval of `tasks.md` creation. No parser or ingestion code is written
until the task breakdown is finalized, per the Week 4/5 instruction set.
