---

description: "Task list for Universal AI Layer and GraphRAG Retrieval Contract"
---

# Tasks: Universal AI Layer and GraphRAG Retrieval Contract

**Input**: Design documents from `/specs/002-graphrag-ai-layer/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Tests are included where they prove required behavior (grounded retrieval, fail-open, JSON contract) per roadmap Week 3 guidance and quickstart.md validation scenarios.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description with exact file path`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and context verification

- [ ] T001 Verify project root is correct: `git rev-parse --show-toplevel` must return the repo root
- [ ] T002 [P] Read `specs/002-graphrag-ai-layer/spec.md` for user stories and requirements
- [ ] T003 [P] Read `specs/002-graphrag-ai-layer/plan.md` for technical context and structure
- [ ] T004 [P] Read `specs/002-graphrag-ai-layer/research.md` for the 7 resolved decisions
- [ ] T005 [P] Read `specs/002-graphrag-ai-layer/data-model.md` for entities and validation rules
- [ ] T006 [P] Read `specs/002-graphrag-ai-layer/contracts/retrieval-contract.md` for interface contracts
- [ ] T007 [P] Verify `.specify/memory/constitution.md` v1.0.0 exists and note the 5 principles

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core artifacts that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

- [ ] T008 Verify existing Neo4j schema in `scripts/kg/schema.cypher` — confirm `Chunk` node label and `CITES_CHUNK` relationship type exist or note gaps
- [ ] T009 Create `docs/notes/_mapping.yaml` — deterministic mapping of books → concepts → Markdown files → headings (per research.md Decision 7)
- [ ] T010 Define `RetrievedChunk` and `RetrieveOptions` interfaces in `lib/types.ts` (exhaustive types, no `any`, per Constitution IV and contracts/retrieval-contract.md)
- [ ] T011 Verify Python environment for `scripts/kg/` tooling (`python --version` must succeed; if not, report blocked)
- [ ] T012 Verify Neo4j reachable at `bolt://localhost:7687` with seed.py credentials; if not, report blocked
- [ ] T013 Verify Ollama has `qwen2.5:7b` pulled (`ollama list`)

**Checkpoint**: Foundation ready — user story implementation can now begin in parallel

---

## Phase 3: User Story 1 — GraphRAG retrieval over curated Markdown corpus (Priority: P1) — MVP

**Goal**: Retrieve relevant concept chunks from the curated Markdown corpus before each semantic LLM evaluation, grounded in Rule/Concept/Book/Chunk nodes

**Independent Test**: Run `REPOSCOPE_DEBUG=1 pnpm reposcope --repo . --profile webapp` and verify debug output shows retrieved chunk IDs (or explicit fallback) before each semantic rule evaluation. Run Neo4j query `MATCH (r:Rule {id: "webapp-csp-sem-001"})-[:CITES_CHUNK]->(c:Chunk) RETURN c.id, c.heading LIMIT 10` — rows must be returned.

### Tests for User Story 1

- [ ] T014 [P] [US1] Contract test for grounded retrieval in `__tests__/contract/retrieval.test.ts` — active rule with known concept retrieves at least one chunk
- [ ] T015 [P] [US1] Contract test for missing retrieval in `__tests__/contract/retrieval.test.ts` — rule with no chunk falls back to rule references
- [ ] T016 [P] [US1] Unit test for chunk truncation in `__tests__/unit/retriever.test.ts` — `text.length <= maxChars` guaranteed
- [ ] T017 [P] [US1] Unit test for deterministic ordering in `__tests__/unit/retriever.test.ts` — same ruleId produces identical chunk order across runs

### Implementation for User Story 1

