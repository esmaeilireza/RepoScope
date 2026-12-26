# RepoScope Master Agent Context

CRITICAL CONSTRAINTS FOR ALL OPERATIONS:
1. This is an EXISTING, mature Next.js repository. Do NOT generate a new project from scratch.
2. Always use `codebase-memory` MCP to inspect the current architecture (package.json, lib/, scripts/, docs/specs/) before making decisions.
3. Always treat `roadmap.md` as the absolute source of truth for scope. Do not skip ahead to future weeks.
4. Any modifications must target EXISTING files (like scripts/check-spec-parity.ts and YAML emitters). Do NOT invent new file structures if an existing one can be modified.
5. Absolutely do not touch files outside this project root.

Context:
- docs/context/roadmap.md is the only normative spec.
- docs/context/README.md lists the rest.
- Load session logs only via targeted search, never wholesale.