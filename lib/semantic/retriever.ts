// lib/semantic/retriever.ts
//
// RepoScope Layer 4 retrieval bridge.
//
// Design contract:
// - Uses either a configured Neo4j read executor (via configureNeo4jReadExecutor)
//   or the Neo4j HTTP transactional Cypher endpoint when NEO4J_HTTP_URL is set.
// - If no executor is configured and NEO4J_HTTP_URL is unset, or Neo4j is down,
//   or the query fails: fail open and return [].
// - Never fabricate chunks. Never return synthetic grounding.
// - Respect a total character budget across all retrieved chunks.
// - Optional profile/domain filters are retried without filters if the
//   filtered query returns zero rows, to avoid overly strict grounding.

export interface RetrievedChunk {
  readonly chunkId: string;
  readonly text: string;
  readonly book?: string;
  readonly concept?: string;
  readonly profile?: string;
  readonly domain?: string;
  readonly score?: number;
}

export interface RetrieveOptions {
  readonly profile?: string;
  readonly domain?: string;
  readonly limit?: number;
  readonly maxChars?: number;
}

export interface Neo4jRecord {
  get(key: string): unknown;
}

export interface Neo4jResult {
  records: Neo4jRecord[] | (() => Neo4jRecord[]);
}

export interface Neo4jTx {
  run(query: string, params?: Record<string, unknown>): Promise<Neo4jResult>;
}

/**
 * A read executor is the minimal contract needed to run a read transaction.
 *
 * The project bootstrap (or tests) can wire this to an existing Neo4j driver:
 *
 *   configureNeo4jReadExecutor((work) => {
 *     const session = getExistingNeo4jReadSession();
 *     return session.executeRead(work).finally(() => session.close?.());
 *   });
 *
 * When not explicitly configured, the retriever falls back to NEO4J_HTTP_URL
 * if present in the environment.
 */
export type Neo4jReadExecutor = <T>(
  work: (tx: Neo4jTx) => Promise<T>,
) => Promise<T>;

const DEFAULT_HTTP_TIMEOUT_MS = 3000;

let readExecutor: Neo4jReadExecutor | null = null;

export function configureNeo4jReadExecutor(
  executor: Neo4jReadExecutor | null,
): void {
  readExecutor = executor;
}

export function hasNeo4jReadExecutor(): boolean {
  return readExecutor !== null || Boolean(process.env.NEO4J_HTTP_URL?.trim());
}

function debugFailOpen(ruleId: string, message: string): void {
  if (process.env.REPOSCOPE_DEBUG === "1") {
    console.error(`[retriever] fail-open for ${ruleId}: ${message}`);
  }
}

function debugInfo(ruleId: string, message: string): void {
  if (process.env.REPOSCOPE_DEBUG === "1") {
    console.error(`[retriever] ${ruleId}: ${message}`);
  }
}

function clampInt(
  value: unknown,
  min: number,
  max: number,
  fallback: number,
): number {
  const parsed =
    typeof value === "number"
      ? value
      : typeof value === "string"
        ? Number.parseInt(value, 10)
        : Number.NaN;

  if (!Number.isFinite(parsed)) {
    return fallback;
  }

  return Math.min(max, Math.max(min, Math.floor(parsed)));
}

function toSafeString(value: unknown): string {
  if (typeof value === "string") {
    return value;
  }

  if (value === null || value === undefined) {
    return "";
  }

  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }

  if (typeof value === "bigint") {
    return value.toString();
  }

  if (typeof value === "object") {
    const candidate = value as { toString?: () => string };
    if (typeof candidate.toString === "function") {
      const rendered = candidate.toString();
      return typeof rendered === "string" ? rendered : "";
    }
  }

  return "";
}

function toOptionalString(value: unknown): string | undefined {
  const rendered = toSafeString(value).trim();
  return rendered.length > 0 ? rendered : undefined;
}

function toSafeNumber(value: unknown): number | undefined {
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : undefined;
  }

  if (typeof value === "bigint") {
    const asNumber = Number(value);
    return Number.isFinite(asNumber) ? asNumber : undefined;
  }

  if (value && typeof value === "object") {
    const candidate = value as { toNumber?: () => number };
    if (typeof candidate.toNumber === "function") {
      const asNumber = candidate.toNumber();
      return Number.isFinite(asNumber) ? asNumber : undefined;
    }
  }

  const parsed = Number.parseFloat(toSafeString(value));
  return Number.isFinite(parsed) ? parsed : undefined;
}

