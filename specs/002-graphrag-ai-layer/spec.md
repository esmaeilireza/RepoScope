# Feature Specification: Universal AI Layer and GraphRAG Retrieval Contract

**Feature Branch**: `[002-graphrag-ai-layer]`

**Created**: 2026-11-26

**Status**: Draft

**Input**: User description: "Implement the Universal AI Layer and GraphRAG Retrieval Contract: configure structured JSON payloads, define retrieval over curated Markdown, and ensure fail-open rule-reference grounding."

## User Scenarios & Testing *(mandatory)*

The developer/agent needs the semantic evaluation layer (Layer 3) to retrieve relevant engineering knowledge from a curated Markdown corpus before prompting the local LLM. Currently, semantic rules evaluate files without contextual grounding from books/concepts, producing shallow reasoning. The agent must implement GraphRAG-style retrieval so that each semantic rule evaluation is preceded by retrieval of relevant concept chunks from the knowledge graph, with structured JSON payloads exchanged between the retriever, prompt assembler, and LLM. Retrieval failure must fail open to the existing rule-reference grounding rather than crash or fabricate.

**User Story 1 - GraphRAG retrieval over curated Markdown corpus** (Priority: P1)

The agent configures a retrieval pipeline that indexes curated engineering Markdown notes (under `docs/notes/`) into chunked documents linked to concepts, books, profiles, and domains in the knowledge graph. Before each semantic rule evaluation, the runner retrieves the most relevant chunks for that rule and injects them into the LLM prompt.

**Why this priority**: P1 - Without retrieval, semantic evaluations lack grounding and produce ungrounded reasoning, violating the constitution's No Ungrounded Citations principle. This is the core Week 2 deliverable.

**Independent Test**: Run `REPOSCOPE_DEBUG=1 pnpm reposcope --repo . --profile webapp` and verify debug output shows retrieved chunk IDs (or explicit fallback) before each semantic evaluation. Verify Neo4j contains `Chunk` nodes linked to `Rule` via `CITES_CHUNK` relationships.

**Acceptance Scenarios**:
1. **Given** a semantic rule `webapp-csp-sem-001` with grounded concepts, **When** the runner evaluates a file, **Then** the debug output shows retrieved chunk IDs and their source books/concepts before the LLM call.
2. **Given** the Markdown corpus has been ingested, **When** querying Neo4j for `(:Rule {id: "webapp-csp-sem-001"})-[:CITES_CHUNK]->(:Chunk)`, **Then** rows are returned with chunk IDs and headings.

---

**User Story 2 - Structured JSON payload contract for LLM communication** (Priority: P1)

The agent defines a strict structured JSON payload schema for all LLM interactions: the prompt assembly produces a JSON payload containing rule details, evaluation criteria, retrieved chunks, and target file content; the LLM response must conform to a fixed JSON shape (`{passed, score, missing, reasoning}`) with no markdown wrapping or prose outside the JSON fields.

**Why this priority**: P1 - Structured payloads are required for deterministic parsing (Constitution Principle II). Unstructured LLM output breaks the audit pipeline.

**Independent Test**: Inspect the prompt payload sent to Ollama (via debug logging) and verify it is valid JSON containing the required fields. Verify the LLM response parser rejects non-JSON output and fails open.

**Acceptance Scenarios**:
1. **Given** a semantic evaluation is triggered, **When** the prompt is assembled, **Then** the payload sent to the LLM is a single valid JSON object with keys: `rule`, `criteria`, `retrieved_chunks`, `file`, `content`, `output_contract`.
2. **Given** the LLM returns markdown-wrapped JSON or prose, **When** the response parser runs, **Then** parsing fails and the rule fails open (no fabricated finding emitted).

---

**User Story 3 - Fail-open rule-reference grounding on retrieval failure** (Priority: P2)

The agent ensures that when retrieval fails (Neo4j unavailable, no chunks found, or ingestion incomplete), the semantic runner falls back to the existing rule-reference grounding (the `references` field in the YAML rule) rather than crashing or emitting fabricated findings.

**Why this priority**: P2 - Fail-open behavior preserves audit availability when infrastructure is unavailable, per the roadmap's explicit requirement.

**Independent Test**: Stop Neo4j (or point to an unreachable URI), run `pnpm reposcope --repo . --profile webapp`, and verify the audit completes with rule-reference grounding and no fabricated semantic findings.

**Acceptance Scenarios**:
1. **Given** Neo4j is unreachable, **When** the semantic runner attempts retrieval, **Then** it logs a fail-open message and proceeds with rule-reference grounding only.
2. **Given** a rule has no retrieved chunks, **When** evaluation proceeds, **Then** the prompt uses the rule's `references` field as fallback context and no crash occurs.

---

### Edge Cases

