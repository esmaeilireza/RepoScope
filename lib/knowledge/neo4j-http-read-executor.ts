export interface Neo4jRecord {
  [key: string]: any;
}

export interface Neo4jResult {
  records: Neo4jRecord[];
}

export interface Neo4jTx {
  run(query: string, params?: Record<string, any>): Promise<Neo4jResult>;
}

export type Neo4jReadExecutor = <T>(work: (tx: Neo4jTx) => Promise<T>) => Promise<T>;

export function createNeo4jHttpReadExecutor(endpoint?: string): Neo4jReadExecutor {
  const url = endpoint || process.env.NEO4J_HTTP_URL || 'http://localhost:7474/db/neo4j/tx/commit';
  const user = process.env.NEO4J_USER || 'neo4j';
  const password = process.env.NEO4J_PASSWORD || '';
  const authHeader = 'Basic ' + Buffer.from(`${user}:${password}`).toString('base64');

  return async <T>(work: (tx: Neo4jTx) => Promise<T>): Promise<T> => {
    const tx: Neo4jTx = {
      async run(query: string, params: Record<string, any> = {}): Promise<Neo4jResult> {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 10000);

        try {
          const res = await fetch(url, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'Authorization': authHeader,
              'Accept': 'application/json'
            },
            body: JSON.stringify({
              statements: [{ statement: query, parameters: params }]
            }),
            signal: controller.signal
          });

          if (!res.ok) {
            throw new Error(`Neo4j HTTP error status: ${res.status}`);
          }

          const data = await res.json() as any;
          if (data.errors && data.errors.length > 0) {
            throw new Error(`Neo4j query error: ${JSON.stringify(data.errors)}`);
          }

          const resultRow = data.results?.[0];
          if (!resultRow) {
            return { records: [] };
          }

          const columns: string[] = resultRow.columns || [];
          const records: Neo4jRecord[] = (resultRow.data || []).map((row: any) => {
            const record: Neo4jRecord = {};
            columns.forEach((col, idx) => {
              record[col] = row.row?.[idx];
            });
            return record;
          });

          return { records };
        } catch (err) {
          if (process.env.REPOSCOPE_DEBUG === '1') {
            console.error('[Neo4jHttpExecutor] Fail-open caught error:', err);
          }
          return { records: [] };
        } finally {
          clearTimeout(timeoutId);
        }
      }
    };

    try {
      return await work(tx);
    } catch (err) {
      if (process.env.REPOSCOPE_DEBUG === '1') {
        console.error('[Neo4jHttpExecutor] Transaction execution failed, returning empty fallback:', err);
      }
      return {} as T;
    }
  };
}
