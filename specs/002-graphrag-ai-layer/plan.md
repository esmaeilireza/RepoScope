# Implementation Plan: Universal AI Layer and GraphRAG Retrieval Contract

**Branch**: `[002-graphrag-ai-layer]` | **Date**: 2026-11-26 | **Spec**: specs/002-graphrag-ai-layer/spec.md

**Input**: Feature specification from `/specs/002-graphrag-ai-layer/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command; its definition describes the execution workflow.

## Summary

Implement the Universal AI Layer and GraphRAG Retrieval Contract for RepoScope's semantic evaluation layer (Layer 3). The semantic runner must retrieve relevant concept chunks from the curated engineering Markdown corpus (under `docs/notes/`) before prompting the local Ollama LLM, using structured JSON payloads for all LLM communication. Retrieval is grounded in Neo4j nodes (Rule, Concept, Book, Profile, Domain, Document, Chunk) and fails open to rule-reference grounding when retrieval or the LLM is unavailable. No copyrighted full-book text may be stored.

## Technical Context

**Language/Version**: TypeScript 5.x (Node.js 24 runtime, `tsx` for execution)

**Primary Dependencies**: Next.js 16.4.1, React 19.3, `tsx` 4.x, `jest`/`ts-jest` 29.x, `js-yaml` 4.x, Neo4j (via `scripts/kg/` Python tooling, `bolt://localhost:7687`), local Ollama (`qwen2.5:7b` at `http://127.0.0.1:11434`)

**Storage**: Neo4j knowledge graph (primary), `public/knowledge/specs.json` + `public/knowledge/graph.json` (local fallback representations)

**Testing**: Jest (ts-jest) with contract tests under `__tests__/contract/`, unit tests under `__tests__/unit/`

**Target Platform**: Node.js CLI (`scripts/reposcope-audit.ts`) + Next.js 16 web UI

**Project Type**: RepoScope audit orchestrator — layered architecture: Layer 1 deterministic checks, Layer 2 SQL AST structural analysis, Layer 3 semantic LLM evaluation (local Ollama, JSON mode), Layer 4 Neo4j citation grounding

**Performance Goals**: Deterministic retrieval (identical chunks for identical rule ID on every run); fail-open within a bounded timeout (no hanging when Neo4j/LLM unavailable); chunk text truncated to a configurable `maxChars` budget to respect the LLM context window

**Constraints**: No `any` types in public APIs (Constitution IV); YAML/TypeScript rule-ID parity (Constitution V); every retrieved chunk must be traceable to a Rule/Concept/Book (Constitution V — no ungrounded citations); no copyrighted full-book text stored; semantic layer uses local Ollama exclusively (no external proxies for audit content); all work inside project root

**Scale/Scope**: ~43 active rules, 48 concepts, 48 books; curated Markdown corpus under `docs/notes/{dataops,iiot,webapp,industrial-ml,graph-rag}/`; target is the `webapp` profile live-fire plus `dataops` structural deferral interaction

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Gates determined based on `.specify/memory/constitution.md` v1.0.0**:

1. **Deterministic Evaluation gate** (Principle II): Retrieval must produce identical outputs given identical inputs. Chunk ordering must be fixed (by chunk ID or a deterministic score), ingestion manifests must be reproducible, and results must be cacheable. Rationale: semantic evaluations must be reproducible for trust.

2. **Strict TypeScript Safety gate** (Principle IV): The retriever interface (`RetrievedChunk`, `retrieveChunksForRule`) must have exhaustive, compile-time-enforced types. No `any` in public APIs. Rationale: catches errors early and establishes a strong contract for the semantic runner.

3. **Structural Grounding gate** (Principle III): The retrieval interface must be structurally grounded in a machine-readable contract — the `RetrievedChunk` TypeScript interface and the Neo4j schema (`schema.cypher`) define the data shapes. Every architectural decision traces to these. Rationale: prevents drift between retriever, runner, and graph.

4. **No Ungrounded Citations gate** (Principle V): Every retrieved chunk must be linked to a Rule via `CITES_CHUNK`, to a Concept via `MENTIONS`, and to a Book via `FROM_BOOK`. No chunk may appear in a prompt without these links. Retrieval failure must fail open to the rule's `references` field — never fabricate. Rationale: accountability and traceability across the codebase.

5. **Rule-ID Parity gate** (Principle V): Rule IDs referenced in retrieval queries must resolve identically to YAML specs and `specs.json`. The parity checker (`scripts/check-spec-parity.ts`) must pass. Rationale: prevents configuration-code drift.

**Constitution Check: PASSED** — All five gates are satisfied by the design in this plan. No violations introduced.

## Project Structure

### Documentation (this feature)

```text
specs/002-graphrag-ai-layer/
├── spec.md              # Feature specification (/speckit.specify output)
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
│   └── retrieval-contract.md
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
lib/
├── semantic/
│   ├── runner.ts              # MODIFY: inject retrieved chunks into prompt payload
│   ├── retriever.ts           # NEW (Week 3): retrieveChunksForRule() interface
│   └── resolver.ts            # existing: rule resolution
├── knowledge/
│   ├── graph.ts               # existing: local graph.json access
│   ├── neo4j-client.ts        # existing: Neo4j connection
│   └── grounding-renderer.ts  # existing: render grounding for findings
├── types.ts                   # MODIFY: add RetrievedChunk type if needed
scripts/
├── kg/
│   ├── ingest_markdown.py     # NEW (Week 3): ingest docs/notes/**/*.md into Chunk nodes
│   ├── seed.py                # existing: seed Rule/Concept/Book nodes
│   └── schema.cypher          # MODIFY: ensure Chunk/CITES_CHUNK schema exists
docs/
├── notes/
│   ├── _mapping.yaml          # NEW: deterministic book→concept→file→heading mapping
│   ├── dataops/               # curated corpus (existing)
│   ├── iiot/                  # curated corpus (existing)
│   ├── webapp/                # curated corpus (existing)
│   └── graph-rag/             # curated corpus (existing)
__tests__/
├── contract/
│   └── retrieval.test.ts      # NEW (Week 3): grounded retrieval, missing retrieval, fail-open
└── unit/
    └── retriever.test.ts      # NEW (Week 3): chunk truncation, deterministic ordering
```

**Structure Decision**: Single project (Option 1) — RepoScope is a monorepo-style Next.js + CLI tool. New files go into existing directories (`lib/semantic/`, `scripts/kg/`, `docs/notes/`, `__tests__/`) rather than creating new top-level structures. The mapping file lives at `docs/notes/_mapping.yaml` per roadmap Week 2 guidance.

## Complexity Tracking

No constitution violations — this table is intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| (none)    | N/A        | N/A                                 |
