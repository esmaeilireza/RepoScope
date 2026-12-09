# WEEK 4 REPORT — Semantic Layer Hardening

## FILE ADDITION REQUEST (FAR) — this report
Path: docs/WEEK-4-REPORT.md
Purpose: Week 4 end-of-week report: semantic-layer hardening evidence
(cache, budget, timeout, fail-open, draft suppression, live-fire),
the full gate results, and the deviations that remain open.
Why existing files insufficient: docs/WEEK-1-REPORT.md,
docs/WEEK-2-REPORT.md and docs/WEEK-3-REPORT.md are closed prior-week
reports and must not be overwritten; no other file holds the Week 4
gate evidence or the untracked-fixture justification.
Expected lifetime: Permanent (one report per week — established pattern).
Cleanup plan: Not temporary.
Risk: Low. Documentation only.
Required for current week: YES
Avoidable by editing an existing file: NO — established pattern.

Status: RED (narrowed — §13)
Core deliverables: PROVEN
Closure gates: PASS in the final verified run for every executable gate.
  pnpm test   : 10 suites passed, 89 passed, 0 skipped, 0 failed
  pnpm build  : SUCCESS on next 16.4.1, 5/5 static pages generated

Remaining accepted deviations (all retained in §13, none removed):
  - Next.js 16.4.1 installed vs 16.5.1 (upgrade NOT performed)
  - local quantized model qwen2.5:7b-instruct-q3_k_m in use
    (canonical qwen2.5:7b absent, roadmap §1 precondition unmet)
  - 20 pending_source concepts (justified, WEEK-3-REPORT.md §8)
  - 71 lint warnings (complexity/console), 0 errors

Still blocking GREEN beyond those accepted deviations: the
non-deterministic advisory gate (§13.1), the unmet roadmap §1 model
precondition (§13.2), the non-hermetic contract suite (§13.3), and the
pre-existing pytest failure set outside Week 4 scope (§13.7).

Evidence basis: verified session command output from this batch.
Items not observed in-session are marked NOT VERIFIED.

## 1. Project verification

Project root verified: YES — <PROJECT_ROOT> (git rev-parse --show-toplevel matched cwd)
All changes inside project root: YES (earlier outside-root temp logs were removed and verified — WEEK-3-REPORT.md §9)
System files touched: NONE
Windows files touched: NONE
GitHub push / remote branch / PR / release / artifact: NONE

## 2. Objective

Layer 3 trustworthy under cost, latency, cache, model failure, and
duplicate work. Live-fire fixtures registered and firing.

## 3. Budget, cache, timeout, deferral — PASS

__tests__/unit/semantic-runner.test.ts — "Semantic Runner - Week 4 Hardening"
18 tests passed. Verified test names:

  Cache behavior
    generates deterministic cache keys with all required components
    produces different cache keys when chunkIds change
    produces different cache keys when file content changes
    produces different cache keys when model changes
    produces different cache keys when threshold changes
    caches results and returns cached result on subsequent calls
  Budget controls
    respects maxChecks budget limit
    respects max_input_chars truncation
    enforces timeout bounds (min 10s, max 1h)
  Fail-open behavior
    fails open when LLM is unavailable (no fabricated findings)
    fails open on invalid JSON from LLM
    does not emit findings when LLM call throws after retries
  Structural AST deferral
    skips semantic evaluation when structural AST already confirmed
    does not skip when structural deferral is not configured
  Preflight confirmation
    skips semantic evaluation when preflight regex matches
  Debug logging
    has debug logging functions available
  Draft rule guard
    draft rule emits zero findings and never calls fetch
    active rule with the same LLM response emits exactly one finding

Cache invalidation on chunkIds change is covered, as required by
Week 4 task 2.

Gate outputs for the whole §3 gate set — this suite, Jest, typecheck,
lint, build, and the knowledge pipeline — are recorded in §6. Every
value there was produced by a command run in this batch.

## 4. Draft suppression — PASS

Rule 11 was violated mid-week: webapp-csp-sem-001 (status draft) emitted
a finding on the broken-webapp fixture. Fixed by a guard in
lib/semantic/runner.ts placed after retrieval logging and before the
LLM call. Status semantics match the contract's collectKnownIds:
active / implemented / missing = active; anything else silent.