function applyCharBudget(
  chunks: ReadonlyArray<RetrievedChunk>,
  maxChars: number,
): RetrievedChunk[] {
  const out: RetrievedChunk[] = [];
  let used = 0;

  for (const chunk of chunks) {
    const remaining = maxChars - used;
    if (remaining <= 0) {
      break;
    }
    if (remaining <= 3 && out.length > 0) {
      break;
    }

    let text = chunk.text;

    if (text.length > remaining) {
      if (remaining <= 3) {
        text = text.slice(0, remaining);
      } else {
        text = `${text.slice(0, remaining - 3)}...`;
      }
    }

    used += text.length;

    out.push({
      ...chunk,
      text,
    });
  }

  return out;
}

function resolveNeo4jAuthHeader(): string | undefined {
  const authEnv = process.env.NEO4J_AUTH?.trim();
  if (authEnv && authEnv.toLowerCase() !== "none" && authEnv.includes(":")) {
    return `Basic ${Buffer.from(authEnv, "utf8").toString("base64")}`;
  }

  const user = process.env.NEO4J_USER?.trim() || "neo4j";
  const password = process.env.NEO4J_PASSWORD ?? "reposcope";
  if (!password) {
    return undefined;
  }

  return `Basic ${Buffer.from(`${user}:${password}`, "utf8").toString("base64")}`;
}

function createHttpReadExecutor(httpUrl: string): Neo4jReadExecutor {
  const timeoutMs = clampInt(
    process.env.NEO4J_HTTP_TIMEOUT_MS,
    500,
    30_000,
    DEFAULT_HTTP_TIMEOUT_MS,
  );
  const authHeader = resolveNeo4jAuthHeader();

  return async <T>(work: (tx: Neo4jTx) => Promise<T>): Promise<T> => {
    const tx: Neo4jTx = {
      async run(
        query: string,
        params: Record<string, unknown> = {},
      ): Promise<Neo4jResult> {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), timeoutMs);

        try {
          const headers: Record<string, string> = {
            "Content-Type": "application/json",
            Accept: "application/json",
          };
          if (authHeader) {
            headers.Authorization = authHeader;
          }

          const response = await fetch(httpUrl, {
            method: "POST",
            headers,
            body: JSON.stringify({
              statements: [
                {
                  statement: query,
                  parameters: params,
                },
              ],
            }),
            signal: controller.signal,
          });

          if (!response.ok) {
            const body = await response.text().catch(() => "");
            throw new Error(
              `Neo4j HTTP ${response.status}: ${body.slice(0, 200)}`,
            );
          }

          const payload = (await response.json()) as {
            results?: Array<{
              columns?: string[];
              data?: Array<{ row?: unknown[] }>;
            }>;
            errors?: Array<{ code?: string; message?: string }>;
          };

          if (Array.isArray(payload.errors) && payload.errors.length > 0) {
            const first = payload.errors[0];
            throw new Error(
              `Neo4j Cypher error ${first?.code ?? ""}: ${first?.message ?? "unknown error"}`.trim(),
            );
          }

          const firstResult = payload.results?.[0];
          const columns = Array.isArray(firstResult?.columns)
            ? firstResult.columns
            : [];
          const rows = Array.isArray(firstResult?.data) ? firstResult.data : [];

          const records: Neo4jRecord[] = rows.map((entry) => {
            const rowValues = Array.isArray(entry.row) ? entry.row : [];
            const byKey = new Map<string, unknown>();
            for (let i = 0; i < columns.length; i += 1) {
              byKey.set(columns[i] ?? "", rowValues[i]);
            }
            return {
              get(key: string): unknown {
                return byKey.get(key);
              },
            };
          });

          return { records };
        } finally {
          clearTimeout(timer);
        }
      },
    };

    return work(tx);
  };
}