- [ ] T018 [US1] Create `scripts/kg/ingest_markdown.py` — walk `docs/notes/**/*.md` per `docs/notes/_mapping.yaml`, parse headings, split into chunks, create `Document` and `Chunk` nodes, link to `Concept`/`Book`/`Profile`/`Domain`, refuse full copyrighted book text (heuristic), emit deterministic manifest
- [ ] T019 [US1] Modify `scripts/kg/schema.cypher` — ensure `Chunk` label, `HAS_CHUNK`, `MENTIONS`, `FROM_BOOK`, `BELONGS_TO_PROFILE`, `CITES_CHUNK` relationships exist
- [ ] T020 [US1] Create `lib/semantic/retriever.ts` — implement `retrieveChunksForRule(ruleId, options)` per contracts/retrieval-contract.md: query Neo4j, deterministic ordering (score desc then chunkId asc), apply limit (default 5), truncate to maxChars (default 4000), per-run cache
- [ ] T021 [US1] Modify `lib/semantic/runner.ts` — call `retrieveChunksForRule` before each LLM prompt, inject chunks into prompt payload under `retrieved_chunks` field
- [ ] T022 [US1] Run ingestion determinism check: `python scripts/kg/ingest_markdown.py` twice, diff manifests — must be identical
- [ ] T023 [US1] Run Neo4j acceptance query for `webapp-csp-sem-001` — `(:Rule)-[:CITES_CHUNK]->(:Chunk)` must return rows

**Checkpoint**: User Story 1 complete — retrieval is grounded, deterministic, and verified

---

## Phase 4: User Story 2 — Structured JSON payload contract for LLM communication (Priority: P1)

**Goal**: All LLM prompt payloads are structured JSON with required keys; LLM responses must conform to strict `{passed, score, missing, reasoning}` shape with fail-open on parse failure

**Independent Test**: With `REPOSCOPE_DEBUG=1`, inspect logged prompt payload — must be valid JSON with keys `rule`, `criteria`, `retrieved_chunks`, `file`, `content`, `output_contract`. Feed a markdown-wrapped response to the parser — must reject and fail open.

### Tests for User Story 2

- [ ] T024 [P] [US2] Unit test for payload assembly in `__tests__/unit/retriever.test.ts` — payload is valid JSON with all required keys
- [ ] T025 [P] [US2] Unit test for response parser in `__tests__/unit/retriever.test.ts` — rejects non-JSON, markdown-wrapped, or missing-key responses

### Implementation for User Story 2

- [ ] T026 [US2] Modify `lib/semantic/runner.ts` — assemble prompt payload as single JSON object: `{rule, criteria, retrieved_chunks, file, content, output_contract}`
- [ ] T027 [US2] Modify `lib/semantic/runner.ts` — implement strict response parser: accept only `{passed: boolean, score: number, missing: string[], reasoning: string}`; any deviation → fail-open, no finding emitted
- [ ] T028 [US2] Modify `lib/semantic/runner.ts` — add retrieval metadata to finding: `metadata: {layer: "semantic", retrieval: {chunkIds, books, concepts}}`
- [ ] T029 [US2] Verify with debug logs that payload is valid JSON and response parsing enforces the contract

**Checkpoint**: User Story 2 complete — LLM communication is strictly structured JSON

---

## Phase 5: User Story 3 — Fail-open rule-reference grounding on retrieval failure (Priority: P2)

**Goal**: When retrieval fails (Neo4j down, zero chunks, LLM unavailable), the system fails open to rule-reference grounding without crashing or fabricating findings

**Independent Test**: Stop Neo4j (or set `NEO4J_URI=bolt://localhost:9999`), run `pnpm reposcope --repo . --profile webapp` — audit must complete with fail-open logs and no fabricated findings. Run with `REPOSCOPE_MODEL=this-model-does-not-exist` — no semantic findings emitted.

### Tests for User Story 3

- [ ] T030 [P] [US3] Contract test for Neo4j-unreachable fail-open in `__tests__/contract/retrieval.test.ts` — `retrieveChunksForRule` returns `[]` when Neo4j down
- [ ] T031 [P] [US3] Contract test for bogus-model fail-open in `__tests__/contract/retrieval.test.ts` — no finding emitted when LLM fails

### Implementation for User Story 3

- [ ] T032 [US3] Modify `lib/semantic/retriever.ts` — catch Neo4j connection errors, log `[retriever] fail-open: Neo4j unreachable`, return `[]`
- [ ] T033 [US3] Modify `lib/semantic/runner.ts` — when `retrieved_chunks` is empty, use `rule.references` as fallback grounding in prompt payload
- [ ] T034 [US3] Modify `lib/semantic/runner.ts` — when LLM call fails or response unparseable, skip finding for that file (no fabrication)
- [ ] T035 [US3] Run fail-open verification: stop Neo4j, run webapp audit, confirm fail-open logs and rule-reference grounding
- [ ] T036 [US3] Run bogus-model verification: `REPOSCOPE_MODEL=this-model-does-not-exist pnpm reposcope --repo . --profile webapp` — confirm zero fabricated semantic findings

