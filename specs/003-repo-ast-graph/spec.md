# Feature Specification Universal Repository AST Graph Ingestion

**Feature Branch** `[003-repo-ast-graph]`
**Status** Proposed

**Input** "Add repository SQL AST graph ingestion for dbt models. Extend the SQL parser to emit graph nodes and edges. Ingest them into Neo4j under repo_id and scan_id namespaces. Link structural findings to AST graph references."

## User Scenarios & Testing

The system must transition from pure SQL AST violation detection to fully mapped repository structure representation in Neo4j. This allows the system to answer architectural queries regarding models, tables, columns, and joins. 

**User Story 1 AST Parser Graph Emission** (Priority P1)
The agent extends the existing SQL parser to emit a `graph` fragment containing `nodes` (Model, Table, Column, Join) and `edges` (READS_FROM, JOINS_ON).
*   **Independent Test** Execute `parse_sql_ast.py` on a valid dbt model. Verify the JSON output contains a populated `graph` object.
*   **Acceptance Scenarios**
    1. **Given** a dbt file containing joins, **When** parsed, **Then** the JSON output includes nodes of kind `Join`, `Model`, `Table`, and `Column` along with the corresponding edges.

**User Story 2 Namespaced Neo4j Ingestion** (Priority P1)
The agent implements an ingestion script (`ingest_repo_graph.py`) that accepts the graph fragments and writes them to Neo4j. All nodes must be scoped to `repo_id` and a newly generated `scan_id`.
*   **Independent Test** Run the ingestion script multiple times for the same repo. Verify Neo4j queries isolate nodes by `scan_id` and do not pollute prior scans.
*   **Acceptance Scenarios**
    1. **Given** a parsed graph fragment, **When** ingested, **Then** a Neo4j query for `(:Repo)-[:HAS_SCAN]->(:Scan)` correctly returns the isolated graph structure. No temporary files are written to the project root.

**User Story 3 Link Structural Findings to AST References** (Priority P2)
The agent updates the structural evaluation payload so that identified violations carry precise metadata linking them back to the AST graph.
*   **Independent Test** Inspect the structural evaluation output.
*   **Acceptance Scenarios**
    1. **Given** a structural rule violation, **When** the finding is built, **Then** the metadata includes `ast_ref` containing the file, line, and node kind.