Runtime proof:

    [retriever] webapp-csp-sem-001: retrieved 2 chunk(s), chars=463
    [semantic-runner] retrieved 2 chunk(s) for webapp-csp-sem-001
    [semantic-runner] skip webapp-csp-sem-001: draft rules are silent
    [PASS] No violations found.

Draft rules consume zero LLM budget. Retrieval observability preserved.
Side benefit: spec-parity suite runtime dropped from ~527 s to ~431 s.

## 5. Live-fire fixtures — PASS

Three fixtures registered in MUST_EMIT_FINDINGS in the same change
(__tests__/contract/spec-parity.test.ts lines 81-86):

    __tests__/ambiguous-dbt/   profile dataops
    __tests__/broken-iiot/     profile iiot
    __tests__/broken-webapp/   profile webapp

The same three directories were added to the Jest
`testPathIgnorePatterns` (package.json) so Jest never collects fixture
sources or fixture .tsx files. Zero unregistered-fixture warnings.

Fixture parity, verified: broken-dbt → 3 findings mapped; fixed-dbt →
2 findings mapped. Both PASS.

broken-webapp initially produced 0 findings once the draft rule was
correctly silenced. Root cause: no ACTIVE rule covered weak CSP.
Resolved by adding webapp-csp-001 (status active, severity error,
pattern_match on unsafe-inline / unsafe-eval in next.config.*) plus a
hardcoded emitter in lib/audit.ts mirroring webapp-001 / webapp-002.

Live-fire proof:

    [ERR ] webapp-csp-001
      Detail: CSP in next.config.js contains 'unsafe-inline',
              which weakens XSS protection.
      Grounding: Web Application Security -> security-misconfiguration
    [SUMMARY] 1 finding(s) | score 80/100
              critical=0 error=1 warning=0 info=0

The rule was NOT promoted from draft, and MUST_EMIT_FINDINGS was NOT
weakened. Rule 33 respected.

## 6. §3 gate results — all verified in this batch

pnpm test             : PASS — 10 suites passed, 89 passed, 0 skipped,
                        0 failed, 89 total (541.675 s)
pnpm exec jest __tests__/llm-layer.test.ts --verbose
                      : PASS — 16 passed, 16 total; the disposition test
                        is renamed "reports the true total, caps the
                        displayed list, and labels severity"
pnpm typecheck        : PASS — tsc --noEmit clean, exit 0
pnpm lint             : PASS — 0 errors, 71 warnings
pnpm build            : PASS — next 16.4.1, compiled 535 ms,
                        5/5 static pages (see the retained deviation in
                        §13: the same version failed three times earlier
                        in the session at the advisory gate)
build_knowledge.py    : PASS — 44 rules
validate_mapping.py   : PASS — exit 0; 60 pairs examined, EXACT_MATCH 40,
                        HEADING_MISMATCH 0, MISSING_CONCEPT 0,
                        PENDING_SOURCE 20
seed.py               : PASS — 44 rules, 50 concepts, 16 books,
                        4 profiles
ingest_markdown.py    : PASS — 31 files ingested, 961 chunks,
                        40 unique CITES_CHUNK edges, exit 0
Fixture parity        : PASS — broken-dbt 3 findings mapped;
                        fixed-dbt 2 findings mapped
Live-fire             : PASS — webapp-csp-sem-001 silent (draft),
                        webapp-csp-001 emitted, score 80/100
Self-audit            : 75/100 (see §7 — accepted and documented)
Bogus model           : PASS — graceful degradation, zero fabricated
                        findings
Portability grep      : PASS — exactly 2 allowed hits, both in
                        roadmap.md lines 46 and 105 (universal OS
                        constants, exempt per Roadmap §0.1); no
                        disallowed drive-letter path in docs/ or
                        __tests__/ (the two hardcoded Ollama-directory
                        literals in __tests__/test_specs.py were
                        replaced with REPOSCOPE_MODEL_DIR in this batch)
pytest (offline)      : 50 passed, 8 failed, 1 skipped, 7 deselected,
                        1 xfailed, 1 xpassed — the 8 failures are
                        pre-existing and outside Week 4 scope, see §13

## 7. Self-audit change — accepted, documented

pnpm reposcope --repo . --profile webapp now reports 2 findings,
score 75/100 (previously PASS / 100):

    webapp-csp-001 -> next.config.js
    webapp-csp-001 -> __tests__/broken-webapp/next.config.js

