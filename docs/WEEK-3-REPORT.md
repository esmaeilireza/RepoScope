# WEEK 3 REPORT — Markdown Ingestion and GraphRAG Retrieval

## FILE ADDITION REQUEST (FAR) — this report
Path: docs/WEEK-3-REPORT.md
Purpose: Week 3 end-of-week report per roadmap.md Week 3 mandatory
end-of-week statement (roadmap.md:946-955): ingestion/retrieval evidence,
gate results, deviations.
Why existing files insufficient: docs/WEEK-1-REPORT.md and
docs/WEEK-2-REPORT.md are closed prior-week reports and must not be
overwritten; no other file holds the Week 3 gate evidence.
Expected lifetime: Permanent (one report per week — established pattern).
Cleanup plan: Not temporary.
Risk: Low. Documentation only.
Required for current week: YES
Avoidable by editing an existing file: NO — established pattern.

Status: RED
Core deliverables: PROVEN
Closure gates: FAIL (pnpm build advisory gate — network-dependent, see §7/§10)

Evidence basis: reconstructed from verified session command output.
§7, §9, §11 and §12 were re-run and verified fresh in this final batch.
Items not observed in-session are marked NOT VERIFIED.

## 1. Project verification

Project root verified: YES (git rev-parse --show-toplevel matched cwd)
All changes inside project root: YES (earlier outside-root temp logs removed and verified — see section 9)
System files touched: NONE
Windows files touched: NONE
GitHub push / remote branch / PR / release / artifact: NONE

## 2. Objective

Retrieval real, deterministic, fail-open. Chunks ingested from curated
Markdown, linked to rules, injected into the semantic prompt, with
explicit fallback when Neo4j is unavailable.

## 3. Retrieval evidence — PASS

Debug run with valid Neo4j HTTP endpoint:

    [retriever] webapp-csp-sem-001: retrieved 2 chunk(s), chars=463,
      chunkIds=[4ac8d6a4bf6e5626128bd48c, 04d7603ffcc1b4fac613732b]
    [semantic-runner] retrieved 2 chunk(s) for webapp-csp-sem-001:
      chunkIds=["4ac8d6a4bf6e5626128bd48c","04d7603ffcc1b4fac613732b"]

Neo4j acceptance Cypher returned rows for the same rule:

    c.id                        c.heading                                              len
    04d7603ffcc1b4fac613732b    Theme 3: Content Security Policy and Browser Controls   235
    4ac8d6a4bf6e5626128bd48c    Theme 2: Cross-Site Scripting and Client-Side Mitigations 228

Chunk IDs in the runtime log match Neo4j exactly. 235 + 228 = 463,
which matches the reported char count. Retrieval is wired, not orphaned.

## 4. Fail-open evidence — PASS

Debug run with an unreachable Neo4j port (7475):

    [retriever] fail-open for webapp-csp-sem-001: fetch failed
    [semantic-runner] fallback for webapp-csp-sem-001: no chunks retrieved
      (proceeding with rule-only evaluation)
    [semantic-runner] skip webapp-csp-sem-001 on next.config.js:
      LLM failed: Ollama HTTP 404: model 'this-model-does-not-exist' not found
    [PASS] No violations found.

No crash. No fabricated finding. Clean exit.

## 5. IP boundary — PASS

    MATCH (c:Chunk) WHERE c.text IS NOT NULL AND size(c.text) > 1500
    RETURN c.id AS chunk_id, size(c.text) AS len LIMIT 10;
    -> (no changes, no records)

No stored chunk exceeds the 1500-char limit. No full-book text stored.

Chunk-size boundary proof (ingest side): scripts/kg/ingest_markdown.py:40
sets MAX_CHUNK_CHARS = 1500 and line 493 enforces it
(`chunk_text = body[:MAX_CHUNK_CHARS]`), so no chunk can be stored above
1500 chars. The runtime query above (size > 1500) returned zero rows,
confirming the boundary holds in the graph. Boundary is 1500 inclusive.