- What happens when the Markdown corpus contains copyrighted full-book text? → Ingestion must refuse to store full-book blocks; only curated note excerpts and headings are chunked.
- What happens when retrieval returns chunks exceeding the prompt token budget? → Chunks must be truncated to a configurable character limit (`maxChars`).
- What happens when the same chunk is retrieved for multiple rules? → Cache the retrieval per rule to avoid duplicate Neo4j queries within a single audit run.
- What happens when a rule has no grounding concepts at all? → Retrieval returns empty; runner proceeds with rule-reference fallback (fail-open).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST implement a retrieval module (`lib/semantic/retriever.ts`) that queries the knowledge graph for chunks relevant to a given rule ID, with optional filters for profile, domain, and a result limit.
- **FR-002**: The system MUST ingest curated engineering Markdown (`docs/notes/**/*.md`) into `Document` and `Chunk` nodes via `scripts/kg/ingest_markdown.py`, linking chunks to `Concept`, `Book`, `Profile`, and `Domain` nodes, and refusing full copyrighted book text.
- **FR-003**: The semantic runner (`lib/semantic/runner.ts`) MUST retrieve relevant chunks before each LLM prompt and inject them into the prompt payload under a `retrieved_chunks` field.
- **FR-004**: All LLM prompt payloads MUST be structured JSON with the keys: `rule`, `criteria`, `retrieved_chunks`, `file`, `content`, `output_contract`. LLM responses MUST conform to `{passed: boolean, score: number, missing: string[], reasoning: string}` with no surrounding prose.
- **FR-005**: Retrieval failure (Neo4j unreachable, zero chunks, ingestion missing) MUST fail open to the rule's `references` field; no semantic finding may be fabricated when retrieval or the LLM fails.
- **FR-006**: Each semantic finding MUST carry metadata identifying the retrieval provenance: `metadata.retrieval.chunkIds`, `metadata.retrieval.books`, `metadata.retrieval.concepts`.
- **FR-007**: A deterministic mapping file MUST exist linking books/concepts to Markdown files and headings (e.g., `docs/notes/_mapping.yaml`), so ingestion is deterministic per Constitution Principle II.
- **FR-008**: Retrieved chunk text MUST be truncated to a configurable budget (`maxChars` option on the retriever) to respect prompt size limits.

### Key Entities *(include if feature involves data)*

- **Rule**: An audit rule with an ID, profile, evaluation prompt, and references. Retrieved chunks are linked to rules via `CITES_CHUNK`.
- **Concept**: A knowledge concept (e.g., "surrogate keys") described in a book and mentioned by chunks.
- **Book**: An engineering book (e.g., "Designing Data-Intensive Applications") that describes concepts.
- **Document**: A Markdown file ingested into the knowledge graph.
- **Chunk**: A heading-scoped section of a Document, linked to Concepts, Books, Profiles, and Domains.
- **RetrievedChunk**: The runtime retrieval result returned to the semantic runner, containing `chunkId`, `text`, `book`, `concept`, `profile`, `domain`, and optional `score`.
- **Mapping File**: A YAML file mapping books → concepts → Markdown files → headings, used to make ingestion deterministic.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `scripts/kg/ingest_markdown.py` runs deterministically — two consecutive runs produce identical chunk manifests (same chunk IDs and counts).
- **SC-002**: After ingestion, Neo4j contains `Chunk` nodes and `(:Rule)-[:CITES_CHUNK]->(:Chunk)` relationships for all active grounded rules; a Cypher query for a known rule (e.g., `webapp-csp-sem-001`) returns rows.
- **SC-003**: Debug output (`REPOSCOPE_DEBUG=1 pnpm reposcope --repo . --profile webapp`) shows retrieved chunk IDs (or explicit fallback message) for every semantic rule evaluation.
- **SC-004**: When Neo4j is unreachable, the audit completes without crashing and no fabricated semantic findings are emitted — fail-open verified.
- **SC-005**: LLM prompt payloads are valid JSON (verifiable via debug logs), and response parsing rejects non-JSON output with fail-open behavior.
- **SC-006**: No copyrighted full-book text is stored as a chunk — ingestion manifest contains only curated note excerpts.

## Assumptions

- The curated corpus lives under `docs/notes/` and `docs/specs/`; no external/copyrighted full books are ingested.
- Neo4j is the retrieval backend; `graph.json` is the local fallback representation.
- The local Ollama model (`qwen2.5:7b`) supports JSON-mode output; prompt payloads are kept within its context window via chunk truncation.
- The mapping file format is YAML with `books → concepts → files → headings` structure.
- Retrieval ranking is deterministic (fixed ordering by chunk ID or a fixed scoring function) per Constitution Principle II.

## Notes

- This specification covers Week 2 of the roadmap: "Define the GraphRAG Retrieval Contract." Implementation (Week 3) will build `scripts/kg/ingest_markdown.py` and `lib/semantic/retriever.ts`.
- The structured JSON payload contract (FR-004) applies to all semantic LLM interactions, not just retrieval-augmented prompts.
- Fail-open behavior (FR-005) is a hard requirement: no fabricated findings when retrieval or LLM fails.
- No [NEEDS CLARIFICATION] markers are included; all aspects have reasonable defaults derived from roadmap Week 2 and the constitution.
