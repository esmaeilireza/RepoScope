# Quickstart: Universal AI Layer and GraphRAG Retrieval Contract

**Feature**: specs/002-graphrag-ai-layer/spec.md
**Date**: 2026-11-26
**Phase**: 1 — Validation / Run Guide

---

## Prerequisites

- Project root verified: `git rev-parse --show-toplevel` must return the repo root.
- Node.js + pnpm installed; `pnpm install` completed.
- Neo4j running and reachable at `bolt://localhost:7687` (credentials per `scripts/kg/seed.py`).
- Ollama running with `qwen2.5:7b` pulled: `ollama list` must show `qwen2.5`.
- Python available for `scripts/kg/` tooling (Week 3 ingestion).

## Setup

```powershell
git rev-parse --show-toplevel
pnpm install
ollama list                 # qwen2.5:7b must be present
# Neo4j must be reachable with credentials configured for scripts/kg/seed.py
```

## Validation Scenarios

### Scenario 1: Deterministic ingestion

```powershell
python scripts/kg/ingest_markdown.py
python scripts/kg/ingest_markdown.py   # run twice
```

**Expected**: Both runs emit identical chunk manifests (same chunk IDs, same counts). Diff the manifests — zero differences.

### Scenario 2: Retrieval returns grounded chunks

```powershell
$env:REPOSCOPE_DEBUG="1"
pnpm reposcope --repo . --profile webapp 2>&1 | Select-String -Pattern "retrieved|chunk|webapp-csp-sem-001"
```

**Expected**: Debug output shows retrieved chunk IDs and source books/concepts for each semantic rule evaluation.

**Neo4j acceptance query**:

```cypher
MATCH (r:Rule {id: "webapp-csp-sem-001"})-[:CITES_CHUNK]->(c:Chunk)
RETURN c.id, c.heading LIMIT 10
```

**Expected**: Rows returned (chunk IDs and headings).

### Scenario 3: Fail-open when Neo4j is unreachable

Stop Neo4j (or set `NEO4J_URI=bolt://localhost:9999`), then:

```powershell
pnpm reposcope --repo . --profile webapp
```

**Expected**: Audit completes without crashing. Output contains `[retriever] fail-open` messages. No fabricated semantic findings. Grounding falls back to rule `references`.

### Scenario 4: Fail-open when LLM model is bogus

```powershell
$env:REPOSCOPE_MODEL="this-model-does-not-exist"
pnpm reposcope --repo . --profile webapp
Remove-Item Env:REPOSCOPE_MODEL -ErrorAction SilentlyContinue
```

**Expected**: No semantic findings emitted (LLM failed). No fabricated reasoning in output. Audit completes.

### Scenario 5: Structured JSON payload verification

With `REPOSCOPE_DEBUG=1`, inspect the logged prompt payload for any semantic evaluation.

**Expected**: Payload is a single valid JSON object with keys `rule`, `criteria`, `retrieved_chunks`, `file`, `content`, `output_contract`. LLM response parses as `{passed, score, missing, reasoning}` or the rule fails open.

### Scenario 6: No copyrighted full-book text stored

```powershell
python scripts/kg/ingest_markdown.py --dry-run
```

**Expected**: Manifest lists only files under `docs/notes/`. No file exceeds the copyright size heuristic. No full-book content in any chunk.

## Local Gate (Week 2 exit)

```powershell
pnpm typecheck
pnpm test
pnpm lint
python scripts/build_knowledge.py
python scripts/kg/seed.py
python scripts/kg/ingest_markdown.py
pnpm check:spec-parity --repo __tests__/broken-dbt --profile dataops
pnpm check:spec-parity --repo __tests__/fixed-dbt --profile dataops
$env:REPOSCOPE_DEBUG="1"
pnpm reposcope --repo . --profile webapp
Remove-Item Env:REPOSCOPE_DEBUG -ErrorAction SilentlyContinue
```

All must pass for Week 2 to be GREEN.

## References

- Spec: [spec.md](../spec.md)
- Data model: [data-model.md](../data-model.md)
- Retrieval contract: [contracts/retrieval-contract.md](contracts/retrieval-contract.md)
- Research decisions: [research.md](research.md)