Both are factually correct. RepoScope's own next.config.js contains
"style-src 'self' 'unsafe-inline'" with an inline comment acknowledging
it should move to nonce/hash for production. The second finding is a
deliberately broken test fixture inside the scanned tree.

Decision: accept and document. The scanner was NOT modified to exclude
__tests__/, because that would be a behavior change with blast radius
and could mask real findings. Own-CSP hardening is Week 6 work.

No test asserts a clean self-audit. The only self-audit assertion
(__tests__/test_specs.py) checks primary_profile == "webapp". No test
was weakened.

## 8. Architectural debt — measured, NOT fixed

The YAML rule contract is not the sole execution source. Three defects
were measured directly, not inferred:

1. lib/knowledge/deterministic.ts is orphaned. runDeterministicChecks
   has no importer in lib/audit-orchestrator.ts,
   scripts/reposcope-audit.ts, or lib/audit.ts. The live pipeline runs
   only hardcoded generateFindings, structural_ast, and semantic_eval.

2. Its pattern_match branch calls resolveTargets(glob, fileContents)
   with a bare string. collectGlobs skips non-objects, so targets is
   always []. Measured:
       resolveTargets("**/next.config.{js,ts,mjs,cjs}", files) -> []
       resolveTargets({file_glob: glob}, {}, files) -> ["next.config.js"]
       new RegExp(pattern).test(fixtureContent) -> true

3. Its file_absent findings set file= to the glob string
   (e.g. ".env.example", "README*") rather than a real path.

webapp-csp-001 therefore runs through lib/audit.ts, consistent with
webapp-001 and webapp-002. This is a deliberate minimal-scope choice.
The underlying wiring gap remains open and requires its own batch with
impact analysis, because enabling generic YAML execution would activate
roughly 15 general-* rules across every audited repo.

## 9. Additional debt — retained, not resolved