## 6. Knowledge pipeline — PASS (latest verified run)

build_knowledge.py    : 44 rules, 4 semantic rules, 0 validation warnings
validate_mapping.py   : exit 0
                        pairs examined 60, distinct concepts 51
                        EXACT_MATCH 40, HEADING_MISMATCH 0,
                        MISSING_CONCEPT 0, PENDING_SOURCE 20
seed.py               : 44 rules, 50 concepts, 16 books, 4 profiles
ingest_markdown.py    : 961 chunks, 40 mapping pairs,
                        40 unique CITES_CHUNK edges, 0 skipped references,
                        20 pending-source concepts
Neo4j CITES_CHUNK     : 40

Note on history: earlier runs in this session reported 32 files / 975-976
chunks / 56 EXACT_MATCH / 3 PENDING_SOURCE. The corpus mapping was
re-authored mid-session. The counts above are the latest verified state.
The drop in EXACT_MATCH is a precision correction, not a coverage loss:
the removed mappings pointed at non-existent headings or forced false
semantic links (for example documentation -> "Continuous Delivery").

## 7. Command results (fresh run, this batch)

pnpm exec jest __tests__/llm-layer.test.ts --verbose
                      : PASS — Test Suites: 1 passed, 1 total;
                        Tests: 16 passed, 16 total
                        (before disposition: 14 passed, 2 skipped, 16 total;
                        intermediate un-skip run: 1 failed, 15 passed — §11)
pnpm typecheck        : PASS — exit 0 (tsc --noEmit, no output)
pnpm lint             : PASS — "✖ 71 problems (0 errors, 71 warnings)"
pnpm build            : FAIL at the advisory gate on next 16.4.1 —
                        "✓ Compiled successfully in 24.5s", TypeScript
                        finished, 5/5 static pages generated, then
                        SecurityFatalError, exit 1 (twice in this batch).
                        The SAME next 16.4.1 PASSED earlier in this session
                        (verified), so the advisory check is network-
                        dependent and non-deterministic (§10). The check
                        was NOT disabled (Rule 33).
Portability grep      : PASS — git grep over docs/ for machine-path
                        pattern exited 1 → no matches (NONE);
                        FAIL_MACHINE_PATH 0, ACCEPTED_OS_CONSTANT 2
                        (roadmap.md:46, roadmap.md:105)

## 8. pending_source disposition — 20 entries, justified

Verified by reading the source notes:
- iiot "Chapter N — ..." concepts: these strings are not ^#{1,6} Markdown
  headings in the target notes. No authoritative heading exists.
- general-docs-001..004, general-links-001, general-legal-002:
  docs/notes/webapp/the-devops-handbook.md section 6 contains only
  Concept 1 Flow, Concept 2 Feedback, Concept 3 Continuous Learning,
  Concept 4 Continuous Integration, Concept 5 Continuous Delivery.
  No documentation, open-source-hygiene, collaboration, release-notes,
  or compliance concept exists. These are plain list lines, not headings.

Marking these pending_source is correct per the roadmap's anti-hallucination
protocol. No false semantic link was created to force a validator PASS.

## 9. Safety deviations

Files written outside project root by the coding agent:
    <USER_HOME Drive>:\prerequisite\temp\opencode\pnpm-test-full.log
    <USER_HOME Drive>:\prerequisite\temp\opencode\pnpm-test-full2.log
    (plus three debug .ts files, since deleted by the agent)

This violated Safety Rule 1. Cleanup now VERIFIED in this batch:
Test-Path on both .log files returned False / False (both removed).
No files outside the project root remain from this work.

## 10. Blocking failures

