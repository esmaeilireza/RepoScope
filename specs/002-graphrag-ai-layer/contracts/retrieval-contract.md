# Retrieval Contract: `lib/semantic/retriever.ts`

**Feature**: specs/002-graphrag-ai-layer/spec.md
**Date**: 2026-11-26
**Status**: Draft — machine-readable interface contract (Constitution Principle III)

---

## Public Interface

```ts
export interface RetrievedChunk {
  readonly chunkId: string;
  readonly text: string;        // truncated to options.maxChars (default 4000)
  readonly book?: string;       // book title from FROM_BOOK link
  readonly concept?: string;    // concept name from MENTIONS link
  readonly profile?: string;    // profile ID from BELONGS_TO_PROFILE link
  readonly domain?: string;     // domain ID
  readonly score?: number;      // deterministic retrieval score (ordering only)
}

export interface RetrieveOptions {
  readonly profile?: string;
  readonly domain?: string;
  readonly limit?: number;      // default 5
  readonly maxChars?: number;   // default 4000
}

export async function retrieveChunksForRule(
  ruleId: string,
  options?: RetrieveOptions,
): Promise<ReadonlyArray<RetrievedChunk>>;
```

## Behavioral Contract

| Scenario | Behavior |
|---|---|
| Rule has chunks in Neo4j | Returns up to `limit` chunks, deterministically ordered (score desc, then chunkId asc), text truncated to `maxChars` |
| Neo4j reachable, zero chunks for rule | Returns `[]` — caller fails open to `rule.references` |
| Neo4j unreachable | Returns `[]` — caller fails open; logs `[retriever] fail-open: Neo4j unreachable` |
| `limit` omitted | Defaults to 5 |
| `maxChars` omitted | Defaults to 4000 |
| Same ruleId queried twice in one run | Second call returns cached result (per-run cache keyed by ruleId + options hash) |
| Chunk text exceeds `maxChars` | Truncated at a word boundary; `text.length <= maxChars` guaranteed |

## LLM Prompt Payload Contract

The semantic runner assembles this exact JSON shape before each LLM call:

```json
{
  "rule": { "id": "...", "profile": "...", "severity": "...", "evaluation_prompt": "...", "references": ["..."] },
  "criteria": ["..."],
  "retrieved_chunks": [
    { "chunkId": "...", "text": "...", "book": "...", "concept": "...", "score": 0.0 }
  ],
  "file": "path/to/file",
  "content": "file content (truncated to budget)",
  "output_contract": {
    "passed": "boolean",
    "score": "number 0.0-1.0",
    "missing": ["string"],
    "reasoning": "string"
  }
}
```

## LLM Response Contract

The LLM MUST return a single JSON object, no markdown fences, no prose:

```json
{
  "passed": true,
  "score": 0.92,
  "missing": [],
  "reasoning": "single-line reasoning naming concrete constructs"
}
```

- `passed`: boolean
- `score`: number in [0.0, 1.0]
- `missing`: array of strings (empty if passed)
- `reasoning`: non-empty string when `passed=false`

**Violation handling**: any deviation (markdown wrapping, extra keys missing, non-numeric score) → parse failure → fail-open: no finding emitted for this file.

## Finding Metadata Contract

Every semantic finding carries retrieval provenance:

```ts
metadata: {
  layer: "semantic",
  retrieval: {
    chunkIds: string[],
    books: string[],
    concepts: string[],
  },
}
```

When retrieval failed open (empty chunks), `retrieval.chunkIds` is `[]` and grounding falls back to `rule.references` — this must be visible in the finding's grounding output.
