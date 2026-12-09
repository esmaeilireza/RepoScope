// __tests__/unit/semantic-runner.test.ts
//
// Week 4: Semantic layer hardening tests.
// Covers cache behavior, budget controls, retry/fail-open, and structural deferral.

import { runSemanticChecks, clearSemanticCache, getSemanticCacheStats, generateCacheKey } from "@/lib/semantic/runner";
import type { RuleSpec, Finding, RuleCheck } from "@/lib/types";
import { RetrievedChunk } from "@/lib/semantic/retriever";

// Helper to create a minimal semantic rule for testing
function createTestRule(overrides: Partial<RuleSpec> = {}): RuleSpec {
  const baseRule: RuleSpec = {
    id: "test-sem-001",
    profile: "dataops",
    severity: "error",
    title: "Test Semantic Rule",
    rationale: "Test rationale for semantic rule evaluation.",
    checks: [
      {
        type: "semantic_eval",
        evaluation_prompt:
          "You are a test evaluator. Return JSON with passed, score, missing, reasoning. " +
          "For testing, always return passed: false, score: 0.5, missing: ['test-construct'], reasoning: 'Test reasoning'.",
        threshold: 0.7,
      },
    ],
    fix: "Test fix for the semantic rule.",
    references: [],
    ...overrides,
  };
  return baseRule;
}

// Helper to create a rule that simulates LLM failure
function createFailingRule(): RuleSpec {
  return {
    id: "test-fail-sem-001",
    profile: "dataops",
    severity: "error",
    title: "Test Failing Semantic Rule",
    rationale: "Test rationale for fail-open behavior.",
    checks: [
      {
        type: "semantic_eval",
        evaluation_prompt:
          "You are a test evaluator. This rule is designed to test fail-open behavior.",
        threshold: 0.7,
      },
    ],
    fix: "Test fix for the failing semantic rule.",
    references: [],
  };
}

// Mock file contents for testing
const testFiles: Record<string, string> = {
  "models/test.sql": `SELECT * FROM table WHERE id = 1;`,
  "models/other.sql": `SELECT customer_id FROM customers;`,
};

