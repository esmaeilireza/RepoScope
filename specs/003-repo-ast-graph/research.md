# Research: Repository AST Graph Ingestion

**Date**: 2026-12-09 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This document records the Phase 0 decisions for Week 5. Each decision lists
the choice, the rationale, and the alternative that was rejected. All
decisions were derived from `roadmap.md` Week 5, the existing code in
`scripts/kg/` and `lib/knowledge/structural.ts`, and
`.specify/memory/constitution.md` v1.0.0.

## Decision 1: Extend the existing sqlglot parser, do not fork a second parser

**Choice**: Add a `graph` key to the JSON already produced by
`scripts/kg/parse_sql_ast.py`.

**Rationale**: The parser already builds the structures needed for the graph
(`self.file`, `self.model_type`, table/alias resolution, joins, columns,
violations). A second parser would duplicate dialect handling, the dbt Jinja
skip behaviour, and the dedupe logic, and would immediately drift. Constitution
Principle I (Code Quality) and Principle II (Deterministic Evaluation) both
favour one emission path.

**Rejected**: A new `parse_repo_graph.py` that re-parses every file. It would
double parse cost and create a second source of truth for "what the AST is".

## Decision 2: Fragment contract — additive and post-processed

**Choice**: The parser's JSON gains exactly one new top-level key:

```json
"graph": {
  "repo_id": null,
  "scan_id": null,
  "nodes": [{"kind": "Model", "name": "fct_orders"}],
  "edges": [{"type": "READS_FROM", "from": "Model:fct_orders", "to": "Table:orders"}]
}
```

`repo_id` and `scan_id` are left `null` by the parser (it does not know them);
the ingester stamps them. Node and edge arrays are sorted deterministically
(by `kind` then `name`, and by `type` then `from` then `to`) before emission.

**Rationale**: Keeps the parser a pure function of the file, so it stays
testable in isolation and cannot accidentally write to Neo4j. Namespacing is
the ingester's responsibility, which is also where the scan is created.

**Rejected**: Having the parser accept `--repo-id`/`--scan-id`. It would make
the parser stateful with respect to the scan and break its pure-function
contract.

## Decision 3: Namespacing — `repo_id` and `scan_id` on every namespaced node

**Choice**: Every graph node except `Repo` carries both `repo_id` and
`scan_id` as properties, and node identity is the composite
`(repo_id, scan_id, natural key)`. `Repo` is keyed by `repo_id` alone and is
shared across scans; each scan hangs off it via `HAS_SCAN`.

**Rationale**: Two scans of the same repository must not collide on
`Model {name: "fct_orders"}`. A single global unique constraint on `name`
would make the second scan overwrite the first, violating the Week 5 exit
criterion "Re-scanning the same repo does not pollute prior scans".

**Rejected**: Namespacing by prefixing names (`scan42:fct_orders`). It breaks
the roadmap's acceptance query `MATCH (m:Model {name: "fct_orders"})`, and it
leaks scan identity into user-facing names.

## Decision 4: Scan identity is unique per run; graph content is deterministic

**Choice**: `scan_id` = `<repo_id>-<UTC compact timestamp>-<digest8>`, where
`digest8` is the first 8 hex characters of a SHA-256 over the sorted list of
`(path, content)` pairs that were parsed.

**Rationale**: The Week 5 exit criteria require determinism of the *graph*
("identical input → identical nodes/edges") while also requiring that a
re-scan does not pollute a prior scan. Those two goals are compatible only if
scan identity and scan content are separated: content is reproducible, scan
labels are not. The digest component makes the content lineage auditable, and
the timestamp guarantees monotonic, non-colliding scans.

**Rejected**: A purely content-derived `scan_id`. Re-parsing unchanged code
would produce the same ID and either overwrite the prior scan or force
destructive deletes — both violate the exit criteria.

## Decision 5: Transport over stdin/stdout — never temporary files

**Choice**: `ingest_repo_graph.py` reads one JSON graph fragment per line
(JSONL) from stdin, or from an explicit `--input <path>` inside the project
root when a human runs it manually. It never writes intermediate files.

**Rationale**: `roadmap.md` Week 5 task 2 states "Do not write temporary files
into project root", while the global safety rules forbid writing outside the
project root. A pipe satisfies both: no file is created anywhere. It also
keeps the CLI free of cleanup responsibilities.

**Rejected**: `mktemp`/`os.tmpdir()` staging. It writes outside the project
root, which Safety Rule 1 forbids for this project.

