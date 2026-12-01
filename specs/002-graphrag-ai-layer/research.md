# Research: Universal AI Layer and GraphRAG Retrieval Contract

**Feature**: specs/002-graphrag-ai-layer/spec.md
**Date**: 2026-11-26
**Phase**: 0 — Outline & Research

---

## Decision 1: Retrieval backend — Neo4j with local `graph.json` fallback

- **Decision**: Use Neo4j as the primary retrieval backend for chunk queries; fall back to the local `public/knowledge/graph.json` representation when Neo4j is unreachable.
- **Rationale**: The audit engine already grounds findings in Neo4j (Layer 4). RepoScope's codebase-memory MCP is for coding-agent context only and must not be conflated with the audit knowledge graph. A local JSON fallback ensures fail-open behavior without crashing when Neo4j is down.
- **Alternatives considered**:
  - Pure local JSON retrieval (no Neo4j): simpler but loses the graph relationships (Rule→Concept→Book→Chunk) needed for grounded citations.
  - codebase-memory-mcp as retrieval source: rejected — it indexes the repository source code, not the curated engineering knowledge corpus.

## Decision 2: Chunk granularity — heading-scoped sections of Markdown notes

- **Decision**: Split each Markdown file in `docs/notes/` into chunks at heading boundaries (H2/H3). Each chunk becomes a `Chunk` node with `heading`, `text`, and links to `Document`, `Concept` (via `MENTIONS`), `Book` (via `FROM_BOOK`), and `Profile` (via `BELONGS_TO_PROFILE`).
- **Rationale**: Heading-scoped chunks align with the mapping file structure (`books → concepts → files → headings`) and keep chunks small enough for prompt injection within the LLM context budget.
- **Alternatives considered**:
  - Fixed-size character chunks: rejected — breaks semantic boundaries mid-paragraph, produces ungrounded fragments.
  - Whole-file chunks: rejected — too large for prompt budget, mixes multiple concepts.

## Decision 3: Deterministic retrieval ordering

- **Decision**: When multiple chunks match a rule, order them by a deterministic score (fixed function of `chunkId` hash and rule ID) and then by `chunkId` lexicographically. Apply the `limit` parameter after ordering. Cache results per rule ID within a single audit run.
- **Rationale**: Constitution Principle II (Deterministic Evaluation) requires identical outputs given identical inputs. No reliance on Neo4j's non-deterministic query ordering.
- **Alternatives considered**:
  - Rely on Neo4j `ORDER BY score DESC`: rejected — score ties break non-deterministically; also fails when Neo4j is unavailable.
  - Random sampling: rejected — violates determinism.

## Decision 4: Structured JSON payload contract for LLM communication

- **Decision**: All prompt payloads sent to Ollama are a single JSON object with keys `rule`, `criteria`, `retrieved_chunks`, `file`, `content`, `output_contract`. LLM responses must parse as `{passed: boolean, score: number, missing: string[], reasoning: string}` with zero tolerance for markdown wrapping or extra prose.
- **Rationale**: Deterministic parsing requires a strict schema. Ollama `qwen2.5:7b` supports JSON-mode output; the runner already uses `format: "json"` in existing code. Any deviation triggers fail-open (no finding emitted).
- **Alternatives considered**:
  - Free-form text with regex extraction: rejected — fragile, violates Constitution Principle III (structural grounding).
  - Allow markdown-wrapped JSON: rejected — parser must reject to guarantee the contract.

## Decision 5: Fail-open behavior on retrieval/LLM failure

- **Decision**: When retrieval returns zero chunks or Neo4j is unreachable, the runner logs a fail-open message and proceeds using only the rule's `references` field as grounding context. When the LLM call fails or returns unparseable output, no semantic finding is emitted for that file.
- **Rationale**: Roadmap Week 2 explicitly requires "retrieval failure must fail open to the existing rule-reference grounding." Fabricated findings are prohibited (Constitution V).
- **Alternatives considered**:
  - Crash on retrieval failure: rejected — breaks audit availability.
  - Emit a low-confidence finding on failure: rejected — that is fabrication.

## Decision 6: Copyright boundary — curated notes only, no full books

- **Decision**: `ingest_markdown.py` only ingests files under `docs/notes/` (curated excerpts). It refuses to ingest any file that appears to be a full copyrighted book (heuristic: file size > threshold or presence of book-level metadata markers). The ingestion manifest records every chunk's source file and heading.
- **Rationale**: Roadmap Week 2: "No copyrighted full-book text may be stored." The curated notes are original summaries, not book text.
- **Alternatives considered**:
  - Ingest full PDFs of books: rejected — copyright violation and out of scope.
  - Manual review of every chunk: rejected — not deterministic; heuristic + manifest is sufficient for curated corpus.

## Decision 7: Mapping file location and format

- **Decision**: Use `docs/notes/_mapping.yaml` with structure `books: → {id, concepts: → {concept-id: {files: [...], headings: [...]}}}`. Ingestion reads this mapping to deterministically link chunks to concepts/books.
- **Rationale**: Roadmap Week 2 specifies this shape. YAML matches the project's spec format (`docs/specs/*.yaml`).
- **Alternatives considered**:
  - Auto-detect concepts from chunk text (NLP): rejected — non-deterministic, violates Principle II.
  - Store mapping in Neo4j only: rejected — needs a version-controlled source of truth outside the DB.

---

## Resolved NEEDS CLARIFICATION

No `[NEEDS CLARIFICATION]` markers were present in the spec; all unknowns above were resolved via the decisions documented here, grounded in roadmap Week 2 and Constitution v1.0.0.
