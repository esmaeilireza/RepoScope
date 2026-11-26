// scripts/check-spec-parity.ts
//
// Standalone CI gate.
// Fails non-zero if any finding ID emitted by the RepoScope CLI is absent
// from public/knowledge/specs.json, or if a draft/spec-only rule fires.
//
// Usage:
//   npm run check:spec-parity -- --repo __tests__/broken-dbt --profile dataops
//   npm run check:spec-parity -- --repo ../_external/jaffle_shop --profile dataops
//
// This file must live outside __tests__, otherwise Jest will collect it as
// a test and execute it without --repo, causing a false failure.

import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";

interface CliArgs {
  readonly repo: string;
  readonly profiles: readonly string[];
}

interface Finding {
  readonly ruleId: string;
  readonly file?: string;
  readonly severity?: string;
  readonly title?: string;
  readonly detail?: string;
}

interface SpecRule {
  readonly id: string;
  readonly status?: string;
}

interface SpecBundle {
  readonly rules?: readonly SpecRule[];
}

type Specs = Readonly<Record<string, SpecBundle>>;

interface KnownIds {
  readonly all: ReadonlySet<string>;
  readonly active: ReadonlySet<string>;
}

const repoRoot = path.resolve(__dirname, "..");
const specsPath = path.join(repoRoot, "public", "knowledge", "specs.json");
const auditScriptPath = path.join(repoRoot, "scripts", "reposcope-audit.ts");

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function parseArgs(): CliArgs {
  const argv = process.argv.slice(2);

  let repo = "";
  const profiles: string[] = [];

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];

    if (arg === "--repo") {
      const next = argv[i + 1];
      if (!next) {
        throw new Error("--repo requires a value");
      }
      repo = next;
      i += 1;
      continue;
    }

    if (arg === "--profile") {
      const next = argv[i + 1];
      if (!next) {
        throw new Error("--profile requires a value");
      }
      profiles.push(next.toLowerCase());
      i += 1;
      continue;
    }

    if (arg.startsWith("--profile=")) {
      profiles.push(arg.slice("--profile=".length).toLowerCase());
      continue;
    }

    throw new Error(`Unknown argument: ${arg}`);
  }

  if (!repo) {
    throw new Error("--repo is required");
  }

  if (profiles.length === 0) {
    profiles.push("dataops", "webapp", "iiot");
  }

  return {
    repo,
    profiles: Array.from(new Set(profiles)),
  };
}

function readJsonFile<T>(filePath: string): T {
  if (!fs.existsSync(filePath)) {
    throw new Error(`Missing required JSON file: ${filePath}`);
  }

  const raw = fs.readFileSync(filePath, "utf-8");

  try {
    return JSON.parse(raw) as T;
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    throw new Error(`Failed to parse JSON file ${filePath}: ${message}`);
  }
}

function loadSpecs(): Specs {
  return readJsonFile<Specs>(specsPath);
}

function collectKnownIds(specs: Specs): KnownIds {
  const all = new Set<string>();
  const active = new Set<string>();

  for (const bundle of Object.values(specs)) {
    const rules = bundle.rules ?? [];

    for (const rule of rules) {
      if (!rule.id) continue;

      all.add(rule.id);

      const status = rule.status ?? "active";
      if (status === "active" || status === "implemented") {
        active.add(rule.id);
      }
    }
  }

  return { all, active };
}

// STRICT parser. The CLI is now invoked directly via `node --import tsx` and
// its stdout contract is "exactly the JSON payload". Any npm banner prefix,
// trailing timing line, or other non-JSON garbage must fail here — so that a
// contract breach surfaces at the source instead of being sliced away.
export function parseCliFindings(stdout: string): Finding[] {
  const trimmed = stdout.trim();

  if (!trimmed) {
    throw new Error("RepoScope CLI produced no JSON stdout.");
  }

  let payload: unknown;

  try {
    payload = JSON.parse(trimmed);
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    throw new Error(
      `RepoScope CLI stdout was not valid JSON: ${message}\n` +
        `stdout preview (first 1000 chars):\n${trimmed.slice(0, 1000)}`,
    );
  }

  if (Array.isArray(payload)) {
    return payload as Finding[];
  }

  if (isRecord(payload)) {
    const findings = payload.findings;

    if (Array.isArray(findings)) {
      return findings as Finding[];
    }
  }

  throw new Error(
    "RepoScope CLI JSON did not contain a findings array.\n" +
      `payload preview:\n${JSON.stringify(payload).slice(0, 1000)}`,
  );
}