## Decision 6: Neo4j write strategy — batched MERGE, one transaction per file

**Choice**: For each file fragment, open one transaction and `MERGE` the
`File`, `Model`, `Table`, `Column`, and `Join` nodes on their composite keys,
then `MERGE` the edges. `Scan` is created once at the start of the run;
`Repo` is merged idempotently. Prior scans are never deleted, updated, or
pruned.

**Rationale**: Idempotency within a scan makes a retried run safe. Per-file
transactions bound the blast radius of a bad fragment and keep memory flat on
large repositories. Never deleting preserves history for audit.

**Rejected**: One giant transaction for the whole repo (memory growth, all-or-
nothing failure) and `CREATE` without `MERGE` (duplicate nodes on retry).

## Decision 7: `ast_ref` is a typed interface, not a dynamic property

**Choice**: Define `AstRef` in `lib/types.ts`:

```ts
export interface AstRef {
  kind: "Model" | "Table" | "Column" | "Join";
  file: string;
  line: number | null;
  column?: string;
  table?: string;
}
```

and attach it as a declared `astRef` field on structural findings rather than
appending it through an `as any` cast.

**Rationale**: Constitution Principle IV forbids `any` in public APIs.
`buildStructuralFinding` currently widens findings with `as any`; adding
another dynamic field would deepen that debt. A declared field is checkable at
compile time and survives refactors.

**Rejected**: Extending the existing `Record<string, unknown>` metadata bag
without a type. It compiles but cannot be verified, and reviewers cannot tell
which fields are contractual.

## Decision 8: Keep CLI rendering decoupled from Neo4j writes

**Choice**: Graph emission is passive. The audit CLI consumes the parser's
JSON and ignores the `graph` key unless graph ingestion is explicitly
requested. Ingestion is a separate, explicitly invoked script.

**Rationale**: `roadmap.md` Week 5 instructs use of `codebase-memory-mcp` to
"ensure the new graph ingestion does not accidentally couple CLI rendering
with Neo4j writes". Coupling would make every audit require a reachable Neo4j
and would turn a read-only audit into a write operation.

**Rejected**: Writing the graph as a side effect of `pnpm reposcope`. It
changes the audit's failure modes and makes the Week 4 fail-open guarantees
depend on graph write availability.

## Decision 9: Add `HAS_COLUMN` between `Table` and `Column`

**Choice**: Emit `(:Table)-[:HAS_COLUMN]->(:Column)` in addition to the
roadmap's `READS_FROM` and `JOINS_ON` edges.

**Rationale**: The Week 5 goal is to answer "what models, tables, columns, and
joins exist". With only `JOINS_ON`, a column is reachable only if it is part
of a detected join, so the column inventory is incomplete by construction.
`HAS_COLUMN` makes the table→column structure explicit and cheap to query.

**Rejected**: Reconstructing columns from `Join` nodes. It answers "which
columns are joined", which is a different question and silently drops the
columns that never appear in a join.

## Decision 10: dbt Jinja templates emit no graph

**Choice**: When the parser returns the existing
`skipped_reason = "dbt_jinja_template_requires_compilation"`, the `graph`
object is present but empty (`nodes: []`, `edges: []`), and the ingester skips
the fragment without error.

**Rationale**: This preserves the parser's documented refusal to mis-parse
templates. Emitting a guessed graph would be worse than emitting none, and
would violate the anti-fabrication stance that governs the rest of the tool.

**Rejected**: Best-effort regex extraction of `{{ ref(...) }}` names to build a
partial graph. It would fabricate structure that the AST never confirmed.

## Resolved NEEDS CLARIFICATION

| Question | Resolution |
|----------|------------|
| Where does `repo_id` come from? | The `--repo-id` argument, defaulting to the fixture/repository directory name (e.g. `broken-dbt`), matching the roadmap queries. |
| Where does `scan_id` come from? | Generated by the ingester per Decision 4; never supplied by the parser. |
| Are prior scans pruned? | No. Retention policy is explicitly out of scope for Week 5 (see spec checklist Notes). |
| Do rule IDs or YAML change? | No. Only the finding metadata gains `astRef`. |
| What if Neo4j is unreachable during ingestion? | The ingester exits non-zero with a clear message; the audit CLI is unaffected because it never writes (Decision 8). |
| What about multi-dialect SQL? | Unchanged: the parser's existing `--dialect`/auto-detection applies; the graph is built from the same parsed tree. |
