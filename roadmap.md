# RepoScope — Final Week-by-Week Execution Roadmap
**Version 1.1 (patched) · Complete, Corrected, Local-Only, Safety-Enforced · PowerShell / pnpm / OpenCode**

**Change summary v1.1:** Restored `broken-webapp` fixture coverage (Week 4); introduced path-token convention and strengthened portability gate; replaced P0 placeholders with mechanical resolvers; added verify-first skill sourcing; fixed Week 5 graph fragment/acceptance-query consistency; restarted section numbering; added service preconditions and safe env cleanup.

---

## Pre-Roadmap Verification: Setup Errors That Must Stay Corrected

| Erroneous advice | Verdict | Correct action |
|---|---|---|
| Hardcode `--repo . --profile dataops` into `check:spec-parity` | Wrong. Breaks the fixture contract. | Keep the script arg-driven. The gate passes `--repo __tests__/broken-dbt` and `--repo __tests__/fixed-dbt`. Bare invocation failing with `--repo is required` is correct graceful behavior (§4.2). |
| Rename `providers`→`provider`, `settings`→`options`, `skills`→`{paths:[…]}` | Wrong for current OpenCode. | Keep documented keys: `providers`, `settings`, plain `skills` array, `mcp.servers` with `disabled`. Plugin key is `plugins` (plural). Slash-containing upstream model IDs use a short alias + `modelID`. |
| `npm install superpowers --prefix "$HOME\.config\opencode"` as the install method | Unverified; writes outside root. | Copy the 3 selected skill folders into your registered skills source (§P0.2). No plugin needed. Full-plugin mode follows superpowers' official `.opencode/INSTALL.md`. |
| Run `install.sh` directly in PowerShell | It is a bash script. | Use Git Bash, or mechanically copy the 4 selected agent files (§P0.3, recommended). |

---

## (a) Immediate Technical Fix — The Full Corrected Roadmap
Below is the complete, corrected, local-only, safety-enforced version of the week-by-week execution plan for RepoScope. It is written in English so you can give it directly to an AI coding agent.

This version adds your non-negotiable requirements:
- At the end of every week, all required tests and checks must be executed.
- Absolutely nothing may be placed in GitHub.
- No push, no remote commit, no pull request, no release, no gist, no uploaded artifact.
- All work, fixes, tests, generated artifacts, temporary files, and validation must happen inside your project root.
- The agent must not modify system files.
- The agent must not delete or edit Windows operating-system files.
- The agent must not make unnecessary file additions.
- Every new file must have a clear engineering justification.
- The agent must receive these rules at the start of every week.
- The agent must report compliance at the end of every week.

---

# 0. Mandatory Agent Safety Contract
Give this contract to the AI agent before any weekly work begins. Repeat it at the start of every week.