- 71 lint warnings, 0 errors.
- generateFindings and runSemanticChecks each have cyclomatic complexity
  33 against a limit of 15 (runSemanticChecks grew 27 -> 30 -> 33 across
  this session's guards).
- 20 pending_source concepts — justified, see WEEK-3-REPORT.md §8.
- Contract suite is not hermetic: spec-parity depends on a live Ollama
  response, so identical code can produce different results across runs
  (85 passed once, 84 passed + 1 failed later). Determinism gap.
- Pre-existing pytest failures in __tests__/test_specs.py (8), listed in
  §13. Unrelated to the semantic layer; not fixed in this batch.

## 10. Untracked paths — FAR

Each entry below is an untracked path that must be justified per Safety
Contract §2. All four are registered where they need to be (three in
MUST_EMIT_FINDINGS, all three fixture directories in the Jest
`testPathIgnorePatterns`), and the fourth is collected by Jest as a
normal unit test.

### FAR — __tests__/ambiguous-dbt/
Path: __tests__/ambiguous-dbt/
      (models/staging/stg_customers.sql, models/staging/stg_orders.sql,
       models/marts/facts/fct_orders.sql)
Purpose: Live-fire negative fixture for the dataops profile. Its models
      join orders to customers through ambiguous/overlapping keys, which
      is the case the dataops dimension rules must report. Registered in
      MUST_EMIT_FINDINGS (spec-parity.test.ts:81-86).
Why existing files insufficient: __tests__/broken-dbt/ covers missing
      dimensions and duplicate staging models; it does not contain an
      ambiguous-key join. Adding this case to broken-dbt would change
      that fixture's expected finding set and its MUST_NOT_EMIT contract.
Expected lifetime: Permanent (regression guard for the dataops rules).
Cleanup plan: Not temporary. Delete only if the ambiguous-key rule retires.
Risk: Low. Fixture SQL only; excluded from Jest collection; never part
      of a production path.
Required for current week: YES
Avoidable by editing an existing file: NO — a separate fixture is the
      only way to assert the ambiguous-key path without altering another
      fixture's contract.

### FAR — __tests__/broken-iiot/
Path: __tests__/broken-iiot/ (docs/safety/loto.md)
Purpose: Live-fire negative fixture for the iiot profile: a Lockout-
      Tagout note with the required safety content missing, which must
      produce an iiot finding. Registered in MUST_EMIT_FINDINGS.
Why existing files insufficient: no prior iiot fixture exists. The dbt
      and webapp fixtures cannot exercise iiot documentation rules, and
      the corpus notes are positive examples, not negative controls.
Expected lifetime: Permanent (regression guard for iiot rules).
Cleanup plan: Not temporary.
Risk: Low. One Markdown file; excluded from Jest collection.
Required for current week: YES
Avoidable by editing an existing file: NO — no existing fixture carries
      the iiot profile.

### FAR — __tests__/broken-webapp/
Path: __tests__/broken-webapp/
      (next.config.js, src/app/layout.tsx, src/app/page.tsx)
Purpose: Live-fire negative fixture for the webapp profile, and the
      control pair for draft suppression. It supplies the weak-CSP
      surface (unsafe-inline / unsafe-eval) that webapp-csp-001 must
      flag — emitted, score 80/100 — while webapp-csp-sem-001 (draft)
      must stay silent. Registered in MUST_EMIT_FINDINGS.
Why existing files insufficient: the only prior webapp surface is the
      repo's own next.config.js, which is a real configuration, not a
      controllable negative control; and no existing fixture pairs an
      active rule with a draft rule on the same file.
Expected lifetime: Permanent (regression guard + draft-suppression pair).
Cleanup plan: Not temporary.
Risk: Low. Deliberately insecure configuration confined to a fixture
      directory, excluded from Jest collection, scanned only when the
      fixture is targeted explicitly. It is also the second self-audit
      finding under §7 — accepted and documented.
Required for current week: YES
Avoidable by editing an existing file: NO — folding it into another
      fixture would make that fixture's expected findings ambiguous.

### FAR — __tests__/unit/semantic-runner.test.ts
Path: __tests__/unit/semantic-runner.test.ts
Purpose: The 18-test contract for Week 4 hardening: cache-key
      determinism and invalidation on chunkIds / content / model /
      threshold change, cache hit and miss, maxChecks budget,
      max_input_chars truncation, timeout bounds, fail-open on LLM
      unavailability / invalid JSON / throw-after-retries, structural
      AST deferral, preflight confirmation, debug logging, and the
      draft-rule guard.
Why existing files insufficient: __tests__/llm-layer.test.ts covers
      prompt building and __tests__/contract/spec-parity.test.ts covers
      end-to-end fixture behavior; neither exercises the internal
      cache/budget/fail-open branches of runSemanticChecks.
Expected lifetime: Permanent (regression guard).
Cleanup plan: Not temporary.
Risk: Low. Unit test only; no network call on the asserted paths.
Required for current week: YES
Avoidable by editing an existing file: NO — no existing suite targets
      runSemanticChecks internals.

## 11. DECISION B — approved and active

Recorded decision deviation: the user originally expressed a preference
for option A (cap lib/insight.ts at 40 findings). Option B was retained
and approved instead.

Option B, as applied:
- the test expectation was corrected to the real contract (the builder
  reports the TRUE total and caps only the displayed list, default
  max = 15);
- the test was strengthened with cap assertions (header = true total;
  severity-line count > 0, <= 15, and < the input count);
- lib/insight.ts was left untouched, avoiding a production behavior
  change in the insight route.

DECISION B is approved and active. The test was renamed to "reports the
true total, caps the displayed list, and labels severity";
__tests__/llm-layer.test.ts is 16/16.

## 12. Modified files — matches git diff --name-only

The authoritative set from `git diff --name-only` (15 paths). One
path is excluded from the Week 4 change claim as accidental generated
churn: next-env.d.ts, rewritten by `next build` from .next/dev/types to
.next/types. No source content of it was edited by hand.

Week 4 feature work:
      lib/audit.ts                        webapp-csp-001 emitter
      lib/semantic/runner.ts              draft guard, budget, cache, fail-open
      lib/semantic/retriever.ts           retrieval + fail-open
      docs/specs/webapp.yaml              webapp-csp-001 / webapp-csp-sem-001
      public/knowledge/specs.json         regenerated from the specs
      __tests__/contract/spec-parity.test.ts   MUST_EMIT_FINDINGS + rows
      __tests__/llm-layer.test.ts         DECISION B test (see §11)
      package.json                        Jest testPathIgnorePatterns for fixtures
      docs/notes/_mapping.yaml            corpus mapping re-authoring
      scripts/kg/ingest_markdown.py       chunking / pending-source handling
      scripts/kg/validate_mapping.py      mapping validation

Documentation and portability hygiene (from this session's doc/portability
batches, not Week 4 feature code):
      docs/WEEK-1-REPORT.md               machine path -> <PROJECT_ROOT>
      docs/WEEK-2-REPORT.md               machine path -> <PROJECT_ROOT>
      __tests__/test_specs.py             hardcoded Ollama path ->
                                          REPOSCOPE_MODEL_DIR with a
                                          portable repo-relative fallback

Accidental, excluded from the change claim:
      next-env.d.ts                       generated by next build

New, untracked (justified in §10):
      __tests__/ambiguous-dbt/
      __tests__/broken-iiot/
      __tests__/broken-webapp/
      __tests__/unit/semantic-runner.test.ts
      docs/WEEK-3-REPORT.md               prior-week report (own FAR)
      docs/WEEK-4-REPORT.md               this report (own FAR)

## 13. Retained deviations and the Week 4 decision

Every item below is kept deliberately. None was removed, waived, or
renamed.

1. Build advisory gate — network-dependent, therefore NOT deterministic.
   Final run: PASS on next 16.4.1 (compiled 535 ms, 5/5 static pages
   generated). Earlier in the same session the SAME next 16.4.1 FAILED
   three times at the advisory gate after successful compilation. Both
   outcomes were observed on the identical version, so this is not a
   code regression. The Next.js upgrade to 16.5.1 was NOT performed;
   the installed version remains 16.4.1. The check was NOT disabled or
   bypassed (Rule 33).

2. Model deviation. In use: qwen2.5:7b-instruct-q3_k_m. The canonical
   tag qwen2.5:7b (roadmap §1) is ABSENT from `ollama list`. The roadmap
   §1 precondition is therefore unmet; this is a documented deviation,
   not an approved substitution.

3. Contract suite is not hermetic. spec-parity depends on a live Ollama
   response, so identical code can produce different results across runs.

4. Static-analysis debt: 71 lint warnings (0 errors); generateFindings
   and runSemanticChecks complexity 33 against a limit of 15.

5. lib/knowledge/deterministic.ts remains orphaned, with the measured
   resolveTargets defect recorded in §8.

6. 20 pending_source concepts, justified per WEEK-3-REPORT.md §8.

7. Pre-existing pytest failures, outside Week 4 scope:
   test_general_yaml_covers_every_general_prefixed_id,
   test_every_ts_emitted_rule_id_exists_in_yaml,
   test_notes_corpus_inventory,
   test_industrial_ml_global_subareas_complete,
   test_router_loads_full_corpus,
   test_global_context_always_included,
   test_grounding_context_always_included,
   test_active_rules_are_all_implemented_in_typescript.
   They predate this batch and were neither caused nor fixed by it.

8. Outside-root temp logs — CLOSED. Both were removed and verified
   (WEEK-3-REPORT.md §9).

### Week 4 decision

RED (narrowed).

Cache, budgets, timeouts, structural deferral, preflight, fail-open,
draft suppression, and all three live-fire fixtures are proven by tests
and runtime output, and every executable §3 gate passed in the final
verified run (pnpm test 89/89 with zero skips; build PASS).

GREEN is not claimed, because these requirements are genuinely
unsatisfied: the advisory gate is non-deterministic (§13.1) and the
16.5.1 upgrade was not performed, the roadmap §1 model precondition is
unmet (§13.2), the contract suite is non-hermetic (§13.3), and the
pytest acceptance suite carries pre-existing failures (§13.7).

## 14. Next allowed step

1. Resolve the Next.js advisory through an approved dependency batch.
   The 16.5.1 upgrade was considered and NOT performed; the installed
   version remains 16.4.1. Do not disable the check.
2. Approve or replace the local Ollama model so the roadmap §1
   precondition is met (canonical qwen2.5:7b is absent; the installed
   tag is qwen2.5:7b-instruct-q3_k_m).
3. Reduce the complexity of generateFindings and runSemanticChecks and
   clear the 71 lint warnings.
4. Address the pre-existing pytest failures in __tests__/test_specs.py
   in their own batch.

Do not begin Week 5. Do not commit unless the gate is fully GREEN and
committing is explicitly permitted. Nothing goes to GitHub.
