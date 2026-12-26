#!/usr/bin/env python3
"""Ingest repository AST graph fragments into Neo4j (Week 5, User Story 2).

Reads one JSON graph fragment per line (JSONL) from stdin, or from an
explicit ``--input <path>`` inside the project root, and writes the
namespaced repository structure graph: ``Repo``/``Scan``/``File``/``Model``/
``Table``/``Column``/``Join`` nodes plus ``HAS_SCAN``/``CONTAINS``/
``DEFINES``/``READS_FROM``/``HAS_COLUMN``/``JOINS_ON`` edges.

Nothing is written to disk (T035): no temporary files, no ``mktemp``, no
writes outside ``<PROJECT_ROOT>``. Prior scans are never deleted, updated,
or pruned (VR-2); every structure node is stamped with ``repo_id`` and
``scan_id`` and identity is the composite key
``(repo_id, scan_id, <natural key>)``.

Usage::

    python scripts/kg/parse_sql_ast.py models/x.sql | \\
        python scripts/kg/ingest_repo_graph.py --repo . --repo-id my-repo

    python scripts/kg/ingest_repo_graph.py --repo . --repo-id my-repo \\
        --input fragments.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD") or os.getenv("NEO4J_PASS", "reposcope")

# Only these edge types may be merged. Anything else is ignored, so a bad
# fragment cannot invent a relationship type.
ALLOWED_EDGE_TYPES = frozenset({"READS_FROM", "HAS_COLUMN", "JOINS_ON"})
NODE_KINDS = frozenset({"Model", "Table", "Column", "Join"})


def _fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def _warn(message: str) -> None:
    print(f"WARN: {message}", file=sys.stderr)


def _normalise_path(raw: str) -> str:
    """Return a repo-relative or ``<PROJECT_ROOT>``-tokenised path string."""
    text = raw.replace("\\", "/")
    if text.startswith("<PROJECT_ROOT>/"):
        return text
    candidate = Path(raw)
    if candidate.is_absolute():
        try:
            rel = candidate.resolve().relative_to(PROJECT_ROOT)
        except ValueError:
            _fail(f"fragment path outside <PROJECT_ROOT>: {raw}")
        return "<PROJECT_ROOT>/" + rel.as_posix()
    while text.startswith("./"):
        text = text[2:]
    return text


def _tokenise_repo_path(repo: Path) -> str:
    try:
        rel = repo.resolve().relative_to(PROJECT_ROOT)
    except ValueError:
        _fail(f"--repo is outside <PROJECT_ROOT>: {repo}")
    return "<PROJECT_ROOT>" if str(rel) == "." else "<PROJECT_ROOT>/" + rel.as_posix()


def _source_digest(fragments: list[dict]) -> str:
    """SHA-256 over the sorted (path, parsed graph) pairs (research Decision 4)."""
    pairs = sorted(
        (
            _normalise_path(fragment["file"]),
            json.dumps(
                fragment.get("graph") or {},
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ),
        )
        for fragment in fragments
    )
    digest = hashlib.sha256()
    for path, content in pairs:
        digest.update(path.encode("utf-8"))
        digest.update(b"\x00")
        digest.update(content.encode("utf-8"))
        digest.update(b"\x00")
    return digest.hexdigest()


def _read_fragments(args: argparse.Namespace) -> list[dict]:
    if args.input:
        source = Path(args.input)
        if not source.is_absolute():
            source = (Path.cwd() / source)
        source = source.resolve()
        if source != PROJECT_ROOT and PROJECT_ROOT not in source.parents:
            _fail(f"--input is outside <PROJECT_ROOT>: {args.input}")
        if not source.is_file():
            _fail(f"--input not found: {args.input}")
        text = source.read_text(encoding="utf-8")
    else:
        text = sys.stdin.read()

    fragments: list[dict] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            fragment = json.loads(line)
        except json.JSONDecodeError as exc:
            _fail(f"invalid JSON on line {lineno}: {exc}")
        if not isinstance(fragment, dict) or "file" not in fragment:
            _fail(f"fragment on line {lineno} has no 'file' key")
        if not isinstance(fragment.get("graph"), dict):
            _fail(f"fragment on line {lineno} has no 'graph' object")
        fragments.append(fragment)

    if not fragments:
        _fail("no JSONL fragments on input")
    return fragments


def _node_identity(node: dict) -> tuple[str, dict] | None:
    """Map a fragment node to (label, natural-key properties)."""
    kind = node.get("kind")
    if kind == "Model":
        return "Model", {"name": node.get("name")}
    if kind == "Table":
        return "Table", {"name": node.get("name"), "alias": node.get("alias") or ""}
    if kind == "Column":
        return "Column", {"table": node.get("table"), "name": node.get("name")}
    if kind == "Join":
        return "Join", {"name": node.get("name")}
    return None


def _node_ref(node: dict) -> str | None:
    kind = node.get("kind")
    if kind == "Model":
        return f"Model:{node.get('name')}"
    if kind == "Table":
        return f"Table:{node.get('name')}"
    if kind == "Column":
        return f"Column:{node.get('table')}.{node.get('name')}"
    if kind == "Join":
        return f"Join:{node.get('name')}"
    return None


def _match_clause(variable: str, label: str, keys: dict) -> tuple[str, dict]:
    props = ["repo_id: $repo_id", "scan_id: $scan_id"]
    params: dict = {}
    for key, value in keys.items():
        name = f"{variable}_{key}"
        props.append(f"{key}: ${name}")
        params[name] = value
    clause = f"MATCH ({variable}:{label} {{" + ", ".join(props) + "})"
    return clause, params


def _merge_node(tx, repo_id: str, scan_id: str, label: str, keys: dict, props: dict) -> None:
    match = ["repo_id: $repo_id", "scan_id: $scan_id"]
    for key in keys:
        match.append(f"{key}: $key_{key}")
    query = (
        f"MERGE (n:{label} {{" + ", ".join(match) + "})"
        " SET n += $props"
    )
    params = {"repo_id": repo_id, "scan_id": scan_id, "props": props}
    params.update({f"key_{key}": value for key, value in keys.items()})
    tx.run(query, params)


def _merge_edge(
    tx, repo_id: str, scan_id: str, edge_type: str, from_ident, to_ident
) -> bool:
    """Merge one AST edge only when both endpoints exist in the namespace.

    T034 / VR-6: the two MATCH clauses resolve the endpoints inside the same
    ``repo_id``/``scan_id`` namespace. If either endpoint is missing the row is
    dropped and the MERGE never runs, so no edge is created to a missing node.
    ``RETURN count(*)`` reports whether the endpoints were found so the caller
    can warn and skip instead of silently dropping the edge.
    """
    from_label, from_keys = from_ident
    to_label, to_keys = to_ident
    from_clause, from_params = _match_clause("a", from_label, from_keys)
    to_clause, to_params = _match_clause("b", to_label, to_keys)
    query = (
        f"{from_clause}\n{to_clause}\n"
        f"MERGE (a)-[:{edge_type}]->(b)\n"
        "RETURN count(*) AS resolved"
    )
    params = {"repo_id": repo_id, "scan_id": scan_id}
    params.update(from_params)
    params.update(to_params)
    record = tx.run(query, params).single()
    return bool(record and record["resolved"])


def _ingest_fragment(tx, fragment: dict, repo_id: str, scan_id: str) -> dict:
    path = _normalise_path(fragment["file"])
    model_type = fragment.get("model_type")
    graph = fragment.get("graph") or {}

    counts = {"nodes": 0, "edges": 0, "warnings": 0}

    # File + Scan-CONTAINS-File
    _merge_node(
        tx, repo_id, scan_id, "File", {"path": path}, {"model_type": model_type}
    )
    tx.run(
        "MATCH (s:Scan {id: $scan_id})"
        " MATCH (f:File {repo_id: $repo_id, scan_id: $scan_id, path: $path})"
        " MERGE (s)-[:CONTAINS]->(f)",
        {"repo_id": repo_id, "scan_id": scan_id, "path": path},
    )
    counts["nodes"] += 1

    # Collect node identities and a ref index for edge endpoint resolution.
    ref_index: dict[str, list[tuple[str, dict]]] = {}
    for node in graph.get("nodes") or []:
        identity = _node_identity(node)
        ref = _node_ref(node)
        if identity is None or ref is None:
            _warn(f"skipping unknown node kind {node.get('kind')!r} in {path}")
            counts["warnings"] += 1
            continue
        label, keys = identity
        if any(value in (None, "") for value in keys.values()):
            _warn(f"skipping {label} with empty natural key in {path}: {node!r}")
            counts["warnings"] += 1
            continue

        if label == "Model":
            props = {"model_type": model_type, "file_path": path}
            _merge_node(tx, repo_id, scan_id, label, keys, props)
            tx.run(
                "MATCH (f:File {repo_id: $repo_id, scan_id: $scan_id, path: $path})"
                " MATCH (m:Model {repo_id: $repo_id, scan_id: $scan_id, name: $name})"
                " MERGE (f)-[:DEFINES]->(m)",
                {"repo_id": repo_id, "scan_id": scan_id, "path": path,
                 "name": keys["name"]},
            )
        elif label == "Join":
            props = {
                "left_table": node.get("left_table"),
                "right_table": node.get("right_table"),
                "file_path": path,
            }
            if node.get("line") is not None:
                props["line"] = node["line"]
            _merge_node(tx, repo_id, scan_id, label, keys, props)
        else:  # Table, Column
            _merge_node(tx, repo_id, scan_id, label, keys, {"file_path": path})

        counts["nodes"] += 1
        bucket = ref_index.setdefault(ref, [])
        if identity not in bucket:
            bucket.append(identity)

    # Edges emitted by the parser, endpoints resolved inside this file/scan.
    for edge in graph.get("edges") or []:
        edge_type = edge.get("type")
        if edge_type not in ALLOWED_EDGE_TYPES:
            _warn(f"skipping disallowed edge type {edge_type!r} in {path}")
            counts["warnings"] += 1
            continue
        sources = ref_index.get(edge.get("from")) or []
        targets = ref_index.get(edge.get("to")) or []
        if not sources or not targets:
            _warn(
                f"skipping dangling edge {edge_type} "
                f"{edge.get('from')!r}->{edge.get('to')!r} in {path}"
            )
            counts["warnings"] += 1
            continue
        resolved = False
        for source in sources:
            for target in targets:
                if _merge_edge(tx, repo_id, scan_id, edge_type, source, target):
                    resolved = True
        if resolved:
            counts["edges"] += 1
        else:
            _warn(
                f"skipping edge {edge_type} "
                f"{edge.get('from')!r}->{edge.get('to')!r}: endpoint missing "
                f"in {repo_id}/{scan_id}"
            )
            counts["warnings"] += 1

    return counts


def ingest(repo: Path, repo_id: str, fragments: list[dict]) -> dict:
    from neo4j import GraphDatabase

    source_digest = _source_digest(fragments)
    started = datetime.now(timezone.utc).replace(microsecond=0)
    scan_id = f"{repo_id}-{started.strftime('%Y%m%dT%H%M%SZ')}-{source_digest[:8]}"

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    totals = {"nodes": 0, "edges": 0, "warnings": 0}
    try:
        with driver.session() as session:
            session.execute_write(
                lambda tx: tx.run(
                    "MERGE (r:Repo {id: $repo_id})"
                    " ON CREATE SET r.first_seen = $now"
                    " SET r.path = $repo_path",
                    {
                        "repo_id": repo_id,
                        "now": started,
                        "repo_path": _tokenise_repo_path(repo),
                    },
                )
            )
            session.execute_write(
                lambda tx: (
                    tx.run(
                        "MERGE (s:Scan {id: $scan_id})"
                        " ON CREATE SET s.repo_id = $repo_id,"
                        " s.started_at = $now, s.status = 'running',"
                        " s.source_digest = $digest, s.file_count = $file_count",
                        {
                            "scan_id": scan_id,
                            "repo_id": repo_id,
                            "now": started,
                            "digest": source_digest,
                            "file_count": len(fragments),
                        },
                    ),
                    tx.run(
                        "MATCH (r:Repo {id: $repo_id})"
                        " MATCH (s:Scan {id: $scan_id})"
                        " MERGE (r)-[:HAS_SCAN]->(s)",
                        {"repo_id": repo_id, "scan_id": scan_id},
                    ),
                )
            )

            try:
                for fragment in fragments:
                    result = session.execute_write(
                        _ingest_fragment, fragment, repo_id, scan_id
                    )
                    totals["nodes"] += result["nodes"]
                    totals["edges"] += result["edges"]
                    totals["warnings"] += result.get("warnings", 0)
            except Exception:
                session.execute_write(
                    lambda tx: tx.run(
                        "MATCH (s:Scan {id: $scan_id}) SET s.status = 'failed'",
                        {"scan_id": scan_id},
                    )
                )
                raise

            session.execute_write(
                lambda tx: tx.run(
                    "MATCH (s:Scan {id: $scan_id})"
                    " SET s.status = 'completed', s.finished_at = $now",
                    {"scan_id": scan_id,
                     "now": datetime.now(timezone.utc).replace(microsecond=0)},
                )
            )
    finally:
        driver.close()

    return {
        "repo_id": repo_id,
        "scan_id": scan_id,
        "status": "completed",
        "source_digest": source_digest,
        "files": len(fragments),
        "nodes": totals["nodes"],
        "edges": totals["edges"],
        "warnings": totals["warnings"],
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ingest repository AST graph fragments (JSONL) into Neo4j."
    )
    parser.add_argument("--repo", required=True, help="Repository root inside <PROJECT_ROOT>.")
    parser.add_argument("--repo-id", required=True, help="Stable repository identifier.")
    parser.add_argument(
        "--input",
        default=None,
        help="Optional JSONL file inside <PROJECT_ROOT>; stdin when omitted.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    repo = Path(args.repo)
    if not repo.is_absolute():
        repo = (Path.cwd() / repo)
    repo = repo.resolve()
    if not repo.is_dir():
        _fail(f"--repo is not a directory: {args.repo}")
    _tokenise_repo_path(repo)  # fails fast when outside <PROJECT_ROOT>

    fragments = _read_fragments(args)
    summary = ingest(repo, args.repo_id, fragments)
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
