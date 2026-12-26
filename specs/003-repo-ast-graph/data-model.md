# Data Model: Repository AST Graph Ingestion

**Date**: 2026-12-09 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

## Overview

The feature adds a second graph in the same Neo4j instance: a repository
structure graph, separate from the existing knowledge graph (`Rule`,
`Concept`, `Book`, `Profile`, `Chunk`). Nothing in the knowledge graph is
renamed or reused, so the two graphs cannot collide.

The structure graph answers "what exists here", not "what is wrong":

```text
Repository AST graph  :  What models, tables, columns, and joins exist?
Layer 2 violations    :  Does this SQL model violate a rule?
```

## Namespacing contract

Every structure-graph node except `Repo` carries `repo_id` and `scan_id`.
Identity of a namespaced node is the triple
`(repo_id, scan_id, <natural key>)`, enforced by composite uniqueness
constraints. This is the isolation mechanism: two scans of the same
repository produce two disjoint node sets, and neither can overwrite the
other.

| Concept | Property | Scope |
|---------|----------|-------|
| Repository identity | `repo_id` | Shared across all scans of that repo |
| Scan identity | `scan_id` | Unique per ingestion run |
| Node identity | `(repo_id, scan_id, natural key)` | Isolated per scan |
| Prior scans | never deleted, never updated | Preserved for audit |

`scan_id` format: `<repo_id>-<YYYYMMDDTHHMMSSZ>-<digest8>`, where `digest8` is
the first 8 hex chars of SHA-256 over the sorted `(path, content)` pairs that
were parsed (see `research.md` Decision 4).

## Entities

### Repo

The repository root being scanned. One node per repository, shared by every
scan of it.

| Property | Type | Required | Notes |
|----------|------|----------|-------|
| `id` | string | yes | Natural key; equals `repo_id` (e.g. `broken-dbt`) |
| `path` | string | no | Repo-relative or tokenised path only (`<PROJECT_ROOT>`), never a machine path |
| `first_seen` | datetime | yes | Set on first merge |

Constraint: `Repo.id` unique.

### Scan

One ingestion run. The unit of isolation and of audit history.

| Property | Type | Required | Notes |
|----------|------|----------|-------|
| `id` | string | yes | `scan_id`, unique |
| `repo_id` | string | yes | Owning repository |
| `started_at` | datetime | yes | UTC |
| `finished_at` | datetime | no | Set on success |
| `status` | enum | yes | `running` → `completed` \| `failed` |
| `source_digest` | string | yes | 64-hex SHA-256 of the parsed inputs |
| `file_count` | integer | no | Number of fragments ingested |

Constraint: `Scan.id` unique. Index on `(repo_id, started_at)` for
"latest scan" lookups.

### File

A parsed source file inside the scan.

| Property | Type | Required | Notes |
|----------|------|----------|-------|
| `repo_id` | string | yes | Namespace |
| `scan_id` | string | yes | Namespace |
| `path` | string | yes | Repo-relative path (e.g. `models/marts/facts/fct_orders.sql`) |
| `model_type` | string | no | `fact` / `dim` / `staging` / `unknown` from the parser |

Identity: `(repo_id, scan_id, path)`.

### Model

A dbt model defined by a file.

| Property | Type | Required | Notes |
|----------|------|----------|-------|
| `repo_id` | string | yes | Namespace |
| `scan_id` | string | yes | Namespace |
| `name` | string | yes | e.g. `fct_orders` |
| `model_type` | string | no | Mirrors `File.model_type` |
| `file_path` | string | yes | Denormalised for cheap queries |

Identity: `(repo_id, scan_id, name)`.

### Table

A physical/logical table read by a model.

| Property | Type | Required | Notes |
|----------|------|----------|-------|
| `repo_id` | string | yes | Namespace |
| `scan_id` | string | yes | Namespace |
| `name` | string | yes | e.g. `orders`, `dim_customers` |
| `alias` | string | no | SQL alias, e.g. `o` |
| `file_path` | string | yes | Denormalised |

Identity: `(repo_id, scan_id, name, alias)`. `alias` participates so the same
table referenced under two aliases in one file stays distinguishable.