function runCliJson(repoPath: string, profiles: readonly string[]): Finding[] {
  // Repeated flags, not `--profile a,b,c`. RepoScope's parser (and virtually
  // every Node CLI argument parser) treats `--profile a,b` as a single
  // comma-containing value.
  const profileArgs = profiles.flatMap((profile) => ["--profile", profile]);

  // Invoke the TS entrypoint directly via node + tsx. This avoids two
  // problems that the old `npm run reposcope -- …` wrapper caused:
  //   1) Passing args with `shell: true` triggers DEP0190 (Node 22+).
  //   2) npm prepends a banner to stdout, which forced the parser to slice
  //      from the first '{' to the last '}' and silently tolerate garbage.
  // With no shell there is also no Windows `.cmd`-shim ENOENT to work around.
  const result = spawnSync(
    process.execPath,
    [
      "--import",
      "tsx",
      auditScriptPath,
      "--repo",
      repoPath,
      ...profileArgs,
      "--json",
    ],
    {
      cwd: repoRoot,
      encoding: "utf8",
      shell: false,
      maxBuffer: 20 * 1024 * 1024,
    },
  );

  if (result.error) {
    throw new Error(`Failed to execute RepoScope CLI: ${result.error.message}`);
  }

  const stdout = result.stdout ?? "";
  const stderr = result.stderr ?? "";

  const findings = parseCliFindings(stdout);

  if (result.status !== 0 && findings.length === 0) {
    throw new Error(
      `RepoScope CLI exited with code ${result.status} and produced no findings.\n` +
        `stderr preview:\n${stderr.slice(0, 1000)}`,
    );
  }

  return findings;
}

function formatFinding(finding: Finding): string {
  const file = finding.file ? ` file=${finding.file}` : "";
  const severity = finding.severity ? ` severity=${finding.severity}` : "";
  return `${finding.ruleId}${severity}${file}`;
}

function main(): void {
  const args = parseArgs();
  const specs = loadSpecs();
  const known = collectKnownIds(specs);

  const allFindings = runCliJson(args.repo, args.profiles);

  const unknown = allFindings.filter(
    (finding) => !known.all.has(finding.ruleId),
  );

  const nonActive = allFindings.filter(
    (finding) =>
      known.all.has(finding.ruleId) && !known.active.has(finding.ruleId),
  );

  let failed = false;

  if (unknown.length > 0) {
    failed = true;
    console.error("UNKNOWN RULE IDS:");
    for (const finding of unknown) {
      console.error(`  - ${formatFinding(finding)}`);
    }
    console.error(
      "Fix: add missing rules to docs/specs/*.yaml, rebuild specs.json, " +
        "or disable legacy hardcoded emitters in lib/dataops-audit.ts.",
    );
  }

  if (nonActive.length > 0) {
    failed = true;
    console.error("DRAFT/SPEC-ONLY RULE IDS FIRED:");
    for (const finding of nonActive) {
      console.error(`  - ${formatFinding(finding)}`);
    }
    console.error(
      "Fix: filter non-active rules before emitting findings, or promote " +
        "the rule in docs/specs/*.yaml and rebuild/reseed.",
    );
  }

  if (failed) {
    process.exit(1);
  }

  console.log(
    `OK: ${allFindings.length} finding(s) all mapped to active specs.json rules.`,
  );
}

// Only run main() when this file is the entrypoint. Tests import
// `parseCliFindings` from here; argv[1] is Jest's binary in that case, so
// main() is skipped. Without this guard, importing the module would trip
// "--repo is required" and process.exit(1) before the test could run.
function shouldRunMain(): boolean {
  const entry = process.argv[1];
  if (typeof entry !== "string") return false;
  return /(^|[\\/])check-spec-parity\.(ts|js|mjs|cjs)$/.test(entry);
}

if (shouldRunMain()) {
  // Wrap main() so a thrown parse / spawn / IO error produces a clean
  // one-line message in CI logs instead of an unhandled-rejection stack trace.
  try {
    main();
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    console.error(`check-spec-parity failed: ${message}`);
    process.exit(1);
  }
}