/**
 * US3 (T037 / T038) — `ast_ref` on structural findings.
 *
 * Tests first: this file is expected to be RED until T039–T041 land. Every
 * test asserts the `ast_ref` premise explicitly so that a missing feature
 * fails loudly instead of passing vacuously.
 *
 * Why the public seam `runStructuralChecks` is used: `buildStructuralFinding`
 * is not exported from `lib/knowledge/structural.ts`, and this batch may not
 * change `lib/**`. Going through the exported seam also proves the reference
 * survives the real parser → normalizer → finding pipeline, which a direct
 * unit call would not.
 *
 * Constraints honoured here: no Neo4j, no global AST counts, no temp files, no
 * writes, no added dependencies, no production-type imports that do not exist
 * yet (the `AstRef` shape is declared locally, per the data-model contract).
 */
import path from "node:path";

import { runStructuralChecks } from "@/lib/knowledge/structural";
import type { Finding, RuleSpec } from "@/lib/types";

/** Repo-relative path of the fact model that contains a natural-key join. */
const FACT_MODEL = "models/marts/facts/fct_orders.sql";

/** Fixture root; the parser script itself still resolves from the project root. */
const BROKEN_DBT_ROOT = path.join(process.cwd(), "__tests__", "broken-dbt");

/**
 * Local mirror of the `AstRef` contract from
 * `specs/003-repo-ast-graph/data-model.md`. Duplicated on purpose: the
 * production type does not exist yet (T039), and importing a missing type
 * would fail typecheck for the wrong reason.
 */
interface AstRefShape {
  kind: string;
  /** Repo-relative path — never a machine path. */
  file: string;
  /** 1-based, or `null` when the originating hit carries no line. */
  line: number | null;
  column?: string;
  table?: string;
}

type StructuralFinding = Finding & {
  metadata?: Record<string, unknown>;
};

/** AST node kinds documented for `ast_ref.kind`. */
const ALLOWED_AST_REF_KINDS: string[] = ["Model", "Table", "Column", "Join"];

/**
 * Rule that drives the current SQL structural parser over the fact model.
 * Mirrors the shape of the shipped `dataops-dim-ast-001` rule.
 */
function naturalKeyJoinRule(): RuleSpec {
  return {
    id: "test-ast-ref-001",
    profile: "dataops",
    severity: "warning",
    title: "Fact table uses natural key joins",
    rationale:
      "Test fixture rule: drives the structural parser so a natural_key_join hit is produced.",
    checks: [
      {
        type: "structural_ast",
        parser: "sql",
        file_glob: "**/*.sql",
      },
    ],
    fix: "Join on surrogate keys.",
    references: [],
  };
}

/** Runs the real parser pipeline once and returns the structural findings. */
async function factModelFindings(): Promise<StructuralFinding[]> {
  const findings = await runStructuralChecks(
    [naturalKeyJoinRule()],
    { [FACT_MODEL]: "" },
    { repoRoot: BROKEN_DBT_ROOT },
  );
  return findings as StructuralFinding[];
}

function astRefOf(finding: StructuralFinding): AstRefShape | undefined {
  return finding.metadata?.ast_ref as AstRefShape | undefined;
}

/**
 * A machine path is an absolute drive-letter path or an absolute POSIX path.
 * Building this from `path` keeps any literal local path out of the suite.
 */
function isMachinePath(value: string): boolean {
  return path.win32.isAbsolute(value) || path.posix.isAbsolute(value);
}

function hasOwn(target: Record<string, unknown>, key: string): boolean {
  return Object.prototype.hasOwnProperty.call(target, key);
}

describe("US3 ast_ref on structural findings", () => {
  jest.setTimeout(30_000);

  let findings: StructuralFinding[];

  beforeAll(async () => {
    findings = await factModelFindings();
  });

  it("T037: a natural_key_join hit yields metadata.ast_ref with kind, file and numeric line", () => {
    // Premise: the fixture must actually produce a structural finding. If this
    // is empty the parser was skipped (missing python / missing fixture), which
    // is an environment failure, not a passing test.
    expect(findings.length).toBeGreaterThan(0);

    const finding = findings[0];
    const ref = astRefOf(finding);

    expect(finding.metadata).toBeDefined();
    expect(ref).toBeDefined();

    const astRef = ref as AstRefShape;

    // kind must be one of the documented AST node kinds.
    expect(ALLOWED_AST_REF_KINDS).toContain(astRef.kind);

    // file must be present and repo-relative.
    expect(typeof astRef.file).toBe("string");
    expect(astRef.file).toBe(FACT_MODEL);
    expect(isMachinePath(astRef.file)).toBe(false);

    // line is numeric when the hit carries one (the fixture's join does).
    expect(typeof astRef.line).toBe("number");
    expect(Number.isInteger(astRef.line as number)).toBe(true);
    expect(astRef.line as number).toBeGreaterThan(0);
  });

  it("T038: ast_ref is typed null-or-number on line and never carries a machine path", () => {
    expect(findings.length).toBeGreaterThan(0);

    for (const finding of findings) {
      const ref = astRefOf(finding);

      // Same premise as T037: the reference must exist before its typing is
      // meaningful. Without this the assertions below would pass vacuously.
      expect(ref).toBeDefined();

      const astRef = ref as AstRefShape;
      const line = astRef.line;

      // `line` must be an integer or an explicit null — never `undefined`,
      // `NaN`, or a string. This is the typed-null contract from T038: a hit
      // without a line must produce `null` (or an omitted `line`), not a
      // sanded-over undefined.
      const lineIsTyped =
        line === null || (typeof line === "number" && Number.isInteger(line));
      expect(lineIsTyped).toBe(true);
      if (typeof line === "number") {
        expect(line).toBeGreaterThan(0);
      }

      // No machine path anywhere in the reference.
      expect(typeof astRef.file).toBe("string");
      expect(isMachinePath(astRef.file)).toBe(false);
      expect(JSON.stringify(astRef)).not.toMatch(/[A-Za-z]:[\\/]/);
    }
  });

  it("T038: existing natural_key_join metadata keys survive alongside ast_ref", () => {
    expect(findings.length).toBeGreaterThan(0);

    const finding = findings[0];
    const metadata = finding.metadata as Record<string, unknown>;

    // T041 compatibility contract: adding ast_ref must not displace the keys
    // that downstream consumers (scoring, rendering) already read.
    expect(astRefOf(finding)).toBeDefined();
    expect(metadata.layer).toBe("structural");
    expect(metadata.violationKind).toBe("natural_key_join");
    expect(typeof metadata.column).toBe("string");
    expect(hasOwn(metadata, "tableAlias")).toBe(true);
    expect(hasOwn(metadata, "line")).toBe(true);
    expect(typeof metadata.context).toBe("string");
  });
});