### Column

A column referenced on a table.

| Property | Type | Required | Notes |
|----------|------|----------|-------|
| `repo_id` | string | yes | Namespace |
| `scan_id` | string | yes | Namespace |
| `table` | string | yes | Owning table name (matches `Table.name`) |
| `name` | string | yes | e.g. `customer_id` |
| `file_path` | string | yes | Denormalised |

Identity: `(repo_id, scan_id, table, name)`.

### Join

A detected join between two tables.

| Property | Type | Required | Notes |
|----------|------|----------|-------|
| `repo_id` | string | yes | Namespace |
| `scan_id` | string | yes | Namespace |
| `name` | string | yes | `left.right` (e.g. `orders.dim_customers`) |
| `left_table` | string | yes | |
| `right_table` | string | yes | |
| `line` | integer | no | 1-based source line |
| `file_path` | string | yes | Denormalised |

Identity: `(repo_id, scan_id, name)`.

## Edges

| Type | From → To | Meaning |
|------|-----------|---------|
| `HAS_SCAN` | `Repo` → `Scan` | This repository was scanned |
| `CONTAINS` | `Scan` → `File` | This scan parsed this file |
| `DEFINES` | `File` → `Model` | This file defines this model |
| `READS_FROM` | `Model` → `Table` | The model reads this table |
| `HAS_COLUMN` | `Table` → `Column` | The table structurally has this column (added; see research Decision 9) |
| `JOINS_ON` | `Join` → `Column` | The join predicate uses this column |

`READS_FROM` and `JOINS_ON` are exactly the roadmap's required edges.
`HAS_COLUMN` is the documented addition that makes the column inventory
answerable.

All edges are created with `MERGE` so a retried ingestion cannot duplicate
them.

## Fragment contract (parser → ingester)

`scripts/kg/parse_sql_ast.py` adds one top-level key to its existing JSON.
`repo_id` and `scan_id` are `null` from the parser and stamped by the
ingester.

```json
{
  "file": "models/marts/facts/fct_orders.sql",
  "model_type": "fact",
  "violations": [],
  "graph": {
    "repo_id": null,
    "scan_id": null,
    "nodes": [
      {"kind": "Model",  "name": "fct_orders"},
      {"kind": "Table",  "name": "orders",        "alias": "o"},
      {"kind": "Table",  "name": "dim_customers", "alias": "c"},
      {"kind": "Column", "table": "orders",        "name": "customer_id"},
      {"kind": "Column", "table": "dim_customers", "name": "customer_id"},
      {"kind": "Join",   "name": "orders.dim_customers"}
    ],
    "edges": [
      {"type": "READS_FROM", "from": "Model:fct_orders", "to": "Table:orders"},
      {"type": "READS_FROM", "from": "Model:fct_orders", "to": "Table:dim_customers"},
      {"type": "JOINS_ON",   "from": "Join:orders.dim_customers", "to": "Column:orders.customer_id"},
      {"type": "JOINS_ON",   "from": "Join:orders.dim_customers", "to": "Column:dim_customers.customer_id"}
    ]
  }
}
```

Ordering is deterministic: nodes sorted by `(kind, name)`, edges by
`(type, from, to)`. When the file is a dbt Jinja template, the parser keeps
`skipped_reason` and emits `graph` with empty arrays.

## Schema additions (`scripts/kg/schema.cypher`)

Appended to the existing constraints; the knowledge-graph constraints are
untouched.