function getEffectiveExecutor(): Neo4jReadExecutor | null {
  if (readExecutor) {
    return readExecutor;
  }

  const httpUrl = process.env.NEO4J_HTTP_URL?.trim();
  if (httpUrl) {
    return createHttpReadExecutor(httpUrl);
  }

  return null;
}

async function queryChunks(
  executor: Neo4jReadExecutor,
  ruleId: string,
  profile: string | undefined,
  domain: string | undefined,
  limit: number,
): Promise<RetrievedChunk[]> {
  const cypher = `
    MATCH (r:Rule {id: $ruleId})-[:CITES_CHUNK]->(c:Chunk)
    WHERE ($profile IS NULL OR c.profile = $profile)
      AND ($domain IS NULL OR c.domain = $domain)
    RETURN c.id AS chunkId,
           c.text AS text,
           coalesce(c.book, [(c)-[:FROM_BOOK]->(b:Book) | coalesce(b.title, b.id)][0]) AS book,
           coalesce(c.concept, [(c)-[:MENTIONS]->(con:Concept) | con.id][0]) AS concept,
           c.profile AS profile,
           c.domain AS domain,
           c.score AS score
    ORDER BY coalesce(c.score, 0) DESC, coalesce(c.ordinal, 0) ASC, c.id ASC
    LIMIT toInteger($limit)
  `;

  const params = {
    ruleId,
    profile: profile ?? null,
    domain: domain ?? null,
    limit,
  };

  const records = await executor(async (tx) => {
    const result = await tx.run(cypher, params);
    return typeof result.records === "function"
      ? result.records()
      : result.records;
  });

  return records
    .map((record): RetrievedChunk => {
      const chunkId = toSafeString(record.get("chunkId")).trim();
      const text = toSafeString(record.get("text"));

      return {
        chunkId,
        text,
        book: toOptionalString(record.get("book")),
        concept: toOptionalString(record.get("concept")),
        profile: toOptionalString(record.get("profile")),
        domain: toOptionalString(record.get("domain")),
        score: toSafeNumber(record.get("score")),
      };
    })
    .filter((chunk) => chunk.chunkId.length > 0 && chunk.text.trim().length > 0);
}

export async function retrieveChunksForRule(
  ruleId: string,
  options: RetrieveOptions = {},
): Promise<ReadonlyArray<RetrievedChunk>> {
  const normalizedRuleId = ruleId.trim();

  if (!normalizedRuleId) {
    return [];
  }

  const limit = clampInt(options.limit, 1, 50, 5);
  const maxChars = clampInt(options.maxChars, 200, 20000, 4000);
  const profile = toOptionalString(options.profile);
  const domain = toOptionalString(options.domain);

  const executor = getEffectiveExecutor();
  if (!executor) {
    debugFailOpen(
      normalizedRuleId,
      "no Neo4j read executor configured and NEO4J_HTTP_URL is unset",
    );
    return [];
  }

  try {
    let chunks = await queryChunks(
      executor,
      normalizedRuleId,
      profile,
      domain,
      limit,
    );

    if (chunks.length === 0 && (profile || domain)) {
      debugInfo(
        normalizedRuleId,
        `filtered retrieval returned 0 chunks (profile=${profile ?? "none"}, domain=${domain ?? "none"}); retrying unfiltered`,
      );

      chunks = await queryChunks(
        executor,
        normalizedRuleId,
        undefined,
        undefined,
        limit,
      );
    }

    const bounded = applyCharBudget(chunks, maxChars);

    if (process.env.REPOSCOPE_DEBUG === "1") {
      if (bounded.length === 0) {
        debugInfo(
          normalizedRuleId,
          "retrieved 0 chunk(s); fallback to ungrounded evaluation",
        );
      } else {
        const ids = bounded
          .map((chunk) => chunk.chunkId)
          .slice(0, 10)
          .join(", ");

        debugInfo(
          normalizedRuleId,
          `retrieved ${bounded.length} chunk(s), chars=${bounded.reduce((sum, chunk) => sum + chunk.text.length, 0)}, chunkIds=[${ids}]`,
        );
      }
    }

    return bounded;
  } catch (error: unknown) {
    const message = error instanceof Error ? error.message : "unknown error";
    debugFailOpen(normalizedRuleId, message);
    return [];
  }
}