**Checkpoint**: All user stories complete — retrieval, JSON contract, and fail-open all independently functional

---

## Final Phase: Polish & Week 2 Gate

**Purpose**: Run the complete Week 2 end-of-week gate per roadmap.md §3 and quickstart.md

- [ ] T037 [P] `pnpm typecheck` — must pass with zero errors
- [ ] T038 [P] `pnpm test` — all tests pass (including new retrieval tests)
- [ ] T039 [P] `pnpm lint` — zero errors, warnings counted and reported
- [ ] T040 `python scripts/build_knowledge.py` — must report zero validation warnings
- [ ] T041 `python scripts/kg/seed.py` — must succeed
- [ ] T042 `python scripts/kg/ingest_markdown.py` — must run deterministically
- [ ] T043 `pnpm check:spec-parity --repo __tests__/broken-dbt --profile dataops` — must pass
- [ ] T044 `pnpm check:spec-parity --repo __tests__/fixed-dbt --profile dataops` — must pass
- [ ] T045 `REPOSCOPE_DEBUG=1 pnpm reposcope --repo . --profile webapp` — debug output must show retrieved chunk IDs or explicit fallback
- [ ] T046 Verify no copyrighted full-book text stored — ingestion manifest lists only `docs/notes/` files
- [ ] T047 [P] Portability check: `git grep -nE '[A-Za-z]:[\\/]' -- lib scripts docs specs .opencode AGENTS.md roadmap.md public/knowledge/specs.json reposcope.config.json .gitignore` — no machine-specific paths (OS constants exempt)
- [ ] T048 [P] Workspace verification: `git status --short`, `git diff --name-status`, `git ls-files --others --exclude-standard` — all changes inside project root, nothing pushed to GitHub
- [ ] T049 Run `quickstart.md` validation scenarios 1–6 end-to-end

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational — P1 MVP
- **User Story 2 (Phase 4)**: Depends on Foundational — P1, integrates with US1 prompt assembly
- **User Story 3 (Phase 5)**: Depends on Foundational — P2, builds on US1 retriever and US2 parser
- **Polish (Final Phase)**: Depends on ALL user stories being complete

### User Story Dependencies

- **US1 (P1)**: Can start after Foundational — no dependencies on US2/US3
- **US2 (P1)**: Can start after Foundational — modifies same file as US1 (`lib/semantic/runner.ts`), so sequential after US1
- **US3 (P2)**: Can start after US1 (needs retriever) and US2 (needs parser) — sequential

### Within Each User Story

- Tests written first (T014–T017, T024–T025, T030–T031) — must FAIL before implementation
- Models/interfaces before services
- Retriever before runner integration
- Core implementation before verification
- Story complete before moving to next priority

### Parallel Opportunities

- All Setup tasks (T002–T007) marked [P] can run in parallel
- All test tasks within a story marked [P] can run in parallel
- T037–T039, T047–T048 marked [P] can run in parallel in Final Phase

---

## Parallel Example: User Story 1 Tests

```text
Task: "Contract test for grounded retrieval in __tests__/contract/retrieval.test.ts"
Task: "Contract test for missing retrieval in __tests__/contract/retrieval.test.ts"
Task: "Unit test for chunk truncation in __tests__/unit/retriever.test.ts"
Task: "Unit test for deterministic ordering in __tests__/unit/retriever.test.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1 (GraphRAG retrieval)
4. **STOP and VALIDATE**: Test US1 independently per quickstart.md scenarios 1–2
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → retrieval works (MVP)
3. US2 → JSON contract enforced
4. US3 → fail-open hardened
5. Polish → Week 2 gate GREEN

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story independently completable and testable
- Tests must FAIL before implementation (RED-GREEN per test-driven-development skill)
- Constitution compliance: no `any` types (IV), deterministic ordering (II), machine-readable contracts (III), no ungrounded citations (V), rule-ID parity (V)
- All work inside project root; no GitHub pushes; no system file modifications
- Python-dependent tasks (T011, T040–T042) are blocked if Python not in PATH — report, do not fabricate