```cypher
CREATE CONSTRAINT repo_id IF NOT EXISTS
  FOR (r:Repo) REQUIRE r.id IS UNIQUE;

CREATE CONSTRAINT scan_id IF NOT EXISTS
  FOR (s:Scan) REQUIRE s.id IS UNIQUE;

CREATE CONSTRAINT file_identity IF NOT EXISTS
  FOR (f:File) REQUIRE (f.repo_id, f.scan_id, f.path) IS UNIQUE;

CREATE CONSTRAINT model_identity IF NOT EXISTS
  FOR (m:Model) REQUIRE (m.repo_id, m.scan_id, m.name) IS UNIQUE;

CREATE CONSTRAINT table_identity IF NOT EXISTS
  FOR (t:Table) REQUIRE (t.repo_id, t.scan_id, t.name, t.alias) IS UNIQUE;

CREATE CONSTRAINT column_identity IF NOT EXISTS
  FOR (c:Column) REQUIRE (c.repo_id, c.scan_id, c.table, c.name) IS UNIQUE;

CREATE CONSTRAINT join_identity IF NOT EXISTS
  FOR (j:Join) REQUIRE (j.repo_id, j.scan_id, j.name) IS UNIQUE;

CREATE INDEX scan_by_repo IF NOT EXISTS
  FOR (s:Scan) ON (s.repo_id, s.started_at);
```

Composite uniqueness requires Neo4j 5.7 or newer. If the installed server is
older, the equivalent guard is a Python-side pre-check plus a single-property
`(repo_id, scan_id)` index pair; this must be confirmed against the running
server before the tasks are finalized.

## Runtime AST reference (`AstRef`)

Structural findings carry the reference that produced them.

```ts
export interface AstRef {
  kind: "Model" | "Table" | "Column" | "Join";
  file: string;          // repo-relative path
  line: number | null;   // 1-based
  column?: string;       // Column.name, when applicable
  table?: string;        // owning table, when applicable
}
```

Finding metadata becomes:

```ts
metadata: {
  layer: "structural",
  repo_id: string,
  scan_id: string,
  ast_ref: AstRef
}
```

`ast_ref` must resolve to a node in the *same* `(repo_id, scan_id)` namespace;
a dangling reference is a validation failure, not a warning (VR-4).

## State transitions

```text
Scan lifecycle
  (none) --ingest start--> running --per-file success--> running
                              |                              |
                              |--file failure (fatal)--> failed
                              |                              |
                              +--all files ok--------------> completed (finished_at set)

Re-scan of the same repo
  Repo (existing, merged) --HAS_SCAN--> Scan#2 (new scan_id)
  Scan#1 and all of its nodes/edges: untouched, still queryable
```

## Validation rules

| ID | Rule | Maps to |
|----|------|---------|
| VR-1 | Every non-`Repo` node carries non-empty `repo_id` and `scan_id` | Spec US2; exit criterion "namespaced graph nodes" |
| VR-2 | Node identity is unique inside `(repo_id, scan_id)` | Exit criterion "does not pollute prior scans" |
| VR-3 | Node and edge arrays are deterministically ordered | Constitution II |
| VR-4 | Every `ast_ref` resolves to an existing node in the same scan | Constitution V (no ungrounded citations) |
| VR-5 | No temporary file is created in the project root or outside it | Safety Rule 1; Week 5 task 2 |
| VR-6 | Edge endpoints exist before the edge is merged | Data integrity |

## Acceptance queries (from roadmap.md Week 5)

```cypher
MATCH (repo:Repo {id: "broken-dbt"})-[:HAS_SCAN]->(:Scan)-[:CONTAINS]->(f:File)
RETURN f.path LIMIT 20;

MATCH (repo:Repo {id: "broken-dbt"})-[:HAS_SCAN]->(:Scan)-[:CONTAINS]->(:File)
      -[:DEFINES]->(m:Model)
RETURN m.name;

MATCH (m:Model {name: "fct_orders"})-[:READS_FROM]->(t:Table)
RETURN t.name;

MATCH (j:Join)-[:JOINS_ON]->(c:Column {name: "customer_id"})
RETURN j, c;
```

Because prior scans coexist, the first two queries return rows from every
scan unless narrowed. The acceptance run must add
`MATCH (s:Scan) WHERE s.id = $scan_id` (or order by `started_at` descending
and take one) to assert the *current* scan. This is a deliberate consequence
of non-destructive re-scans and is noted for the tasks phase.

## Non-goals (Week 5)

- Column-level lineage (Week 6).
- Cross-repository graph merging.
- Scan retention or pruning policy.
- Changing rule YAML, rule IDs, or Layer 2 detection semantics.
- Writing the graph as a side effect of `pnpm reposcope` (research Decision 8).