```text
YOU ARE WORKING ON REPOSCOPE.
PROJECT ROOT: <PROJECT_ROOT>   (resolved at session start; see §0.1)
ALL WORK MUST HAPPEN INSIDE THIS PROJECT ROOT.
ABSOLUTE RULES:
1. Do not modify anything outside the project root.
2. Do not modify Windows system files.
3. Do not modify files under C:\Windows, C:\Program Files, C:\Program Files (x86), System32, SysWOW64, drivers, services, registry, hosts file, firewall rules, Group Policy, or any OS-managed location.
4. Do not delete, move, rename, or edit operating-system files.
5. Do not run administrative escalation unless explicitly approved by the user.
6. Do not run destructive commands outside the project root.
7. Do not use sudo, runas, takeown, icacls, diskpart, format, or equivalent privileged/system-modifying commands.
8. Do not push to GitHub.
9. Do not create remote branches.
10. Do not open pull requests.
11. Do not create releases.
12. Do not upload artifacts to GitHub, gists, clouds, or external services.
13. Do not place anything in GitHub unless the user explicitly approves a separate publishing step.
14. Local commits are allowed only after the end-of-week gate is fully green and only if the user explicitly permits local committing. Otherwise, leave changes local and report them.
15. Do not add unnecessary files.
16. Before creating any new file, the agent must state:
- exact file path
- purpose of the file
- why an existing file cannot be used
- expected lifetime of the file
- cleanup plan if it is temporary
- risk introduced by the file
17. If the justification is weak, do not create the file.
18. Do not leave temporary audit dumps, logs, backups, scratch files, or generated artifacts in the project root.
19. If a temporary file is unavoidable, place it under an ignored temporary directory such as `.tmp/`, delete it immediately after use, and report that it was removed.
20. Do not install global packages automatically.
21. Do not run global installers automatically.
22. If a required tool is missing, stop and report it. Do not modify the system to install it unless the user explicitly approves that as a separate prerequisite task (P0).
23. Do not modify generated `public/knowledge/specs.json` directly. Edit `docs/specs/*.yaml`, then rebuild.
24. Do not fabricate test results.
25. Do not claim a task is complete until the full end-of-week gate passes.
26. If any check fails, the week is not complete.
27. If any check fails, do not proceed to the next week.
28. All fixes must be made inside the project root.
29. All validation must be run from the project root.
30. The agent must report:
- files changed
- files added
- files deleted
- confirmation that no files outside project root were touched
- confirmation that no system/Windows files were touched
- confirmation that nothing was pushed to GitHub
- confirmation that no unnecessary files remain
31. Do not edit the global OpenCode config (<USER_HOME>\.config\opencode\). It is user-managed prerequisite territory (P0).
32. Skills and agents are process aids. They never override this contract. The gate is the law.
33. Do not weaken a contract test or parser to make output pass. Fix the emitter, not the checker.
34. Tracked files must not contain machine-specific absolute paths. Use the path tokens defined in §0.1. Literal machine paths live only in the session prompt and the global OpenCode config.
35. Do not emit executable commands containing unresolved <placeholders>. Resolve paths mechanically (environment variables, wildcard resolution, Read-Host) or keep commands relative to the verified working directory.
```

#### 0.1 Path Token Convention (portability contract)
Tracked documents and specs use these tokens instead of literal machine paths:

| Token | Meaning | Where the literal value lives |
|---|---|---|
| `<PROJECT_ROOT>` | The repo working directory | Session prompt (pasted, not committed); verified at runtime via `git rev-parse --show-toplevel` |
| `<USER_HOME>` | The user profile directory | `$HOME` in PowerShell resolves it automatically |
| `<SKILLS_SOURCE>` | Directory registered in the OpenCode `skills` array | Global `opencode.json` (untracked) |

**Rules:**
- All command blocks in this document are either relative to the verified project root or resolve paths via `$HOME` / `Read-Host`. No manual placeholder substitution is ever required to execute them.
- OS-location constants in Safety Rule 3 (`C:\Windows`, `C:\Program Files`, …) are universal constants, not machine-specific paths. They are exempt from the portability check by design.
- The portability gate (§3) flags drive-letter paths in both `\` and `/` forms. PASS means: no machine-specific user paths (project root, user profile, custom drives). OS constants are reviewed and accepted.

---

# 1. Weekly Start Reminder
At the beginning of every week, the agent must display and follow this reminder.

```text
START-OF-WEEK REMINDER
1. Work only inside the project root (<PROJECT_ROOT>, verified at runtime).
2. Do not modify system files.
3. Do not modify Windows files.
4. Do not delete or edit OS-managed locations or the global OpenCode config.
5. Do not push to GitHub.
6. Do not create remote branches, pull requests, releases, or uploaded artifacts.
7. Do not add unnecessary files.
8. Every new file requires a written engineering justification (FAR).
9. Run state-read commands before editing.
10. End-of-week full gate is mandatory.
11. If any gate fails, do not proceed.
```

Required state-read commands. Prerequisite: PowerShell is open at the project root (the folder containing `package.json`):
```powershell
git rev-parse --show-toplevel   # must equal the project root
Get-Location
git status --short
git diff --name-status
git ls-files --others --exclude-standard
```

Service preconditions (verify before any gate run; the intentional bogus-model run is the only exception):
```powershell
ollama list                     # qwen2.5:7b must be present
# Neo4j must be reachable with the credentials configured for scripts/kg/seed.py
```

The agent must confirm:
```text
CURRENT DIRECTORY IS PROJECT ROOT: YES/NO
FILES OUTSIDE PROJECT ROOT TOUCHED: NONE
SYSTEM/WINDOWS FILES TOUCHED: NONE
GITHUB PUSH PERFORMED: NONE
UNNECESSARY FILES PRESENT: NONE / LIST THEM
NEO4J REACHABLE / OLLAMA MODEL PRESENT: YES/NO
```
If any answer is unsafe, stop.

---

# 2. File Addition and Modification Policy
The agent must not create files casually.
Before any new file (agent `.md` files, copied skill folders, fixtures, mapping files, `.gitattributes`), the agent must produce this block:

```text
FILE ADDITION REQUEST (FAR)
Path:
Purpose:
Why existing files are insufficient:
Expected lifetime:
Cleanup plan:
Risk introduced:
Is this required for the current week objective? YES/NO
Can this be avoided by editing an existing file? YES/NO
```

If the answer to "Can this be avoided?" is `YES`, the agent must not create the new file.

Examples of unacceptable file creation:
- random audit logs in the project root
- duplicate helper scripts with no clear ownership
- markdown notes that do not support an active rule or test
- backup files such as `file.bak`, `file.old`, `file.copy`
- temporary JSON dumps left after debugging
- new test fixtures without a failing-test justification
- new config files without a documented consumer

Acceptable file creation examples (still requiring a written FAR):
- a test fixture required to prove a negative structural case
- a script required by an approved CI/local gate
- a retriever module required by the GraphRAG implementation
- a mapping file required to make concept retrieval deterministic
- an ingestion script required to populate Neo4j chunks
- approved project-scoped agent definitions under `.opencode/agents/` (P0.3)

Even acceptable files must be justified before creation.

---

# 3. Mandatory End-of-Week Gate (PowerShell, pnpm)
At the end of every week, the agent must run the full gate. No week may be marked complete until this gate passes.

```text
END-OF-WEEK GATE IS MANDATORY.
The agent must run all required tests and checks.
Absolutely nothing may be placed in GitHub.
All changes must remain inside the project root.
No system files or Windows files may be modified.
No unnecessary files may be added or left behind.
If any check fails, the week is not complete.
```

Run from project root:
*(Note: pnpm forwards arguments after the script name; if your pnpm version requires it, insert `--` before `--repo`)*

```powershell
# Prerequisite: PowerShell at project root; Neo4j up; qwen2.5:7b pulled.
git rev-parse --show-toplevel
Get-Location
git status --short
git diff --name-status
git ls-files --others --exclude-standard

# Portability: drive-letter paths in either slash form, across all tracked doc/code surfaces.
# No output = PASS (git grep exits 1 when nothing matches). Any output must be reviewed:
# OS constants from Safety Rule 3 are accepted; machine-specific user paths are FAIL.
git grep -nE '[A-Za-z]:[\/]' -- lib scripts docs specs .opencode AGENTS.md roadmap.md public/knowledge/specs.json reposcope.config.json .gitignore

# Dependencies, Types, Tests, and Lint
pnpm install
pnpm typecheck
pnpm test
pnpm lint                      # errors blocking; warnings counted and reported

# Knowledge rebuild & Neo4j seed
python scripts/build_knowledge.py
python scripts/kg/seed.py

# Spec parity gates
pnpm check:spec-parity --repo __tests__/broken-dbt --profile dataops
pnpm check:spec-parity --repo __tests__/fixed-dbt --profile dataops

# Structural AST positive & negative cases
pnpm reposcope --repo __tests__/broken-dbt --profile dataops
pnpm reposcope --repo __tests__/fixed-dbt --profile dataops

# Semantic webapp live-fire
$env:REPOSCOPE_DEBUG="1"
pnpm reposcope --repo . --profile webapp

# Semantic fail-open verification
$env:REPOSCOPE_MODEL="this-model-does-not-exist"
pnpm reposcope --repo . --profile webapp
Remove-Item Env:REPOSCOPE_MODEL -ErrorAction SilentlyContinue
Remove-Item Env:REPOSCOPE_DEBUG -ErrorAction SilentlyContinue

# Final project build
pnpm build
```

The agent must then produce this report:
```text
WEEK END REPORT
Project root verified: YES/NO
All changes inside project root: YES/NO
Files outside project root touched: NONE / LIST
System files touched: NONE
Windows files touched: NONE
GitHub push / remote branch / PR / release / uploaded artifact: NONE
Files changed:
- ...
Files added:
- path: justification:
Files deleted:
- path: justification:
Untracked files remaining:
- NONE / LIST (each justified)
Temporary files remaining:
- NONE / LIST
Machine-specific absolute paths in tracked files:
- NONE / LIST
Command results:
- git rev-parse --show-toplevel: PASS/FAIL
- git status --short: REVIEWED
- git diff --name-status: REVIEWED
- git ls-files --others --exclude-standard: REVIEWED
- Portability check (git grep for absolute paths): PASS/FAIL
- pnpm typecheck: PASS/FAIL
- pnpm test: PASS/FAIL
- pnpm lint: PASS/FAIL, warnings counted: N
- python scripts/build_knowledge.py: PASS/FAIL
- python scripts/kg/seed.py: PASS/FAIL
- pnpm check:spec-parity broken-dbt: PASS/FAIL
- pnpm check:spec-parity fixed-dbt: PASS/FAIL
- pnpm reposcope broken-dbt: PASS/FAIL
- pnpm reposcope fixed-dbt: PASS/FAIL
- REPOSCOPE_DEBUG webapp semantic: PASS/FAIL
- bogus model fail-open: PASS/FAIL
- pnpm build: PASS/FAIL
MUST_EMIT_FINDINGS unregistered-fixture warnings: NONE
Stray root-level keys in package.json: NONE
Grounding duplication check:
- PASS/FAIL
Semantic fabrication check:
- PASS/FAIL
Spec parity check:
- PASS/FAIL
Overall week status:
- GREEN / RED
If RED:
- blocking failures:
- proposed minimal fix:
- files required for fix:
- whether new files are required: YES/NO
```

The week is complete only if:
```text
Overall week status: GREEN
Files outside project root touched: NONE
System files touched: NONE
Windows files touched: NONE
GitHub push performed: NONE
Unnecessary files remaining: NONE
```

---

# 4. Pre-Week Blockers (Current Observed State)
Resolve in order at the start of Week 1 before giving broader work to the agent.

### 4.1 `package.json` — one root object, no stray keys
The duplicate-root merge left a stray root-level `"test": "jest --passWithNoTests"` key and removed the trailing newline. Remove the root-level key (the real one lives in `scripts`), restore the final newline, validate:
```powershell
node -e "JSON.parse(require('fs').readFileSync('package.json','utf8')); console.log('package.json OK')"
```
Expected output:
```text
package.json OK
```

### 4.2 `check:spec-parity` stays arg-driven
Required value in `package.json`:
```json
"check:spec-parity": "tsx scripts/check-spec-parity.ts"
```
Hardcoding `--repo . --profile dataops` audits RepoScope itself instead of the fixtures and destroys the broken/fixed parity contract. Bare invocation exiting 1 with `--repo is required` is correct graceful failure. The gate supplies fixtures.

### 4.3 Repair the stdout contract (TDD — fix emitter, not parser)
`parseCliFindings` currently slices first `{` to last `}` to strip package-manager banners; `runCliJson` uses `shell: true` (DEP0190: args concatenated, not escaped).
Procedure:
1. **RED:** Add a contract test asserting `parseCliFindings` throws on banner-polluted stdout. Watch it fail against the slicing code.
2. **GREEN:** Revert to strict `JSON.parse(trimmed)`. Test passes.
3. **Fix the source:** Spawn the CLI without a package manager and without a shell, so no banner exists and spaced paths are safe:
```ts
const result = spawnSync(
  process.execPath,
  ["--import", "tsx", "scripts/reposcope-audit.ts", "--repo", repoPath, ...profileArgs, "--json"],
  { cwd: projectRoot, encoding: "utf8", shell: false, maxBuffer: 20 * 1024 * 1024 },
);
```
Verify `--import tsx` against your installed `tsx` version's documentation. Logs stay on stderr; stdout is pure JSON. Re-run both fixture parity gates.

### 4.4 `MUST_EMIT_FINDINGS` cleanup
`broken-webapp` and `broken-iiot` are listed but unregistered; the contract warns and skips. Remove both entries now. Re-add each entry in the same change that registers its fixture: `broken-iiot` and `broken-webapp` in Week 4, `broken-plc` in Week 7. Fix the unused `eslint-disable` at `spec-parity.test.ts:241` via `--fix`. Investigate the 2 skipped tests: implement or document why they skip.

### 4.5 Suppressed emitters
`dataops-004`/`dataops-006` suppression is correct, but ~120 lines of commented-out code remain. Git history preserves them; delete the commented blocks, keep the short SUPPRESSED note and the `never` type. Fix comment indentation drift in `lib/types.ts`.

### 4.6 Untracked files — justify or relocate
- `AGENTS.md`: justify as agent instruction source (FAR), link the operating contract, or fold into `docs/agent/`.
- `specs/`: Spec Kit feature artifacts; permanent; justify.
- `roadmap.md` vs `docs/V3-ROADMAP.md`: pick ONE canonical location (`roadmap.md` at root is the canonical path used by the gate pathspec); delete the duplicate with justification.
- `roadmap.docx`: binary duplicate; move outside the repo (user action) or justify. Default: remove from repo root.
- `next-env.d.ts`: Next-generated; review the diff; never hand-edit; commit with the week's changes or restore.

### 4.7 Optional hygiene
`.gitattributes` with `* text=auto eol=lf` requires a FAR.

### 4.8 Path-token hygiene
Replace any literal machine paths inside tracked `specs/` artifacts, `AGENTS.md`, and the canonical roadmap with the §0.1 tokens. The literal project root is supplied to the agent via the session prompt only.

---

# 5. Expanded AI Agent Operating Contract
Use this as the persistent operating contract. If you want to store it as a file, it must pass the File Addition Policy first.
Preferred path if approved: `docs/agent/AGENT-OPERATING-CONTRACT.md`.

```text
FILE ADDITION REQUEST
Path: docs/agent/AGENT-OPERATING-CONTRACT.md
Purpose: Persist safety, local-only, no-GitHub, no-system-file, no-unnecessary-file rules.
Why existing files are insufficient: README/roadmap mix product docs with execution contracts.
Expected lifetime: Permanent while AI agents participate in development.
Cleanup plan: If removed, rules migrate to another approved instruction source.
Risk: Documentation drift; mitigated by linking from AGENTS.md and the weekly plan.
Required for current week objective? YES.
Avoidable by editing an existing file? Possibly (AGENTS.md); dedicated file is clearer.
```

If not approved, paste the contract into every session:
```text
You are working on RepoScope.
RepoScope is a layered knowledge-grounded audit orchestrator:
- Layer 1: deterministic repository checks.
- Layer 2: SQL AST structural analysis.
- Layer 3: semantic LLM evaluation (local Ollama qwen2.5:7b, format: "json").
- Layer 4: Neo4j citation grounding.
Use Spec Kit for process discipline (installed, OpenCode integration).
Use codebase-memory-mcp for repository context, impact analysis, and docs-to-code navigation only.
Non-negotiable rules:
1-9.   Safety Contract rules 1-35 apply in full.
10.    Every emitted finding ruleId must exist in public/knowledge/specs.json.
11.    Draft rules must not emit findings.
12.    Semantic findings must not be fabricated when the LLM is unavailable.
13.    Grounding appears exactly once per finding.
14.    No machine-specific absolute paths in tracked files (§0.1 tokens).
15.    Do not claim multi-agent, repo AST graph ingestion, lineage, or PLC register modeling unless implemented and tested.
16.    Before broad edits, inspect architecture and change impact via codebase-memory-mcp.
17.    After each meaningful change, run the relevant local gate.
18.    At week end, run the full gate (§3).
19.    If any gate fails, stop and fix within the same week.
20.    Use Spec Kit converge/bug-test before declaring a task complete.
21.    No automatic global installs.
22.    No automatic OS environment changes.
23.    No temporary files in the project root.
24.    No backup files unless explicitly approved.
25.    No unjustified deletions.
26.    Machine-specific config stays in the user-managed GLOBAL OpenCode config, never in tracked project files.
27.    The fcc proxy and free-tier models are dev-assist only. The audit semantic path uses local Ollama exclusively. Never send secrets, keys, or book-derived corpus text through external proxies.
```

---

# 6. Skill, Agent, and Component Roles

### 6.1 Process tools, skills, agents
| Tool | Kind | Invoke in OpenCode | Use for | Never for |
|---|---|---|---|---|
| Spec Kit | process | `/speckit-*` | specs, plans, tasks, bug workflows, convergence | replacing the audit engine |
| codebase-memory-mcp | MCP | MCP tools | repo context, symbol search, tracing, impact | replacing the Neo4j audit graph |
| test-driven-development | skill | skill tool, id `test-driven-development` | RED-GREEN on emitter/parser changes | code before failing tests |
| systematic-debugging | skill | id `systematic-debugging` | root-cause analysis | guess-and-patch |
| verification-before-completion | skill | id `verification-before-completion` | real gate runs before "done" | claimed success |
| Minimal Change Engineer | agent | `@minimal-change-engineer` | minimum-viable diffs | scope creep |
| Code Reviewer | agent | `@code-reviewer` | local diff review | PRs (forbidden) |
| Reality Checker | agent | `@reality-checker` | evidence-based GREEN/RED certification | approving without gate output |
| AI-Generated Code Security Auditor | agent | `@ai-generated-code-security-auditor` (verify slug) | shell/spawn, injection, timeout, header, secret hygiene | offensive use |

Skill IDs are path-derived and case-sensitive; each skill is a directory containing `SKILL.md`. Do NOT install superpowers' planning skills (`writing-plans`, `executing-plans`, `subagent-driven-development`): Spec Kit is the process engine; two engines conflict.

### 6.2 Engine components (do not conflate)
| Component | Use for | Not for |
|---|---|---|
| YAML specs (`docs/specs/*.yaml`) | canonical rule contract | free-form documentation |
| Neo4j / `graph.json` | audit grounding; GraphRAG retrieval from Week 3 | general code navigation |
| Ollama semantic runner | ambiguous architectural judgment (local `qwen2.5:7b`) | deterministic violations proven by AST |

`codebase-memory-mcp` gives the coding agent repository context. RepoScope's Neo4j graph gives the audit engine rule/concept/book/chunk grounding. Installation of all tools is a user-approved prerequisite (P0); the agent never runs global installers.

---

# 7. Prerequisite Task P0 — User-Executed Tooling (outside root, explicitly approved)
The agent must NOT execute P0. You run it once, verify P0.4, then hand off Week 1. All commands below resolve paths mechanically; no placeholder substitution is required.

### P0.1 Global OpenCode config
User edits `<USER_HOME>\.config\opencode\opencode.json` (in PowerShell: `$HOME\.config\opencode\opencode.json`). Documented keys: `providers`, `settings`, plain `skills` array, `mcp.servers` with `disabled`; gateway alias pattern for slash-containing model IDs:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "model": "fcc/nemotron-3-ultra",
  "skills": ["<SKILLS_SOURCE>"],
  "mcp": {
    "servers": {
      "codebase-memory": {
        "type": "local",
        "command": ["<CODEBASE_MEMORY_MCP_EXE>"],
        "disabled": false
      }
    }
  },
  "providers": {
    "fcc": {
      "package": "aisdk:@ai-sdk/anthropic",
      "settings": {
        "baseURL": "http://127.0.0.1:9999/v1",
        "apiKey": "fcc-local"
      },
      "models": {
        "nemotron-3-ultra": {
          "modelID": "nvidia_nim/nvidia/nemotron-3-ultra-550b-a55b",
          "name": "NVIDIA Nemotron 3 Ultra"
        },
        "nemotron-3.5-lightning": {
          "modelID": "nvidia_nim/nvidia/nemotron-3.5-lightning-30b-a3b",
          "name": "NVIDIA Nemotron 3.5 Lightning"
        },
        "glm-5.3-flash": {
          "modelID": "nvidia_nim/z-ai/glm-5.3-flash",
          "name": "Z.AI GLM 5.3 Flash"
        }
      }
    }
  }
}
```
Substitute `<SKILLS_SOURCE>` and `<CODEBASE_MEMORY_MCP_EXE>` with your real local paths when editing this global file. It is machine-specific, global, and never committed.
- `aisdk:@ai-sdk/anthropic` is not in the current docs' package list. If it initializes cleanly, keep it (minimal change). If the provider fails, switch `package` to the documented native runtime matching your proxy's wire format: `@opencode/ai/providers/anthropic-compatible` or `@opencode/ai/providers/openai-compatible`.
- Add a `plugins` entry (plural) only for the full superpowers plugin route (P0.2 Option B); validate against the schema your installation ships.

### P0.2 Superpowers — three skills only
**Option A (recommended, no installer). Source verify-first, with fallback:**
```powershell
$src = "$HOME\.config\opencode\node_modules\superpowers\skills"
if (-not (Test-Path $src)) {
    git clone https://github.com/obra/superpowers.git "$HOME\Downloads\superpowers"
    $src = "$HOME\Downloads\superpowers\skills"
}
Get-ChildItem $src   # MUST show the three skill folders before continuing
$SkillsSource = Read-Host "Enter your registered skills source directory (from opencode.json skills array)"
New-Item -ItemType Directory -Force $SkillsSource | Out-Null
foreach ($s in "test-driven-development","systematic-debugging","verification-before-completion") {
    if (Test-Path "$src\$s") {
        Copy-Item -Recurse -Force "$src\$s" "$SkillsSource\$s"
        "OK      $s"
    } else { "MISSING $s in $src" }
}
Get-ChildItem $SkillsSource -Recurse -Filter SKILL.md | Select-Object FullName
```
Expected: three `OK` lines, three `SKILL.md` paths. Because the skills array already points at this source, no config edit or plugin entry is needed.

**Option B (full plugin, only for auto-triggering):**
Follow superpowers' own OpenCode guide at `https://raw.githubusercontent.com/obra/superpowers/refs/heads/main/.opencode/INSTALL.md`. Session telemetry opt-out: `$env:SUPERPOWERS_DISABLE_TELEMETRY="true"`. Do not use the unverified `npm install --prefix` workaround as the install method.

### P0.3 Agency Agents — four agents, project-scoped
**Option A (recommended, pure PowerShell). Run from the project root:**
```powershell
$clone = "$HOME\Downloads\agency-agents"
if (-not (Test-Path $clone)) {
    git clone https://github.com/msitarzewski/agency-agents.git $clone
}
$dest = ".opencode\agents"
New-Item -ItemType Directory -Force $dest | Out-Null
$targets = @(
    @{ Name="reality-checker";                    Dir="$clone\testing";     Pattern="*reality-checker*.md" },
    @{ Name="code-reviewer";                      Dir="$clone\engineering"; Pattern="*code-reviewer*.md" },
    @{ Name="minimal-change-engineer";            Dir="$clone\engineering"; Pattern="*minimal-change*.md" },
    @{ Name="ai-generated-code-security-auditor"; Dir="$clone\security";    Pattern="*ai-generated-code*.md" }
)
foreach ($t in $targets) {
    $file = Get-ChildItem $t.Dir -Filter $t.Pattern | Select-Object -First 1
    if ($file) {
        Copy-Item $file.FullName (Join-Path $dest "$($t.Name).md")
        "OK      $($t.Name)  <-  $($file.Name)"
    } else { "MISSING $($t.Name)  (pattern $($t.Pattern) in $($t.Dir))" }
}
Get-ChildItem $dest
```
Expected: four `OK` lines, four `.md` files. One FAR covers the four files (§2 template).

**Option B (Git Bash installer):**
`install.sh` is bash. First confirm `.tmp/` is ignored (`git check-ignore .tmp/team.txt` must return the path); if not, stop and use Option A. Write the four display names one per line into `.tmp/team.txt`, then from project root:
```powershell
& "$env:ProgramFiles\Git\bin\bash.exe" "$HOME/Downloads/agency-agents/scripts/install.sh" --tool opencode --agents-file .tmp/team.txt
Remove-Item .tmp/team.txt
```

### P0.4 Verification
Restart OpenCode. Confirm: the skill tool lists the three skill IDs; `@reality-checker` responds; the codebase-memory MCP server shows connected; `/models` shows the fcc models. Report the four agent files added inside root with their FAR; nothing else touched.

### P0.5 Privacy boundary
The fcc proxy forwards to free-tier endpoints that may log or train on input text. Dev-assist only. The audit semantic layer stays on local Ollama. No secrets, API keys, or book-derived corpus content through external proxies.

---

# Week-by-Week Plan

## Week 1 --- Close the MVP Contract
Start this week by displaying the Weekly Start Reminder.

### Goal
Make the existing engine trustworthy, test-green, and externally runnable.

### Agent process with Spec Kit
Spec Kit is a process tool. The agent must not install it automatically.
If already installed and approved, use the bug workflow for the immediate `package.json` failure:
```text
/speckit-bug-assess "package.json contains two root JSON objects, causing EJSONPARSE for all npm scripts" slug=package-json-root
/speckit-bug-fix slug=package-json-root
/speckit-bug-test slug=package-json-root
```
If Spec Kit is not installed, the agent must stop and report:
```text
Spec Kit is required for this workflow but is not installed.
I will not install global tooling automatically.
Please approve installation as a separate prerequisite task.
```

### Agent process with codebase-memory-mcp
codebase-memory-mcp is also a user-approved prerequisite.
If already installed, index the repository:
```bash
codebase-memory-mcp cli index_repository --repo-path "<PROJECT_ROOT>"
codebase-memory-mcp cli list_projects --format json
```
Use the returned project name in later commands.
Inspect relevant areas before editing:
```bash
codebase-memory-mcp cli get_architecture --project <project-name>
codebase-memory-mcp cli search_graph --project <project-name> --name-pattern "auditDataOpsRepository|generateAllFindings|runSemanticChecks|renderGrounding"
codebase-memory-mcp cli detect_changes --project <project-name>
```
If codebase-memory-mcp is not installed, the agent must stop and report it. It must not run the PowerShell installer automatically because that modifies locations outside the project root.

### Engineering tasks
1. Fix `package.json` (§4.1).
2. Validate `package.json`.
3. Ensure `scripts/check-spec-parity.ts` lives under `scripts/`, not inside Jest test roots (§4.2).
4. Fix rule-ID parity:
| TypeScript emits | Likely canonical spec ID | Required action |
|---|---|---|
| `dataops-atwal-003` | `dataops-env-003` | Rename emitter to `dataops-env-003`, or add a properly grounded active rule with the exact emitted ID. |
| `dataops-kleppmann-002` | `dataops-stream-001` | Either promote `dataops-stream-001` to active with a valid check and rename emitter, or suppress the legacy emitter. |
| `dataops-kleppmann-003` | `dataops-migrate-001` | Either promote `dataops-migrate-001` to active with a valid check and rename emitter, or suppress the legacy emitter. |
| `dataops-004` / `dataops-006` | suppressed (`never`) | Keep suppressed; short note; delete commented legacy code (§4.5). |
Rules:
- Do not whitelist unknown IDs in the contract test.
- Do not fake grounding.
- If a legacy TypeScript emitter cannot yet be represented as an active YAML rule, suppress the emitter rather than fake the contract.
- Do not add new files unless justified.
- Do not delete existing files unless justified.
5. Repair stdout contract and spawn runner (§4.3).
6. Clean up unregistered `MUST_EMIT_FINDINGS` entries (§4.4).
7. Review untracked files and path tokens (§4.6–4.8).
8. Rebuild knowledge:
```powershell
python scripts/build_knowledge.py
```
9. Reseed Neo4j:
```powershell
python scripts/kg/seed.py
```
10. Run the local gate:
```powershell
pnpm typecheck
pnpm test
pnpm lint
pnpm check:spec-parity --repo __tests__/broken-dbt --profile dataops
pnpm check:spec-parity --repo __tests__/fixed-dbt --profile dataops
pnpm reposcope --repo __tests__/broken-dbt --profile dataops
pnpm reposcope --repo __tests__/fixed-dbt --profile dataops
$env:REPOSCOPE_DEBUG="1"
pnpm reposcope --repo . --profile webapp
$env:REPOSCOPE_MODEL="this-model-does-not-exist"
pnpm reposcope --repo . --profile webapp
Remove-Item Env:REPOSCOPE_MODEL -ErrorAction SilentlyContinue
Remove-Item Env:REPOSCOPE_DEBUG -ErrorAction SilentlyContinue
```

### Week 1 exit criteria
- `package.json` parses cleanly with one root object, no stray keys, trailing newline.
- `pnpm typecheck` passes.
- `pnpm test` passes.
- `pnpm lint` has zero errors.
- `python scripts/build_knowledge.py` reports zero validation warnings.
- `python scripts/kg/seed.py` succeeds.
- `pnpm check:spec-parity` passes for broken and fixed fixtures.
- `broken-dbt` emits `dataops-dim-ast-001` and names `customer_id`.
- `fixed-dbt` does not emit a natural-key violation.
- Webapp semantic layer either produces real reasoning or debug output proves the rule was evaluated.
- Bogus model produces no fabricated semantic finding.
- Grounding appears once, not twice.
- Stdout is pure JSON (no regex slicing); no `shell:true` in the parity runner.
- Zero `MUST_EMIT_FINDINGS` unregistered-fixture warnings.
- No tracked file contains a hardcoded machine-specific absolute path.
- No files were changed outside the project root.
- No system or Windows files were touched.
- Nothing was pushed to GitHub.
- No unnecessary files remain.

### Mandatory end-of-week statement for Week 1
```text
At the end of Week 1, all required tests and checks must be completed.
Absolutely nothing may be placed in GitHub.
All changes must remain inside the project root.
No system files or Windows files may be modified.
No unnecessary files may be added or left behind.
If any check fails, Week 1 is not complete and Week 2 must not begin.
```
Run the full Mandatory End-of-Week Gate and paste the Week End Report.

---

## Week 2 --- Define the GraphRAG Retrieval Contract
Start this week by displaying the Weekly Start Reminder.

### Goal
Turn "Neo4j citation grounding" into a real retrieval plan before coding. This week is specification and corpus mapping, not big implementation.

### Spec Kit workflow
If Spec Kit is already installed and approved:
```text
/speckit-specify
Add GraphRAG-style retrieval over RepoScope's curated engineering Markdown corpus. The semantic runner must retrieve relevant concept chunks before prompting the LLM. Retrieval must be grounded in Rule, Concept, Book, Profile, Domain, Document, and Chunk nodes. Retrieval failure must fail open to the existing rule-reference grounding. No copyrighted full-book text may be stored.
```
Plan:
```text
/speckit-plan
Use existing docs/notes and docs/specs as the curated corpus. Create a mapping file from books/concepts to Markdown headings. Add scripts/kg/ingest_markdown.py. Add lib/semantic/retriever.ts. Inject retrieved chunks into the semantic prompt. Add tests for grounded retrieval, missing retrieval, and fail-open behavior.
```
Tasks:
```text
/speckit-tasks
```
If Spec Kit is not installed, do not install it automatically. Report the missing prerequisite.

### codebase-memory-mcp workflow
If installed:
```bash
codebase-memory-mcp cli get_architecture --project <project-name>
codebase-memory-mcp cli search_graph --project <project-name> --name-pattern "dataops|iiot|webapp|concept|book|rule"
codebase-memory-mcp cli check_index_coverage --help
```
Check coverage for planned ingestion paths:
```text
docs/notes/dataops
docs/notes/iiot
docs/notes/webapp
docs/specs
lib/semantic/runner.ts
scripts/kg/seed.py
```
Trace semantic runner callers:
```bash
codebase-memory-mcp cli trace_path --project <project-name> --function-name runSemanticChecks --direction both
```

### Engineering tasks
1. Create or update a mapping file only if justified (FAR).
Preferred path: `docs/notes/_mapping.yaml` or `docs/knowledge/_mapping.yaml`.
The mapping must be explicit. No fuzzy guessing.
Example shape:
```yaml
books:
  "The Data Warehouse Toolkit":
    id: data-warehouse-toolkit
    concepts:
      surrogate-keys:
        files:
          - docs/notes/dataops/the-data-warehouse-toolkit.md
        headings:
          - "Surrogate Keys"
          - "Natural Keys vs Surrogate Keys"
  "Designing Data-Intensive Applications":
    id: designing-data-intensive-applications
    concepts:
      schema-evolution:
        files:
          - docs/notes/dataops/designing-data-intensive-applications.md
        headings:
          - "Schema Evolution"
          - "Forward and Backward Compatibility"
```

2. Define the Neo4j retrieval schema on paper first.
Labels:
```text
Rule
Concept
Book
Profile
Domain
Document
Chunk
```
Relationships:
```text
(:Rule)-[:GROUNDED_IN]->(:Concept)
(:Concept)-[:DESCRIBED_IN]->(:Book)
(:Rule)-[:APPLIES_TO]->(:Profile)
(:Document)-[:HAS_CHUNK]->(:Chunk)
(:Chunk)-[:MENTIONS]->(:Concept)
(:Chunk)-[:FROM_BOOK]->(:Book)
(:Chunk)-[:BELONGS_TO_PROFILE]->(:Profile)
(:Rule)-[:CITES_CHUNK]->(:Chunk)
```

3. Write an ADR only if an ADR process already exists or the file is justified. Do not create random markdown files just to document thought.

### Week 2 exit criteria
- Spec Kit specification, plan, and tasks exist if Spec Kit is approved and installed.
- Mapping file covers all active rules that have semantic or grounding expectations.
- codebase-memory-mcp index is fresh if the tool is installed.
- No ingestion code is merged until the mapping is reviewed.
- The agent can point to exact files/headings for each concept.
- README/docs wording still says "Neo4j-backed citation grounding," not "GraphRAG retrieval," until Week 3 is complete.
- No files were changed outside the project root.
- No system or Windows files were touched.
- Nothing was pushed to GitHub.
- No unnecessary files remain.

### Mandatory end-of-week statement for Week 2
```text
At the end of Week 2, all required tests and checks must be completed.
Absolutely nothing may be placed in GitHub.
All changes must remain inside the project root.
No system files or Windows files may be modified.
No unnecessary files may be added or left behind.
If any check fails, Week 2 is not complete and Week 3 must not begin.
```
Run the full Mandatory End-of-Week Gate and paste the Week End Report.

---

## Week 3 --- Implement Markdown Ingestion and Retriever
Start this week by displaying the Weekly Start Reminder.

### Goal
Make retrieval real.

### Spec Kit workflow
If approved and installed:
```text
/speckit-implement
```
Then:
```text
/speckit-converge
```
If convergence reports unresolved issues, iterate until it reports converged.

### codebase-memory-mcp workflow
If installed:
```bash
codebase-memory-mcp cli search_graph --project <project-name> --name-pattern "ingest|seed|runner|retriever|ground"
codebase-memory-mcp cli trace_path --project <project-name> --function-name runSemanticChecks --direction inbound
codebase-memory-mcp cli detect_changes --project <project-name>
```
Use codebase-memory-mcp to verify that the new retriever is actually wired into the semantic runner, not orphaned.

### Engineering tasks
1. Create `scripts/kg/ingest_markdown.py` (FAR):
- Walk approved Markdown directories.
- Parse headings.
- Split into chunks.
- Create `Document` and `Chunk` nodes.
- Link chunks to `Concept`, `Book`, `Profile`, and `Domain`.
- Link rules to chunks through rule references.
- Refuse to ingest full copyrighted book text.
- Emit a deterministic manifest of ingested chunks.
- Do not write temporary artifacts into the project root.

2. Create `lib/semantic/retriever.ts` (FAR):
```ts
export interface RetrievedChunk {
  readonly chunkId: string;
  readonly text: string;
  readonly book?: string;
  readonly concept?: string;
  readonly profile?: string;
  readonly domain?: string;
  readonly score?: number;
}
export async function retrieveChunksForRule(
  ruleId: string,
  options?: {
    readonly profile?: string;
    readonly domain?: string;
    readonly limit?: number;
    readonly maxChars?: number;
  },
): Promise<ReadonlyArray<RetrievedChunk>>;
```

3. Modify semantic prompt assembly in `lib/semantic/runner.ts`:
```text
Rule:
...
Evaluation criteria:
...
Retrieved engineering knowledge:
...
File:
...
Content:
...
Return JSON only:
{"passed": true|false, "score": 0.0-1.0, "missing": ["..."], "reasoning": "..."}
```

4. Add finding metadata:
```ts
metadata: {
  layer: "semantic",
  retrieval: {
    chunkIds: [...],
    books: [...],
    concepts: [...],
  },
}
```

5. Add tests only where they prove required behavior:
- Active rule with known concept retrieves at least one chunk.
- Rule with no chunk falls back to rule references.
- Neo4j unavailable fails open.
- Retrieved chunk text is truncated to budget.
- No copyrighted full-book block is stored.

### Verification
```powershell
pnpm typecheck
pnpm test
pnpm lint
python scripts/build_knowledge.py
python scripts/kg/seed.py
python scripts/kg/ingest_markdown.py
$env:REPOSCOPE_DEBUG="1"
pnpm reposcope --repo . --profile webapp 2>&1 | Select-String -Pattern "retrieved|chunk|grounding|webapp-csp-sem-001"
Remove-Item Env:REPOSCOPE_DEBUG -ErrorAction SilentlyContinue
```

Neo4j acceptance query:
```cypher
MATCH (r:Rule {id: "webapp-csp-sem-001"})-[:CITES_CHUNK]->(c:Chunk)
RETURN c.id, c.heading
LIMIT 10
```
Expected: rows returned.

### Week 3 exit criteria
- `scripts/kg/ingest_markdown.py` runs deterministically.
- Chunk nodes exist in Neo4j.
- Rule-to-chunk links exist for active grounded rules.
- Semantic runner retrieves chunks before LLM call.
- Debug output shows retrieved chunk IDs or explicit fallback.
- Retrieval failure does not crash audit.
- Tests prove fail-open behavior.
- No copyrighted full-book text is stored.
- No files were changed outside the project root.
- No system or Windows files were touched.
- Nothing was pushed to GitHub.
- No unnecessary files remain.
- You can now honestly say:
```text
RepoScope uses GraphRAG-style retrieval over curated engineering Markdown.
```
Not before this.

### Mandatory end-of-week statement for Week 3
```text
At the end of Week 3, all required tests and checks must be completed.
Absolutely nothing may be placed in GitHub.
All changes must remain inside the project root.
No system files or Windows files may be modified.
No unnecessary files may be added or left behind.
If any check fails, Week 3 is not complete and Week 4 must not begin.
```
Run the full Mandatory End-of-Week Gate and paste the Week End Report.

---

## Week 4 --- Harden the Semantic Layer
Start this week by displaying the Weekly Start Reminder.

### Goal
Make Layer 3 trustworthy under cost, latency, cache, model failure, and duplicate-work conditions.

### Spec Kit workflow
If approved and installed:
```text
/speckit-specify
Harden RepoScope semantic evaluation with deterministic budgeting, caching, timeout handling, retry policy, structural deferral, preflight confirmation, and live-fire fixtures for webapp, dataops, and iiot profiles.
```
Then:
```text
/speckit-plan
/speckit-tasks
/speckit-implement
/speckit-converge
```

### codebase-memory-mcp workflow
If installed:
```bash
codebase-memory-mcp cli search_graph --project <project-name> --name-pattern "semantic|ollama|preflight|cache|threshold|timeout"
codebase-memory-mcp cli trace_path --project <project-name> --function-name runSemanticChecks --direction both
codebase-memory-mcp cli get_architecture --project <project-name> --aspect dependencies
```
Use codebase-memory-mcp to confirm that cache, runner, and Ollama client boundaries are not tangled.

### Engineering tasks
1. Enforce budget controls:
- `maxChecks`
- `max_input_chars`
- timeout
- retry policy
- cache
- temperature zero or deterministic decoding where supported
2. Cache key must include:
```text
ruleId
file path
file content hash
prompt hash
model tag
threshold
retrieval chunk IDs
```
If retrieval chunks change, cache must miss.
3. Preserve deferral:
```text
[semantic-runner] skip dataops-dim-sem-001 on ...: structural AST already confirmed the issue
```
4. Preserve fail-open:
```text
[semantic-runner] skip webapp-csp-sem-001 on ...: LLM failed: ...
```
No semantic finding may be emitted when the LLM failed.
5. Add live-fire fixtures only if required to prove behavior (each with a FAR and registered in `MUST_EMIT_FINDINGS` in the same change):
- `__tests__/ambiguous-dbt/` — staging SQL that AST fact-scoped rules may not catch, but semantic rules can evaluate.
- `__tests__/broken-iiot/` — weak LOTO/safety document.
- `__tests__/broken-webapp/` — minimal webapp config with missing security headers / weak CSP that the webapp rules must flag. This restores the coverage removed in §4.4; do not retire the entry silently.
6. `@ai-generated-code-security-auditor` reviews new network/timeout/retry code.
7. Run matrix:
```powershell
$env:REPOSCOPE_DEBUG="1"
pnpm reposcope --repo . --profile webapp
pnpm reposcope --repo __tests__/ambiguous-dbt --profile dataops
pnpm reposcope --repo __tests__/broken-iiot --profile iiot
pnpm reposcope --repo __tests__/broken-webapp --profile webapp
$env:REPOSCOPE_MODEL="this-model-does-not-exist"
pnpm reposcope --repo . --profile webapp
Remove-Item Env:REPOSCOPE_MODEL -ErrorAction SilentlyContinue
Remove-Item Env:REPOSCOPE_DEBUG -ErrorAction SilentlyContinue
```

### Week 4 exit criteria
- Semantic layer has cache.
- Semantic layer has budget limits.
- Semantic layer times out cleanly.
- Semantic layer skips when structural AST already confirmed.
- Semantic layer fails open when model unavailable.
- Live-fire fixtures prove real evaluation, not silent skip.
- No fabricated reasoning appears in output.
- Tests cover cache invalidation and fail-open behavior.
- All live-fire fixtures registered in `MUST_EMIT_FINDINGS` with zero warnings.
- No files were changed outside the project root.
- No system or Windows files were touched.
- Nothing was pushed to GitHub.
- No unnecessary files remain.

### Mandatory end-of-week statement for Week 4
```text
At the end of Week 4, all required tests and checks must be completed.
Absolutely nothing may be placed in GitHub.
All changes must remain inside the project root.
No system files or Windows files may be modified.
No unnecessary files may be added or left behind.
If any check fails, Week 4 is not complete and Week 5 must not begin.
```
Run the full Mandatory End-of-Week Gate and paste the Week End Report.

---

## Week 5 --- Repository AST Graph Ingestion
Start this week by displaying the Weekly Start Reminder.

### Goal
Move from "SQL AST violation detection" to "repository structure represented as graph nodes and edges."
This is separate from Layer 2 violations.
Layer 2 answers:
```text
Does this SQL model violate a rule?
```
Repository AST graph answers:
```text
What models, tables, columns, and joins exist in this repository?
```

### Spec Kit workflow
If approved and installed:
```text
/speckit-specify
Add repository SQL AST graph ingestion for dbt models. Extend the SQL parser to emit graph nodes and edges. Ingest them into Neo4j under repo_id and scan_id namespaces. Link structural findings to AST graph references.
```
Then:
```text
/speckit-plan
/speckit-tasks
/speckit-implement
/speckit-converge
```

### codebase-memory-mcp workflow
If installed:
```bash
codebase-memory-mcp cli search_graph --project <project-name> --name-pattern "parse_sql_ast|runStructuralChecks|buildStructuralFinding|normalizeHits"
codebase-memory-mcp cli trace_path --project <project-name> --function-name runStructuralParser --direction both
codebase-memory-mcp cli detect_changes --project <project-name>
```
Use codebase-memory-mcp to ensure the new graph ingestion does not accidentally couple CLI rendering with Neo4j writes.

### Engineering tasks
1. Extend SQL parser output with a graph fragment:
```json
{
  "file": "models/marts/facts/fct_orders.sql",
  "model_type": "fact",
  "violations": [],
  "graph": {
    "nodes": [
      {"kind": "Model", "name": "fct_orders"},
      {"kind": "Table", "name": "orders", "alias": "o"},
      {"kind": "Table", "name": "dim_customers", "alias": "c"},
      {"kind": "Column", "table": "orders", "name": "customer_id"},
      {"kind": "Column", "table": "dim_customers", "name": "customer_id"},
      {"kind": "Join", "name": "orders.dim_customers"}
    ],
    "edges": [
      {"type": "READS_FROM", "from": "Model:fct_orders", "to": "Table:orders"},
      {"type": "READS_FROM", "from": "Model:fct_orders", "to": "Table:dim_customers"},
      {"type": "JOINS_ON", "from": "Join:orders.dim_customers", "to": "Column:orders.customer_id"},
      {"type": "JOINS_ON", "from": "Join:orders.dim_customers", "to": "Column:dim_customers.customer_id"}
    ]
  }
}
```

2. Create `scripts/kg/ingest_repo_graph.py` (FAR):
- Accept `--repo` and `--repo-id`.
- Generate `scan_id`.
- Namespace all nodes with `repo_id` and `scan_id`.
- Write `Repo`, `Scan`, `File`, `Model`, `Table`, `Column`, `Join`.
- Do not write temporary files into project root.
- Do not pollute prior scans.

3. Link findings:
Structural finding metadata should carry:
```ts
metadata: {
  layer: "structural",
  repo_id: "...",
  scan_id: "...",
  ast_ref: {
    kind: "Join",
    file: "models/marts/facts/fct_orders.sql",
    line: 3,
    column: "customer_id"
  }
}
```

### Verification
Neo4j queries:
```cypher
MATCH (repo:Repo {id: "broken-dbt"})-[:HAS_SCAN]->(:Scan)-[:CONTAINS]->(f:File) RETURN f.path LIMIT 20;
MATCH (repo:Repo {id: "broken-dbt"})-[:HAS_SCAN]->(:Scan)-[:CONTAINS]->(:File)-[:DEFINES]->(m:Model) RETURN m.name;
MATCH (m:Model {name: "fct_orders"})-[:READS_FROM]->(t:Table) RETURN t.name;
MATCH (j:Join)-[:JOINS_ON]->(c:Column {name: "customer_id"}) RETURN j, c;
```

### Week 5 exit criteria
- Parser emits graph fragments.
- Ingestion script writes namespaced graph nodes.
- Cypher queries prove model/table/column/join ingestion.
- Structural findings carry `ast_ref`.
- Re-scanning the same repo does not pollute prior scans.
- No files were changed outside the project root.
- No system or Windows files were touched.
- Nothing was pushed to GitHub.
- No unnecessary files remain.
- You can now honestly say:
```text
RepoScope ingests repository SQL ASTs into Neo4j.
```
Not before this.

### Mandatory end-of-week statement for Week 5
```text
At the end of Week 5, all required tests and checks must be completed.
Absolutely nothing may be placed in GitHub.
All changes must remain inside the project root.
No system files or Windows files may be modified.
No unnecessary files may be added or left behind.
If any check fails, Week 5 is not complete and Week 6 must not begin.
```
Run the full Mandatory End-of-Week Gate and paste the Week End Report.

---

## Week 6 --- Table-Level Data Lineage and Launch Hardening
Start this week by displaying the Weekly Start Reminder.

### Goal
Add the first credible lineage layer and prepare the repository for release.
Do not start column-level lineage until table/model-level lineage is stable.

### Spec Kit workflow
If approved and installed:
```text
/speckit-specify
Add table/model-level data lineage for dbt repositories. Prefer dbt manifest ingestion when available. Fall back to SQL AST-derived table relationships. Add circular dependency and orphan model rules. Run launch hardening gates.
```
Then:
```text
/speckit-plan
/speckit-tasks
/speckit-implement
/speckit-converge
```

### codebase-memory-mcp workflow
If installed:
```bash
codebase-memory-mcp cli search_graph --project <project-name> --name-pattern "manifest|lineage|dbt|model|source|FEEDS_INTO"
codebase-memory-mcp cli trace_path --project <project-name> --function-name auditDataOpsRepository --direction both
codebase-memory-mcp cli get_architecture --project <project-name>
```

### Engineering tasks
1. If repo has `target/manifest.json`:
Create `scripts/kg/ingest_dbt_manifest.py` (FAR). Canonical source for model/source lineage when present.
Extract: `models`, `sources`, `parent_map`, `child_map`.
Write:
```cypher
(:Source)-[:FEEDS_INTO]->(:Model)
(:Model)-[:FEEDS_INTO]->(:Model)
```

2. If no manifest, derive table-level lineage from SQL AST:
```text
Table orders FEEDS_INTO Model fct_orders
Table dim_customers FEEDS_INTO Model fct_orders
```

3. Add rules only if checks are implemented and tested:
```yaml
id: dataops-lineage-circular-001
```
```yaml
id: dataops-lineage-orphan-001
```
If not implemented, keep them draft.

4. Launch hardening via Git Bash:
```powershell
& "$env:ProgramFiles\Git\bin\bash.exe" scripts/launch-hardening.sh
```
Before treating it as complete, fix or explicitly acknowledge these known checks:
- React version warning: re-verify against installed React 19.x (the legacy "React 18" note may be stale).
- Edge Runtime deprecation: script verifies no unsupported edge runtime exports.
- CSP/security headers: script checks for `unsafe-inline` and `unsafe-eval` or missing `headers()` block.
- Self-audit: RepoScope auditing itself in `next.config.js`. If claiming webapp security auditing, its own CSP must be clean or explicitly justified.
`@code-reviewer` + `@ai-generated-code-security-auditor` review header changes.

5. Update public wording only after verified implementation:
```text
ALLOWED AFTER WEEK 6:
RepoScope is an open-source layered audit orchestrator for data-intensive repositories.
It combines deterministic repository checks, SQL AST structural analysis, GraphRAG-style
retrieval over curated engineering Markdown, optional local-LLM semantic evaluation,
Neo4j-backed citation grounding, repository SQL AST graph ingestion, and table-level
data lineage. Multi-agent review and PLC/SCADA register modeling are roadmap directions,
not current features.

STILL FORBIDDEN:
multi-agent audit pipeline; industrial PLC register modeling; column-level lineage.
```

### Week 6 exit criteria
- Table-level lineage queries work.
- Circular/orphan rules are either active and tested or explicitly draft.
- Launch hardening passes or only reports accepted non-blocking warnings.
- External dbt repo audit completes.
- README and docs no longer overclaim.
- No files were changed outside the project root.
- No system or Windows files were touched.
- Nothing was pushed to GitHub.
- No unnecessary files remain.

### Mandatory end-of-week statement for Week 6
```text
At the end of Week 6, all required tests and checks must be completed.
Absolutely nothing may be placed in GitHub.
All changes must remain inside the project root.
No system files or Windows files may be modified.
No unnecessary files may be added or left behind.
If any check fails, Week 6 is not complete and Week 7 must not begin.
```
Run the full Mandatory End-of-Week Gate and paste the Week End Report.

---

## Week 7 --- IIoT / PLC / SCADA Minimum Viable Gate
Start this week by displaying the Weekly Start Reminder.

### Goal
Only start this after Weeks 1–6 are green.
This week turns IIoT from "rule names" into "real parsed artifacts."

### Spec Kit workflow
First, decide whether this is worth doing now.
If Spec Kit assessment extension is already installed and approved:
```text
/speckit-assess-intake
Should RepoScope implement a minimum PLC tag CSV and Structured Text parser now, or keep IIoT as deterministic file/import heuristics until real fixtures exist?
slug=plc-minimum
/speckit-assess-research slug=plc-minimum
/speckit-assess-define slug=plc-minimum
/speckit-assess-shape slug=plc-minimum
/speckit-assess-decide slug=plc-minimum
```
Proceed only if decision is `go`.

### codebase-memory-mcp workflow
If installed:
```bash
codebase-memory-mcp cli search_graph --project <project-name> --name-pattern "iiot|plc|scada|modbus|opcua|snap7|pymodbus"
codebase-memory-mcp cli trace_path --project <project-name> --function-name auditIIoTRepository --direction both
codebase-memory-mcp cli get_architecture --project <project-name>
```

### Engineering tasks
Choose the smallest real parser first:
1. Recommended first target: PLC tag CSV, then simple Structured Text snippets. Avoid full L5X XML until the simpler path is stable.
2. Create only if justified (FAR per file):
- `scripts/kg/parse_plc_tags.py`
- `scripts/kg/parse_plc_st.py`
- `lib/knowledge/plc.ts`
3. Repository graph labels:
```text
PLCTag
Register
Controller
Module
SafetyLatch
PurdueZone
```
4. Rules:
```yaml
iiot-hardcoded-ip-001
iiot-tag-register-mismatch-001
iiot-safety-latch-missing-001
iiot-purdue-zone-violation-001
```
Ground rules in Hugh, Byres, IEC 62443 / IEC 61131-3 with bibliographic attribution only.
5. Fixture `__tests__/broken-plc/` (`tags.csv`, `MainProgram.st`, `controller.yaml`), FAR per file, registered in `MUST_EMIT_FINDINGS` in the same change.

### Week 7 exit criteria
- CLI finding names the real tag, register, IP, or config key.
- Parser does not merely grep for the word "Modbus."
- IIoT rules are grounded.
- Draft rules do not fire.
- No files were changed outside the project root.
- No system or Windows files were touched.
- Nothing was pushed to GitHub.
- No unnecessary files remain.
- You can now honestly say:
```text
RepoScope implements a minimum PLC tag and Structured Text audit gate.
```
If not, keep IIoT wording as heuristic-based, not register modeling.

### Mandatory end-of-week statement for Week 7
```text
At the end of Week 7, all required tests and checks must be completed.
Absolutely nothing may be placed in GitHub.
All changes must remain inside the project root.
No system files or Windows files may be modified.
No unnecessary files may be added or left behind.
If any check fails, Week 7 is not complete and Week 8 must not begin.
```
Run the full Mandatory End-of-Week Gate and paste the Week End Report.

---

## Week 8 --- Multi-Agent Reviewer Only With Evidence
Start this week by displaying the Weekly Start Reminder.

### Goal
Do not build "multi-agent" because it sounds impressive. Build it only if a reviewer agent measurably reduces false positives.

### Spec Kit workflow
If approved and installed:
```text
/speckit-specify
Add a reviewer agent that inspects findings and grounding to classify confirmed, suspected false positive, or needs-more-evidence. The reviewer must be evaluated against a golden dataset before being enabled by default.
```
Then:
```text
/speckit-plan
/speckit-tasks
/speckit-implement
/speckit-converge
```

### codebase-memory-mcp workflow
If installed:
```bash
codebase-memory-mcp cli search_graph --project <project-name> --name-pattern "orchestrator|reviewer|agent|planner|auditor|finding"
codebase-memory-mcp cli trace_path --project <project-name> --function-name generateAllFindings --direction both
codebase-memory-mcp cli detect_changes --project <project-name>
```

### Engineering tasks
1. Create golden dataset only if justified (FAR):
- `docs/evaluation/FINDINGS_REVIEW.md`
- `scripts/evaluation/review-findings.ts`
Labels: `true_positive`, `false_positive`, `needs_evidence`.

2. Define roles:
```text
Planner Agent
Structural Agent
Semantic Agent
Reviewer Agent
Grounding Agent
```
Implement them as staged orchestrator roles first, not autonomous agents, unless you have a real reason.

3. Reviewer output:
```text
[REVIEWED: confirmed]
[REVIEWED: suspected false positive]
[REVIEWED: needs more evidence]
```

4. Acceptance metric:
Reviewer is accepted only if it improves precision materially without unacceptable recall loss:
```text
Precision improvement >= 10 percentage points.
Recall loss <= 5 percentage points.
No new fabricated citations.
```
Adjust thresholds to your dataset, but do not enable reviewer by default without measured evidence.

### Week 8 exit criteria
- Evaluation harness exists.
- Reviewer impact is measured.
- Reviewer can be disabled.
- Public wording only claims multi-agent if reviewer is active and evaluated.
- No files were changed outside the project root.
- No system or Windows files were touched.
- Nothing was pushed to GitHub.
- No unnecessary files remain.
- If metrics are weak, the correct outcome is:
```text
Multi-agent reviewer remains experimental/off.
```
That is a valid engineering result.

### Mandatory end-of-week statement for Week 8
```text
At the end of Week 8, all required tests and checks must be completed.
Absolutely nothing may be placed in GitHub.
All changes must remain inside the project root.
No system files or Windows files may be modified.
No unnecessary files may be added or left behind.
If any check fails, Week 8 is not complete and the project must not be presented as multi-agent capable.
```
Run the full Mandatory End-of-Week Gate and paste the Week End Report.

---

# If You Only Have Four Weeks
Prioritize this sequence:

| Week | Focus |
|---|---|
| 1 | MVP contract GREEN (§4 blockers, pure JSON stdout, `shell:false` spawn, spec parity, agent reviews) |
| 2 | GraphRAG retrieval spec + explicit corpus mapping |
| 3 | Markdown ingestion + retriever + prompt injection + fail-open tests |
| 4 | Semantic hardening (cache, budgets, timeouts, live-fire fixtures incl. broken-webapp) + honest wording + full gate GREEN |

Do not start repository AST graph ingestion, lineage, PLC parsing, or multi-agent until Week 1 is green and Week 3 retrieval is real.
At the end of each of these four weeks, the same rule applies:
```text
All required tests and checks must be completed.
Absolutely nothing may be placed in GitHub.
All changes must remain inside the project root.
No system files or Windows files may be modified.
No unnecessary files may be added or left behind.
```

---

# First Concrete Instruction to Give the Agent
The session prompt carries the literal project root; the committed document keeps tokens.
Paste this to the agent after P0:

```text
You are continuing RepoScope. Project root: the current working directory.
Verify with git rev-parse --show-toplevel before any edit.
Spec Kit is installed (OpenCode integration). codebase-memory-mcp is configured.
Safety Contract rules 1-35 apply. Skills and agents never override them. The gate is the law.
P0 tooling is user-executed; do not install global tools or edit global OpenCode config.

Immediate tasks (in order):
1. Remove the stray root-level "test" key from package.json; restore trailing newline; validate:
   node -e "JSON.parse(require('fs').readFileSync('package.json','utf8')); console.log('package.json OK')"
2. Keep "check:spec-parity": "tsx scripts/check-spec-parity.ts" arg-driven. Do NOT hardcode --repo.
3. Load skills test-driven-development and systematic-debugging. Add a failing contract test:
   parseCliFindings must reject banner-polluted stdout. Revert the {...} slicing to strict
   JSON.parse(trimmed). Replace the npm/shell:true spawn with process.execPath +
   ["--import","tsx","scripts/reposcope-audit.ts", ...args], shell:false. Verify --import tsx
   against installed tsx docs.
4. Remove broken-webapp and broken-iiot from MUST_EMIT_FINDINGS until their fixtures exist
   (both return in Week 4); fix the unused eslint-disable at spec-parity.test.ts:241;
   investigate the 2 skipped tests.
5. Delete the ~120 lines of commented-out dataops-004/006 blocks (keep short SUPPRESSED note +
   never type); fix lib/types.ts comment indentation.
6. Justify (FAR) or relocate untracked files (AGENTS.md, specs/, roadmap duplicates, roadmap.docx);
   review next-env.d.ts. Replace literal machine paths in tracked specs/docs with §0.1 tokens.
7. Run the full §3 gate: both fixture parity runs, webapp live-fire, bogus-model fail-open, build.
8. @minimal-change-engineer, @code-reviewer, @ai-generated-code-security-auditor review the diff;
   @reality-checker certifies GREEN from actual output only; load verification-before-completion.
9. Produce the Week End Report; all safety lines NONE. Local commit only if GREEN and explicitly
   permitted. Never push to GitHub.
```

---

## (b) Architectural Reason Why
This sequence is deliberate.

### 1. Contract before capability
RepoScope's credibility depends on a strict contract:
```text
YAML rule ID
-> generated specs.json
-> TypeScript emitter
-> CLI finding
-> Neo4j grounding
-> test assertion
```
If any link breaks, the tool produces findings that cannot be defended. That is worse than producing fewer findings.
The current parity failures are not cosmetic. They mean the engine can emit claims that are not grounded in the canonical rule manifest.

### 2. Local-only execution protects your machine
Your requirement is correct: an AI coding agent must not touch system files or Windows files.
RepoScope development involves:
- TypeScript compilation
- Jest tests
- Python knowledge build
- Neo4j seeding
- Ollama calls
- SQL parsing
- CLI audits
- generated JSON artifacts
If the agent is allowed to operate outside the project root, it can accidentally modify:
- global Python environments
- global npm packages
- user PATH
- registry entries
- Windows services
- tool caches
- system configuration
- unrelated repositories
That creates unreproducible damage. The project root must be the blast radius.

### 3. No GitHub placement protects intellectual honesty
You are still hardening claims. If the agent pushes half-finished code, overclaimed README text, broken specs, or ungrounded findings to GitHub, the project reputation suffers before the engineering is ready.
Keeping everything local until the gate is green means:
- public claims remain accurate
- broken rule parity does not escape
- ungrounded findings do not become visible artifacts
- temporary experiments do not pollute history
- you control the release moment

### 4. No unnecessary files protects repository clarity
RepoScope already has many moving parts:
```text
docs/specs
public/knowledge
lib/audit
lib/audit-orchestrator
lib/knowledge
lib/semantic
scripts/kg
scripts/reposcope-audit.ts
__tests__
```
Random files make the system harder to reason about.
Every file must have an owner:
- rule contract owner
- test owner
- parser owner
- grounding owner
- CLI owner
- retrieval owner
- ingestion owner
If a file has no clear owner, it is noise.

### 5. Spec Kit prevents agent drift
An AI agent without a process will jump to impressive features:
- multi-agent
- lineage
- PLC
- GraphRAG branding
- repository graph ingestion
Spec Kit forces the agent to produce:
```text
constitution
specification
plan
tasks
implementation
convergence
```
That makes the work reviewable and reversible. Spec Kit installation must be user-approved because it can install outside the project root.

### 6. codebase-memory-mcp prevents blind edits
RepoScope now has multiple layers:
```text
CLI
orchestrator
deterministic checks
structural AST
semantic runner
grounding renderer
Neo4j scripts
YAML specs
tests
```
Blind editing is dangerous. codebase-memory-mcp gives the agent structural context before changes:
```text
What calls this?
What depends on this?
What files changed?
Is this path indexed?
Where is the documentation for this concept?
```
That reduces accidental coupling. Installation must also be user-approved.

### 7. GraphRAG must mean retrieval, not branding
You currently have citation grounding. That is valuable, but it is not yet full GraphRAG.
GraphRAG becomes real only when:
```text
Rule
-> retrieve relevant chunk
-> inject chunk into LLM prompt
-> finding cites chunk/concept/book
```
Until then, the honest phrase is:
```text
Neo4j-backed citation grounding
```
After Week 3, you can say:
```text
GraphRAG-style retrieval over curated engineering Markdown
```

### 8. Repository AST graph is separate from audit AST checks
Layer 2 currently answers whether a SQL model violates a rule.
Repository AST graph answers what exists in the repository:
```text
models
tables
columns
joins
imports
lineage edges
```
Conflating them creates a messy graph. Keep them separate until the schema is stable.

### 9. Multi-agent is last, not first
Multi-agent is only useful if it improves measurable outcomes.
Right now your strongest story is:
```text
deterministic + AST + semantic + grounded
```
Adding agents before evaluation would weaken credibility.

### 10. IP and public claims matter
Your emails to authors are ethically careful. Keep the public wording equally careful.
Do not say:
```text
maps repository ASTs, data lineage, and industrial PLC registers
```
unless those are implemented and tested.
Say:
```text
currently implements deterministic checks, SQL AST structural analysis, semantic evaluation, and citation grounding. Roadmap includes repository AST graph ingestion, data lineage, and PLC/SCADA gates.
```
That is stronger, not weaker, because it is defensible.

### 11. End-of-week gates make progress real
Without a mandatory end-of-week gate, an agent can claim progress based on partial edits.
The gate forces proof:
```text
TypeScript passes
tests pass
lint has no errors
knowledge builds
Neo4j seeds
spec parity passes
positive AST fixture works
negative AST fixture works
semantic live-fire works
semantic fail-open works
grounding is not duplicated
no local absolute paths leak
no files outside project root changed
no GitHub push occurred
```
That is the difference between "I edited files" and "the system is still trustworthy."

### 12. Parser leniency is silent grounding failure
Slicing `{...}` hides emission regressions and silent stdout corruptions; `shell:true` with concatenated args is an injection surface in a tool accepting arbitrary repo paths. Fix the emitter; keep the checker strict.

---

## (c) Next Logical Step
Your next logical step is not Phase 2, Phase 3, PLC, lineage, or multi-agent.
It is:
```text
Week 1: Close the MVP contract under the local-only safety rules.
```

Concrete next actions, in order:
1. **User (P0):** Apply P0.1 (global config), P0.2 Option A (three skills, verify-first), P0.3 Option A (four agents + FAR). Restart OpenCode; verify P0.4.
2. **Agent (Week 1):** Paste Safety Contract (§0), Weekly Start Reminder (§1), and the First Concrete Instruction.
3. Confirm current directory is project root (`git rev-parse --show-toplevel`).
4. Confirm no files outside project root are being touched.
5. Confirm no GitHub push will occur.
6. Fix `package.json` (remove stray root key, restore trailing newline).
7. Validate it with Node.
8. Report `git status`, `git diff --name-status`, and untracked files.
9. If codebase-memory-mcp is already installed, index the repository. If not, stop and report missing prerequisite.
10. If Spec Kit is already installed, use the bug workflow for `package.json`. If not, stop and report missing prerequisite.
11. Align legacy TypeScript rule IDs with YAML/specs.
12. Rebuild `specs.json`.
13. Reseed Neo4j.
14. Run the full gate suite (PowerShell / pnpm).
15. Produce the Week End Report.
16. Commit locally only if the gate is green and you explicitly allow local commits.
17. Do not push to GitHub.

The commit message, if local committing is approved, should be:
```text
chore: repair package.json and close spec parity contract
```
After that, proceed to Week 2: GraphRAG retrieval specification and corpus mapping.

At the end of every week, the agent must explicitly tell you:
```text
All required tests and checks have been completed.
Nothing has been placed in GitHub.
All changes remain inside the project root.
No system files or Windows files were modified.
No unnecessary files were added or left behind.
```

*Skills are tools. The gate is the law.*