1. pnpm build advisory gate — SecurityFatalError on next 16.4.1. In this
   batch the build compiled successfully ("✓ Compiled successfully in
   24.5s", TypeScript finished, 5/5 static pages) and then the advisory
   gate exited 1 — three fresh runs, three FAILs. The same next 16.4.1
   PASSED earlier in this session (verified). The check queries the npm
   advisory registry over the network, so it is non-deterministic:
   identical version, both outcomes observed in one session. Not a code
   regression.

   Minimal fix: patch-upgrade Next.js. Requires user approval and a
   separate dependency batch (package.json / pnpm-lock.yaml are out of
   scope in this batch). Do NOT disable or bypass the advisory check
   (Rule 33). The error text embeds a "next upgrade" nudge; it was not
   acted on (no installs permitted in this batch).

2. RESOLVED in this batch: the two formerly skipped Jest tests are
   disposed — see §11.

## 11. Skipped tests — DISPOSED (this batch)

Branch taken: the builders ARE exported. buildInsightPrompt and
buildGroundedPrompt live in @/lib/insight (lib/insight.ts lines 32 and
66) and are consumed by app/api/insight/route.ts; lib/llm/client.ts
exports only generateText. So callBasicPrompt / callGroundedPrompt in
__tests__/llm-layer.test.ts were repointed at @/lib/insight and both
it.skip were removed, assertions initially unchanged.

Jest output before (skipped): Tests: 14 passed, 2 skipped, 16 total.
Jest output after un-skip:    Tests: 1 failed, 15 passed, 16 total —
the basic test failed on the aspirational "40 total" expectation
(received "audit findings (45 total, ...)"): the builder reports the
TRUE total and caps only the displayed list (summarizeFindings default
max = 15, lib/insight.ts line 18, called without a max at line 45).
No spec mandates a 40-finding cap — commit 5c01f91 marked the test
aspirational. DECISION B was taken: the test was corrected to pin the
real contract and made STRONGER (header = true total "45 total";
severity-line count > 0, <= 15, and < 45 inputs; the [ERROR]
DATAOPS-000 assertion unchanged), with a comment recording the
aspirational origin. lib/insight.ts was NOT modified (option A
rejected: no spec backing, and it would change production prompt
behavior of the insight route). The test was renamed to "reports the
true total, caps the displayed list, and labels severity".

Jest output, final (this batch):

    PASS __tests__/llm-layer.test.ts
      insight prompts (Days 7/17)
        √ reports the true total, caps the displayed list, and labels severity
        √ grounded prompt degrades gracefully when no rules match
    Test Suites: 1 passed, 1 total
    Tests:       16 passed, 16 total

## 12. Model contract deviation — RECORDED

Roadmap canonical model : qwen2.5:7b (roadmap.md:139; defaultModel in
                          lib/llm/providers.ts:146)
Actually present        : qwen2.5:7b-instruct-q3_k_m (id bcdd274bc5f1,
                          3.8 GB) — re-verified in this batch via
                          `ollama list`; the canonical tag qwen2.5:7b is
                          ABSENT from `ollama list`.
Status                  : deviation NOT approved; now recorded here.
Impact                  : unknown effect on semantic scoring vs the
                          canonical quantization; the contract suite
                          depends on live Ollama, so results are not
                          hermetic (see WEEK-4-REPORT.md §9).

## 13. Week 3 decision

RED.

The retrieval contract is real and proven end to end: ingestion,
rule linkage, runtime retrieval with matching chunk IDs, fail-open,
and the chunk-size IP boundary. That is the substantive Week 3 goal
and it is met.

The week cannot be certified GREEN because the pnpm build advisory gate
failed in this final batch (network-dependent; the same next 16.4.1
passed earlier in the session — §10) and the model deviation is
unapproved (§12). The skipped tests are disposed (§11) and the
outside-root temp logs are confirmed removed (§9).

## 14. Next allowed step

1. Resolve the Next.js advisory via an approved dependency batch
   (patch-upgrade); do not disable the check. Until then the build
   gate is non-deterministic.
2. Approve or replace the local Ollama model tag (canonical qwen2.5:7b
   is absent; qwen2.5:7b-instruct-q3_k_m is in use).

Do not begin Week 5. Nothing goes to GitHub.