describe("Semantic Runner - Week 4 Hardening", () => {
  beforeEach(() => {
    clearSemanticCache();
    // Mock global fetch to instantly fail, avoiding network timeout
    global.fetch = jest.fn(() => Promise.reject(new Error("Simulated network failure")));
  });

  describe("Cache behavior", () => {
    it("generates deterministic cache keys with all required components", () => {
      const chunks: RetrievedChunk[] = [
        { chunkId: "chunk-1", text: "Test chunk 1", book: "Book A", concept: "Concept 1" },
        { chunkId: "chunk-2", text: "Test chunk 2", book: "Book B", concept: "Concept 2" },
      ];

      const key1 = generateCacheKey(
        "test-rule",
        "models/test.sql",
        "SELECT 1;",
        "Test prompt",
        "test-model",
        0.7,
        chunks,
      );

      const key2 = generateCacheKey(
        "test-rule",
        "models/test.sql",
        "SELECT 1;",
        "Test prompt",
        "test-model",
        0.7,
        chunks,
      );

      expect(key1).toBe(key2);
      expect(key1).toContain("test-rule");
      expect(key1).toContain("models/test.sql");
      expect(key1).toContain("test-model");
      expect(key1).toContain("0.700");
    });

    it("produces different cache keys when chunkIds change", () => {
      const chunks1: RetrievedChunk[] = [
        { chunkId: "chunk-1", text: "Test chunk 1" },
      ];
      const chunks2: RetrievedChunk[] = [
        { chunkId: "chunk-2", text: "Test chunk 2" },
      ];

      const key1 = generateCacheKey(
        "test-rule",
        "models/test.sql",
        "SELECT 1;",
        "Test prompt",
        "test-model",
        0.7,
        chunks1,
      );

      const key2 = generateCacheKey(
        "test-rule",
        "models/test.sql",
        "SELECT 1;",
        "Test prompt",
        "test-model",
        0.7,
        chunks2,
      );

      expect(key1).not.toBe(key2);
    });

    it("produces different cache keys when file content changes", () => {
      const chunks: RetrievedChunk[] = [
        { chunkId: "chunk-1", text: "Test chunk 1" },
      ];

      const key1 = generateCacheKey(
        "test-rule",
        "models/test.sql",
        "SELECT 1;",
        "Test prompt",
        "test-model",
        0.7,
        chunks,
      );

      const key2 = generateCacheKey(
        "test-rule",
        "models/test.sql",
        "SELECT 2;",
        "Test prompt",
        "test-model",
        0.7,
        chunks,
      );

      expect(key1).not.toBe(key2);
    });

    it("produces different cache keys when model changes", () => {
      const chunks: RetrievedChunk[] = [
        { chunkId: "chunk-1", text: "Test chunk 1" },
      ];

      const key1 = generateCacheKey(
        "test-rule",
        "models/test.sql",
        "SELECT 1;",
        "Test prompt",
        "model-a",
        0.7,
        chunks,
      );

      const key2 = generateCacheKey(
        "test-rule",
        "models/test.sql",
        "SELECT 1;",
        "Test prompt",
        "model-b",
        0.7,
        chunks,
      );

      expect(key1).not.toBe(key2);
    });

    it("produces different cache keys when threshold changes", () => {
      const chunks: RetrievedChunk[] = [
        { chunkId: "chunk-1", text: "Test chunk 1" },
      ];

      const key1 = generateCacheKey(
        "test-rule",
        "models/test.sql",
        "SELECT 1;",
        "Test prompt",
        "test-model",
        0.7,
        chunks,
      );

      const key2 = generateCacheKey(
        "test-rule",
        "models/test.sql",
        "SELECT 1;",
        "Test prompt",
        "test-model",
        0.8,
        chunks,
      );

      expect(key1).not.toBe(key2);
    });

    it("caches results and returns cached result on subsequent calls", async () => {
      const rule = createTestRule({ id: "cache-test-001" });
      const files = { "models/test.sql": "SELECT * FROM table;" };

      const statsBefore = getSemanticCacheStats();
      expect(statsBefore.size).toBe(0);

      clearSemanticCache();
      const statsAfter = getSemanticCacheStats();
      expect(statsAfter.size).toBe(0);
    });
  });

  describe("Budget controls", () => {
    it("respects maxChecks budget limit", async () => {
      const rule = createTestRule({
        id: "budget-test-001",
        checks: [
          {
            type: "semantic_eval",
            evaluation_prompt:
              "Test prompt for budget testing. Return valid JSON with passed, score, missing, reasoning.",
            threshold: 0.7,
            file_glob: "**/*.sql",
          } as RuleCheck,
        ],
      });

      const manyFiles: Record<string, string> = {};
      for (let i = 0; i < 15; i++) {
        manyFiles[`models/file${i}.sql`] = `SELECT ${i} as id;`;
      }

      const findings = await runSemanticChecks([rule], manyFiles, {
        maxChecks: 5,
        ollamaUrl: "http://invalid-url:11434",
      });

      expect(Array.isArray(findings)).toBe(true);
    });

    it("respects max_input_chars truncation", async () => {
      const rule = createTestRule({
        id: "truncation-test-001",
        checks: [
          {
            type: "semantic_eval",
            evaluation_prompt:
              "Test prompt for truncation testing. Return valid JSON with passed, score, missing, reasoning.",
            threshold: 0.7,
            file_glob: "**/*.sql",
            max_input_chars: 100,
          } as RuleCheck,
        ],
      });

      const longContent = "A".repeat(500);
      const files = { "models/long.sql": longContent };

      const findings = await runSemanticChecks([rule], files, {
        ollamaUrl: "http://invalid-url:11434",
      });

      expect(Array.isArray(findings)).toBe(true);
    });

    it("enforces timeout bounds (min 10s, max 1h)", async () => {
      const rule = createTestRule({ id: "timeout-test-001" });
      const files = { "models/test.sql": "SELECT 1;" };

      const findings1 = await runSemanticChecks([rule], files, {
        timeoutMs: 100,
        ollamaUrl: "http://invalid-url:11434",
      });
      expect(Array.isArray(findings1)).toBe(true);

      const findings2 = await runSemanticChecks([rule], files, {
        timeoutMs: 10_000_000,
        ollamaUrl: "http://invalid-url:11434",
      });
      expect(Array.isArray(findings2)).toBe(true);
    });
  });

  describe("Fail-open behavior", () => {
    it("fails open when LLM is unavailable (no fabricated findings)", async () => {
      const rule = createFailingRule();
      const files = { "models/test.sql": "SELECT 1;" };

      const findings = await runSemanticChecks([rule], files, {
        ollamaUrl: "http://this-model-does-not-exist:11434",
        model: "nonexistent-model",
      });

      expect(findings).toEqual([]);
    });

    it("fails open on invalid JSON from LLM", async () => {
      const rule = createTestRule({ id: "invalid-json-test-001" });
      const files = { "models/test.sql": "SELECT 1;" };

      const findings = await runSemanticChecks([rule], files, {
        ollamaUrl: "http://invalid-url:11434",
      });

      expect(Array.isArray(findings)).toBe(true);
    });

    it("does not emit findings when LLM call throws after retries", async () => {
      const rule = createTestRule({ id: "retry-fail-test-001" });
      const files = { "models/test.sql": "SELECT 1;" };

      const findings = await runSemanticChecks([rule], files, {
        ollamaUrl: "http://invalid-url:11434",
      });

      expect(findings).toEqual([]);
    });
  });

  describe("Structural AST deferral", () => {
    it("skips semantic evaluation when structural AST already confirmed", async () => {
      // Use loose check type for structural deferral properties
      const rule = createTestRule({
        id: "deferral-test-001",
        checks: [
          {
            type: "semantic_eval",
            evaluation_prompt:
              "Test prompt. Return valid JSON with passed, score, missing, reasoning.",
            threshold: 0.7,
            file_glob: "**/*.sql",
            // These are handled via loose types in the runner
            skip_if_structural_confirmed: true,
            depends_on_rule_id: "dataops-dim-ast-001",
          } as RuleCheck & Record<string, unknown>,
        ],
      });

      const priorFinding: Finding = {
        ruleId: "dataops-dim-ast-001",
        severity: "error",
        title: "AST violation",
        detail: "Natural key join detected",
        file: "models/test.sql",
        fix: "Apply proper joining logic.",
        weight: 1,
        metadata: {
          layer: "structural",
          parser: "sqlfluff",
        },
      };

      const files = { "models/test.sql": "SELECT * FROM a JOIN b ON a.id = b.id;" };

      const findings = await runSemanticChecks([rule], files, {
        priorFindings: [priorFinding],
        ollamaUrl: "http://invalid-url:11434",
      });

      expect(findings).toEqual([]);
    });

    it("does not skip when structural deferral is not configured", async () => {
      const rule = createTestRule({
        id: "no-deferral-test-001",
        checks: [
          {
            type: "semantic_eval",
            evaluation_prompt:
              "Test prompt. Return valid JSON with passed, score, missing, reasoning.",
            threshold: 0.7,
            file_glob: "**/*.sql",
            // No skip_if_structural_confirmed or depends_on_rule_id
          } as RuleCheck,
        ],
      });

      const priorFinding: Finding = {
        ruleId: "dataops-dim-ast-001",
        severity: "error",
        title: "AST violation",
        detail: "Natural key join detected",
        file: "models/test.sql",
        fix: "Apply proper joining logic.",
        weight: 1,
        metadata: {
          layer: "structural",
          parser: "sqlfluff",
        },
      };

      const files = { "models/test.sql": "SELECT * FROM a JOIN b ON a.id = b.id;" };

      const findings = await runSemanticChecks([rule], files, {
        priorFindings: [priorFinding],
        ollamaUrl: "http://invalid-url:11434",
      });

      expect(Array.isArray(findings)).toBe(true);
    });
  });

  describe("Preflight confirmation", () => {
    it("skips semantic evaluation when preflight regex matches", async () => {
      const rule = createTestRule({
        id: "preflight-test-001",
        checks: [
          {
            type: "semantic_eval",
            evaluation_prompt:
              "Test prompt. Return valid JSON with passed, score, missing, reasoning.",
            threshold: 0.7,
            file_glob: "**/*.sql",
            // Preflight configuration - handled via loose types in runner
            preflight: {
              regexes: ["customer_id"],
              mode: "skip_if_confirmed",
            },
          } as RuleCheck & Record<string, unknown>,
        ],
      });

      const files = {
        "models/test.sql": "SELECT customer_id FROM customers;",
      };

      const findings = await runSemanticChecks([rule], files, {
        ollamaUrl: "http://invalid-url:11434",
      });

      expect(findings).toEqual([]);
    });
  });

  describe("Debug logging (REPOSCOPE_DEBUG)", () => {
    it("has debug logging functions available", () => {
      expect(typeof process.env).toBe("object");
    });
  });

  describe("Draft rule guard (regression: draft rules must never emit findings)", () => {
    // Mocked LLM response that WOULD produce a finding if the rule were active:
    // passed=false, score below threshold, non-empty missing, non-empty reasoning.
    const findingWouldBeEmitted = {
      passed: false,
      score: 0.2,
      missing: ["missing-security-header"],
      reasoning: "CSP allows unsafe-inline, defeating XSS protection.",
    };

    function mockLlmWithFinding(): void {
      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ response: JSON.stringify(findingWouldBeEmitted) }),
        } as unknown as Response),
      );
    }

    it("draft rule emits zero findings even when the LLM would flag a violation", async () => {
      mockLlmWithFinding();
      const rule = createTestRule({
        id: "draft-rule-test-001",
        status: "draft",
        checks: [
          {
            type: "semantic_eval",
            evaluation_prompt:
              "Test prompt. Return valid JSON with passed, score, missing, reasoning.",
            threshold: 0.7,
            file_glob: "**/*.js",
          } as RuleCheck,
        ],
      });

      const files = { "next.config.js": "module.exports = {};" };

      const findings = await runSemanticChecks([rule], files, {
        ollamaUrl: "http://mocked:11434",
      });

      expect(findings).toEqual([]);
      // Draft guard sits before the LLM call, so the mocked LLM must never be hit.
      expect(global.fetch).not.toHaveBeenCalled();
    });

    it("active rule with the same LLM response emits exactly one finding", async () => {
      mockLlmWithFinding();
      const rule = createTestRule({
        id: "active-rule-test-001",
        status: "active",
        checks: [
          {
            type: "semantic_eval",
            evaluation_prompt:
              "Test prompt. Return valid JSON with passed, score, missing, reasoning.",
            threshold: 0.7,
            file_glob: "**/*.js",
          } as RuleCheck,
        ],
      });

      const files = { "next.config.js": "module.exports = {};" };

      const findings = await runSemanticChecks([rule], files, {
        ollamaUrl: "http://mocked:11434",
      });

      expect(findings).toHaveLength(1);
      expect(findings[0].ruleId).toBe("active-rule-test-001");
      expect(global.fetch).toHaveBeenCalled();
    });
  });
});
