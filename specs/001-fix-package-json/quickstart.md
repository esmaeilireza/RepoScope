# Quickstart Validation Guide: Fix Package JSON Duplication and Align Rule IDs

**Generated**: 2026-10-31  
**Source**: specs/001-fix-package-json/spec.md  
**Constitution**: .specify/memory/constitution.md v1.0.0  
**Purpose**: Runnable validation scenarios that prove the feature works end-to-end

## Prerequisites

- Node.js installed (compatible with project engine requirements)
- Repository checked out at root directory: `D:\Machine learning\NEXT.JS RepoScope\my-reposcope-app`
- Appropriate permissions to modify `package.json` and TypeScript emitter files within project root
- `npm` available in PATH

## Setup Steps

### 1. Verify current package.json state

```bash
# From project root
node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"
```

**Expected output**: `package.json OK`

If this outputs `package.json OK`, the package.json is valid (single root JSON object). Proceed to step 4.

If this throws `EJSONPARSE`, the package.json has a duplicate root JSON object and needs the fix in step 2.

### 2. Fix package.json duplication (if EJSONPARSE error occurs)

```bash
# From project root
# 1. Open package.json in your editor
# 2. Delete the trailing `}` that closes the first root object
# 3. Delete the trailing `{` and any content after it that forms the second root object
# 3. Save the file

# Verify the fix:
node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"
# Expected output: "package.json OK"
```

### 3. Ensure check:spec-parity script exists

```bash
# From project root
grep '"check:spec-parity"' package.json
```

**Expected**: `"check:spec-parity": "tsx scripts/check-spec-parity.ts"` appears in the `"scripts"` block

If missing, add it:
```json
"scripts": {
  // ... existing scripts
  "check:spec-parity": "tsx scripts/check-spec-parity.ts"
}
```

### 4. Run rule-ID parity validation

```bash
npm run check:spec-parity
```

**Expected output**: Passes with zero divergences reported. All TypeScript rule IDs have matching active YAML rules.

If divergences are reported, follow the constitution Principle V resolution: rename TypeScript emitters to match active YAML rule IDs, or suppress the legacy emitter with justification.

## Validation Scenarios

### Scenario 1: Package.json fresh fix

**Goal**: Prove that fixing the EJSONPARSE error restores npm script execution.

1. Start with package.json having a duplicate root object (EJSONPARSE error)
2. Apply the fix from step 2
3. Run validation scenario A:
   ```bash
   node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"
   ```
   **Expected**: Outputs `package.json OK`

4. Run validation scenario B:
   ```bash
   npm run
   ```
   **Expected**: No EJSONPARSE error; all scripts execute

### Scenario 2: Rule-ID parity validation

**Goal**: Prove that TypeScript rule IDs align with YAML specs.

1. Ensure package.json is valid (from scenario 1)
2. Run the parity check:
   ```bash
   npm run check:spec-parity
   ```
3. **Expected outcomes**:
   - **Pass**: All TypeScript rule IDs have matching active YAML rules; zero divergences
   - **Fail**: Divergences reported; review constitution Principle V for resolution guidance

### Scenario 3: Constitution compliance verification

**Goal**: Prove that the fix maintains constitution compliance.

1. Verify constitution.md version and principles:
   ```bash
   # Check version line
   grep 'Version' .specify/memory/constitution.md
   # Expected: Version: 1.0.0 | Ratified: 2026-10-30 | Last Amended: 2026-10-30
   
   # Check principles are documented
   grep -c 'Core Principles' .specify/memory/constitution.md
   # Expected: 6 principles listed (Code Quality, Deterministic Evaluation, Structural Grounding, Strict TypeScript Safety, YAML/TypeScript Rule-ID Parity, No Ungrounded Citations)
   ```

**Expected outcomes**:
- Constitution version is 1.0.0
- All 6 principles are documented
- No new violations introduced by the fix

## Expected Outcomes

After completing the above steps, the following should be true:

- [ ] `package.json` parses cleanly — `node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"` outputs "package.json OK"
- [ ] `npm run check:spec-parity` passes with zero divergences
- [ ] No EJSONPARSE error when running npm scripts
- [ ] Constitution compliance maintained (v1.0.0 with all 6 principles documented)
- [ ] No ungrounded citations or assertions in modified files

## What This Guide Does NOT Include

- Full implementation code, model/service/controller bodies, migrations, or complete test suites
- Detailed TypeScript compiler configuration changes
- Neo4j database setup or configuration
- Comprehensive end-to-end testing beyond the specified validation scenarios

**Keep this artifact as a validation/run guide**: Implementation details belong in `tasks.md` and the implementation phase. This quickstart.md is intended to be a concise, runnable validation guide that proves the feature works end-to-end from a fresh state.

---

## Contracts Directory Note

The `/contracts/` directory contains the following contract definitions (created during Phase 1 design):

1. **package-json-schema-contract.json** — Schema validation requirements for package.json, including script integrity checks and single-root JSON validation
2. **rule-id-parity-contract.json** — TypeScript/YAML parity requirements, divergence detection procedures, and resolution steps

These contracts are referenced in the `data-model.md` and serve as the formal agreement between the TypeScript rule emitters and YAML specifications as required by constitution Principle V. The contracts directory will be populated during the implementation planning phase following NEEDS CLARIFICATION resolution.

---

## Constitution Compliance Quick Reference

| Principle | relevance to this quickstart |
|-----------|-----------------------------|
| I. Code Quality | Package.json fix ensures code maintainability; single-root JSON = consistent formatting |
| II. Deterministic Evaluation | npm script execution must produce identical results given identical inputs (no EJSONPARSE) |
| III. Structural Grounding | package.json structure must be grounded in valid JSON; rule-ID parity grounded in constitution |
| IV. Strict TypeScript Safety | No `any` types in public APIs; rule-ID alignment enforces strong contracts |
| V. YAML/TypeScript Rule-ID Parity & No Ungrounded Citations | Core of the quickstart — rule IDs must resolve identically across formats |
| Governance | Quickstart validates compliance with constitution v1.0.0 before and after fixes |