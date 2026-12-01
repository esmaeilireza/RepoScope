# Data Model: Universal AI Layer and GraphRAG Retrieval Contract

**Feature**: specs/002-graphrag-ai-layer/spec.md
**Date**: 2026-11-26
**Phase**: 1 — Design & Contracts

---

## Entities

### Rule

- **Description**: An audit rule with an ID, profile, severity, evaluation prompt, and references. The anchor entity for retrieval.
- **Fields**:
  - `id: string` — e.g., `webapp-csp-sem-001`. Must match YAML spec ID (Constitution V).
  - `profile: string` — `webapp | dataops | iiot | general | cross`.
  - `severity: "critical" | "error" | "warning" | "info"`.
  - `evaluation_prompt: string` — the LLM prompt template.
  - `references: string[]` — fallback grounding when retrieval fails.
  - `status: "active" | "draft"` — only active rules emit findings.
- **Relationships**:
  - `(:Rule)-[:CITES_CHUNK]->(:Chunk)` — chunks retrieved for this rule.
  - `(:Rule)-[:APPLIES_TO]->(:Profile)`.
  - `(:Rule)-[:GROUNDED_IN]->(:Concept)`.
- **Validation**: `id` must exist in `public/knowledge/specs.json` (parity gate).

### Concept

- **Description**: A knowledge concept (e.g., "surrogate keys", "CSP hardening") described in engineering books.
- **Fields**:
  - `id: string` — slug, e.g., `surrogate-keys`.
  - `name: string` — human-readable label.
  - `domain: string` — e.g., `dataops`, `webapp`, `iiot`.
- **Relationships**:
  - `(:Concept)-[:DESCRIBED_IN]->(:Book)`.
  - `(:Chunk)-[:MENTIONS]->(:Concept)`.
  - `(:Rule)-[:GROUNDED_IN]->(:Concept)`.

### Book

- **Description**: An engineering book that is the source of concepts.
- **Fields**:
  - `id: string` — slug, e.g., `designing-data-intensive-applications`.
  - `title: string` — full book title.
  - `authors: string[]`.
- **Relationships**:
  - `(:Chunk)-[:FROM_BOOK]->(:Book)`.
  - `(:Concept)-[:DESCRIBED_IN]->(:Book)`.

### Profile

- **Description**: An audit profile that groups rules by domain.
- **Fields**: `id: string` — `webapp`, `dataops`, `iiot`, etc.
- **Relationships**: `(:Rule)-[:APPLIES_TO]->(:Profile)`, `(:Chunk)-[:BELONGS_TO_PROFILE]->(:Profile)`.

### Domain

- **Description**: A broader domain grouping (may overlap with Profile).
- **Fields**: `id: string`.
- **Relationships**: chunks link to domains for cross-profile retrieval.

### Document

- **Description**: A Markdown file ingested from `docs/notes/`.
- **Fields**:
  - `path: string` — relative path, e.g., `docs/notes/webapp/csp-guide.md`.
  - `hash: string` — content hash for deterministic re-ingestion detection.
- **Relationships**: `(:Document)-[:HAS_CHUNK]->(:Chunk)`.

### Chunk

- **Description**: A heading-scoped section of a Document. The unit of retrieval.
- **Fields**:
  - `id: string` — deterministic ID, e.g., `chunk:{docPath}:{heading-slug}:{index}`.
  - `heading: string` — the heading text that scopes this chunk.
  - `text: string` — the chunk body (truncated to `maxChars` at retrieval time, not stored truncated).
  - `doc_path: string` — parent document path.
- **Relationships**:
  - `(:Document)-[:HAS_CHUNK]->(:Chunk)`.
  - `(:Chunk)-[:MENTIONS]->(:Concept)`.
  - `(:Chunk)-[:FROM_BOOK]->(:Book)`.
  - `(:Chunk)-[:BELONGS_TO_PROFILE]->(:Profile)`.
  - `(:Rule)-[:CITES_CHUNK]->(:Chunk)`.
- **Validation**: `text` must not exceed the copyright threshold (full-book heuristic in ingestion). Every chunk must have at least one `MENTIONS` or `FROM_BOOK` link (no ungrounded chunks).

### RetrievedChunk (runtime interface)

- **Description**: The TypeScript interface returned by `retrieveChunksForRule()`. This is the machine-readable contract between the retriever and the semantic runner.
- **Fields** (TypeScript interface — see contracts/retrieval-contract.md):
  - `chunkId: string`
  - `text: string` — truncated to `maxChars`
  - `book?: string`
  - `concept?: string`
  - `profile?: string`
  - `domain?: string`
  - `score?: number` — deterministic score used for ordering
- **Validation**: exhaustive type, no `any` (Constitution IV). Ordering is deterministic (Constitution II).

### MappingFile (`docs/notes/_mapping.yaml`)

- **Description**: Deterministic, version-controlled mapping from books to concepts to Markdown files to headings.
- **Shape**:
  ```yaml
  books:
    "Designing Data-Intensive Applications":
      id: designing-data-intensive-applications
      concepts:
        surrogate-keys:
          files:
            - docs/notes/dataops/the-data-warehouse-toolkit.md
          headings:
            - "Surrogate Keys"
  ```
- **Validation**: every file path must exist; every heading must exist in the file; deterministic ordering of keys.

---

## State Transitions

### Retrieval lifecycle per rule evaluation

```text
[Rule evaluated]
  → query Neo4j for chunks (CITES_CHUNK / MENTIONS / GROUNDED_IN)
  → if Neo4j reachable AND chunks found: order deterministically, apply limit, truncate to maxChars → RetrievedChunk[]
  → if Neo4j unreachable OR zero chunks: FAIL OPEN → use rule.references as fallback grounding, RetrievedChunk[] = []
  → prompt payload = {rule, criteria, retrieved_chunks, file, content, output_contract}
  → LLM call (JSON mode)
  → if response parses as {passed, score, missing, reasoning}: emit/pass finding with retrieval metadata
  → if response unparseable or LLM fails: FAIL OPEN → no finding emitted
```

### Ingestion lifecycle

```text
[ingest_markdown.py run]
  → read docs/notes/_mapping.yaml
  → for each book→concept→file→heading: locate file, verify heading exists, extract chunk text
  → copyright heuristic check (reject full-book-sized files)
  → upsert Document + Chunk nodes in Neo4j, link MENTIONS / FROM_BOOK / BELONGS_TO_PROFILE
  → link Rule-[:CITES_CHUNK]->Chunk for rules grounded in that concept
  → emit deterministic manifest (chunk IDs, counts, hashes) — identical across runs
```

---

## Validation Rules (from spec FR-001..FR-008)

| Rule | Validation |
|---|---|
| FR-001 | `retrieveChunksForRule(ruleId, {profile?, domain?, limit?, maxChars?})` returns `Promise<ReadonlyArray<RetrievedChunk>>` |
| FR-002 | Ingestion creates Document/Chunk nodes; refuses full-book text |
| FR-003 | Runner calls retriever before every LLM prompt; payload has `retrieved_chunks` field |
| FR-004 | Prompt payload is valid JSON with required keys; LLM response parses strictly or fails open |
| FR-005 | Zero chunks / Neo4j down → fallback to `rule.references`; no fabricated findings |
| FR-006 | Finding metadata includes `retrieval.chunkIds`, `retrieval.books`, `retrieval.concepts` |
| FR-007 | Mapping file is deterministic YAML; ingestion manifest identical across runs |
| FR-008 | `text` in RetrievedChunk ≤ `maxChars` |
