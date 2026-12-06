#!/usr/bin/env python3
"""
scripts/kg/ingest_markdown.py

Ingest approved Markdown docs, parse headings into deterministic chunks,
and link Document/Chunk nodes to Books, Concepts, Profiles, Domains, and Rules
in Neo4j.

This script prepares GraphRAG citation grounding.

Non-goals:
- It does not execute audit rules.
- It does not make draft rules fire.
- It does not store full copyrighted book text.
- It does not edit public/knowledge/specs.json.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Iterable, NamedTuple

import yaml
from neo4j import Driver, GraphDatabase


NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "reposcope")

MAPPING_PATH = Path("docs/notes/_mapping.yaml")
NOTES_ROOT = Path("docs/notes")
SPECS_PATH = Path("public/knowledge/specs.json")

MAX_CHUNK_CHARS = 1500

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")

IGNORE_SUFFIXES = {
    ".bak",
    ".orig",
    ".tmp",
    ".temp",
    ".disabled",
}

IGNORE_NAMES = {
    ".DS_Store",
    "Thumbs.db",
}

PROFILE_DIRS = {
    "dataops",
    "iiot",
    "webapp",
    "graph-rag",
    "industrial-ml",
    "cross",
    "general",
}


class MappingPair(NamedTuple):
    rel_path: str
    heading: str
    concept_id: str
    book_id: str | None
    book_title: str | None
    anchor: str | None


def slug(value: str) -> str:
    """
    Convert a human-readable title into a deterministic id-like slug.
    """
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def normalize_rel_path(value: str | Path) -> str:
    """
    Normalize paths to notes-relative POSIX paths.

    Examples:
        docs/notes/dataops/toolkit.md       -> dataops/toolkit.md
        ./docs/notes/dataops/toolkit.md     -> dataops/toolkit.md
        webapp/web-application-security.md  -> webapp/web-application-security.md
    """
    s = str(value).replace("\\", "/")

    if s.startswith("./"):
        s = s[2:]

    marker = "docs/notes/"
    idx = s.find(marker)
    if idx != -1:
        s = s[idx + len(marker):]

    return s.lstrip("/")


def should_ignore(path: Path) -> bool:
    """
    Ignore backup, temp, disabled, hidden, and OS junk files.
    """
    if path.name in IGNORE_NAMES:
        return True

    if path.suffix.lower() in IGNORE_SUFFIXES:
        return True

    if any(part.startswith(".") for part in path.parts):
        return True

    return False


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Missing required JSON file: {path}")

    data = json.loads(path.read_text(encoding="utf-8"))

    if not isinstance(data, dict):
        raise TypeError(f"Expected top-level JSON object in {path}")

    return data


def load_yaml(path: Path) -> Any:
    if not path.exists():
        return {}

    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def resolve_mapping_entry(mapping: Any, concept_key: str) -> dict[str, Any] | None:
    """
    Resolve a concept entry from the raw mapping, mirroring
    validate_mapping.py lookup order.

    Lookup order:
      1. Top-level concept key                (legacy flat shape)
      2. mapping["concepts"][concept_key]     (nested concepts block)
      3. mapping["books"][title]["concepts"][concept_key]

    Returns the entry dict if found (even if it has no sources yet),
    or None if the concept is genuinely absent from the mapping.
    """
    if not isinstance(mapping, dict):
        return None

    # 1. Legacy flat shape: concept_key at top level.
    entry = mapping.get(concept_key)
    if isinstance(entry, dict):
        return entry

    # 2. Nested "concepts:" block.
    concepts = mapping.get("concepts")
    if isinstance(concepts, dict):
        nested = concepts.get(concept_key)
        if isinstance(nested, dict):
            return nested

    # 3. Nested under "books: <title>: concepts:".
    books = mapping.get("books")
    if isinstance(books, dict):
        for book in books.values():
            if not isinstance(book, dict):
                continue

            nested_concepts = book.get("concepts")
            if not isinstance(nested_concepts, dict):
                continue

            nested = nested_concepts.get(concept_key)
            if isinstance(nested, dict):
                return nested

    return None


def flatten_mapping(mapping: Any) -> dict[str, list[MappingPair]]:
    """
    Flatten supported mapping shapes into:

        concept_id -> [MappingPair, ...]

    Supported shapes:

    1. Nested title-keyed shape:

        books:
          "The Data Warehouse Toolkit":
            id: data-warehouse-toolkit
            concepts:
              surrogate-keys:
                files: [docs/notes/dataops/the-data-warehouse-toolkit.md]
                headings: ["11. Suggested YAML fragment"]

    2. Legacy flat shape:

        surrogate-keys:
          book: "The Data Warehouse Toolkit"
          file: docs/notes/dataops/the-data-warehouse-toolkit.md
          heading: "11. Suggested YAML fragment"
          anchor: "Concept Name"   # optional, for list-item concepts
    """
    flat: dict[str, list[MappingPair]] = {}

    if not isinstance(mapping, dict):
        return flat

    def add_pair(
        concept_id: str,
        file_value: Any,
        heading_value: Any,
        book_id: str | None,
        book_title: str | None,
        anchor: str | None = None,
    ) -> None:
        concept_id = str(concept_id).strip()
        if not concept_id:
            return

        if file_value is None or heading_value is None:
            return

        files = file_value if isinstance(file_value, list) else [file_value]
        headings = heading_value if isinstance(heading_value, list) else [heading_value]

        for file_item in files:
            rel_path = normalize_rel_path(str(file_item))

            for heading_item in headings:
                heading = str(heading_item).strip()
                if not heading:
                    continue

                flat.setdefault(concept_id, []).append(
                    MappingPair(
                        rel_path=rel_path,
                        heading=heading,
                        concept_id=concept_id,
                        book_id=book_id,
                        book_title=book_title,
                        anchor=anchor,
                    )
                )

    books = mapping.get("books")

    if isinstance(books, dict):
        # Nested title-keyed shape.
        for book_title, book in books.items():
            if not isinstance(book, dict):
                continue

            book_id = str(book.get("id") or slug(str(book_title)))
            concepts = book.get("concepts")

            if not isinstance(concepts, dict):
                continue

            for concept_id, entry in concepts.items():
                if not isinstance(entry, dict):
                    continue

                files = entry.get("files", entry.get("file"))
                headings = entry.get("headings", entry.get("heading"))
                anchor = entry.get("anchor")

                add_pair(
                    concept_id=str(concept_id),
                    file_value=files,
                    heading_value=headings,
                    book_id=book_id,
                    book_title=str(book_title),
                    anchor=str(anchor) if anchor else None,
                )
    else:
        # Legacy flat shape.
        for concept_id, entry in mapping.items():
            if not isinstance(entry, dict):
                continue

            book_title = entry.get("book") or entry.get("book_title")
            book_id = entry.get("book_id")

            if not book_id and book_title:
                book_id = slug(str(book_title))

            files = entry.get("files", entry.get("file"))
            headings = entry.get("headings", entry.get("heading"))
            anchor = entry.get("anchor")

            add_pair(
                concept_id=str(concept_id),
                file_value=files,
                heading_value=headings,
                book_id=str(book_id) if book_id else None,
                book_title=str(book_title) if book_title else None,
                anchor=str(anchor) if anchor else None,
            )

    # Deduplicate pairs deterministically.
    for concept_id, pairs in list(flat.items()):
        seen: set[tuple[str, str, str, str | None, str | None, str | None]] = set()
        unique: list[MappingPair] = []

        for pair in pairs:
            key = (
                pair.rel_path,
                pair.heading,
                pair.concept_id,
                pair.book_id,
                pair.book_title,
                pair.anchor,
            )

            if key not in seen:
                seen.add(key)
                unique.append(pair)

        flat[concept_id] = unique

    return flat


def build_reverse_index(
    flat: dict[str, list[MappingPair]],
) -> dict[tuple[str, str], list[MappingPair]]:
    """
    Build:

        (rel_path, heading) -> [MappingPair, ...]

    This lets chunk ingestion attach Concept/Book links without fuzzy matching.
    """
    reverse: dict[tuple[str, str], list[MappingPair]] = {}

    for pairs in flat.values():
        for pair in pairs:
            reverse.setdefault((pair.rel_path, pair.heading), []).append(pair)

    return reverse


def infer_profile_domain(rel_path: str) -> tuple[str, str]:
    """
    Infer profile/domain from the first directory under docs/notes.

    Examples:
        dataops/toolkit.md       -> ("dataops", "dataops")
        iiot/plc.md              -> ("iiot", "iiot")
        graph-rag/agentic.md     -> ("graph-rag", "graph-rag")
        misc/note.md             -> ("notes", "notes")
    """
    parts = Path(rel_path).parts
    first = parts[0] if parts else ""

    if first in PROFILE_DIRS:
        return first, first

    return "notes", "notes"


def iter_chunks(text: str) -> Iterable[tuple[str, str, int]]:
    """
    Yield deterministic chunks by Markdown heading.

    Returns:
        (heading, body_text, ordinal)

    The preamble before the first heading is intentionally skipped.
    Mapping headings are expected to be real Markdown headings.
    """
    current_heading: str | None = None
    body_lines: list[str] = []
    ordinal = 0

    for line in text.splitlines():
        match = HEADING_RE.match(line)

        if match:
            if current_heading is not None:
                yield current_heading, "\n".join(body_lines).strip(), ordinal
                ordinal += 1

            current_heading = match.group(2).strip()
            body_lines = []
        elif current_heading is not None:
            body_lines.append(line)

    if current_heading is not None:
        yield current_heading, "\n".join(body_lines).strip(), ordinal


def make_chunk_id(rel_path: str, heading: str, ordinal: int) -> str:
    """
    Deterministic chunk id.

    Includes ordinal so repeated headings in the same file do not collide.
    """
    payload = f"{rel_path}::{heading}::{ordinal}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


def ensure_constraints(driver: Driver) -> None:
    """
    Best-effort uniqueness constraints.

    Existing constraints with different names may cause warnings.
    This script uses MERGE, so constraints are helpful but not strictly required.
    """
    constraints = [
        ("document_path_unique", "Document", "path"),
        ("chunk_id_unique", "Chunk", "id"),
        ("concept_id_unique", "Concept", "id"),
        ("book_id_unique", "Book", "id"),
        ("profile_id_unique", "Profile", "id"),
        ("domain_id_unique", "Domain", "id"),
        ("rule_id_unique", "Rule", "id"),
    ]

    with driver.session() as session:
        for name, label, prop in constraints:
            try:
                session.run(
                    f"""
                    CREATE CONSTRAINT {name} IF NOT EXISTS
                    FOR (n:{label})
                    REQUIRE n.{prop} IS UNIQUE
                    """
                )
            except Exception as exc:
                print(f"[WARN] Could not ensure constraint {name}: {exc}")


def ingest_chunks(
    driver: Driver,
    reverse: dict[tuple[str, str], list[MappingPair]],
) -> tuple[int, int, dict[tuple[str, str], list[str]]]:
    """
    Ingest Markdown files into Document/Chunk nodes.

    Returns:
        (chunk_count, file_count, chunk_index)

    chunk_index maps:
        (rel_path, heading) -> [chunk_id, ...]
    """
    md_files = [
        path
        for path in sorted(NOTES_ROOT.rglob("*.md"))
        if not should_ignore(path)
    ]

    chunk_index: dict[tuple[str, str], list[str]] = {}
    chunk_count = 0

    with driver.session() as session:
        for path in md_files:
            rel_path = normalize_rel_path(path)

            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except Exception as exc:
                print(f"[WARN] Could not read {rel_path}: {exc}")
                continue

            profile, domain = infer_profile_domain(rel_path)

            session.run(
                """
                MERGE (d:Document {path: $path})
                SET d.profile = $profile,
                    d.domain = $domain,
                    d.updated_at = datetime()
                """,
                path=rel_path,
                profile=profile,
                domain=domain,
            )

            for heading, body, ordinal in iter_chunks(text):
                chunk_id = make_chunk_id(rel_path, heading, ordinal)
                chunk_text = body[:MAX_CHUNK_CHARS]

                # Chunk keeps ON CREATE / ON MATCH because created_at
                # and updated_at are semantically different.
                session.run(
                    """
                    MERGE (c:Chunk {id: $chunk_id})
                    ON CREATE SET
                        c.heading = $heading,
                        c.text = $text,
                        c.path = $path,
                        c.ordinal = $ordinal,
                        c.profile = $profile,
                        c.domain = $domain,
                        c.created_at = datetime()
                    ON MATCH SET
                        c.heading = $heading,
                        c.text = $text,
                        c.ordinal = $ordinal,
                        c.profile = $profile,
                        c.domain = $domain,
                        c.updated_at = datetime()

                    MERGE (d:Document {path: $path})
                    MERGE (d)-[:HAS_CHUNK]->(c)
                    """,
                    chunk_id=chunk_id,
                    heading=heading,
                    text=chunk_text,
                    path=rel_path,
                    ordinal=ordinal,
                    profile=profile,
                    domain=domain,
                )

                chunk_index.setdefault((rel_path, heading), []).append(chunk_id)

                # Attach concept/book links to chunks when the mapping
                # explicitly points to this exact file + heading.
                for pair in reverse.get((rel_path, heading), []):
                    # Concept: MERGE by id, SET updated_at.
                    # No ON CREATE / ON MATCH split needed because
                    # both branches would do the same thing.
                    session.run(
                        """
                        MERGE (concept:Concept {id: $concept_id})
                        SET concept.updated_at = datetime()

                        MERGE (c:Chunk {id: $chunk_id})
                        MERGE (c)-[:MENTIONS]->(concept)
                        SET c.concept = $concept_id
                        """,
                        concept_id=pair.concept_id,
                        chunk_id=chunk_id,
                    )

                    if pair.book_id:
                        # Match Book only by id. Update title via plain SET.
                        session.run(
                            """
                            MERGE (book:Book {id: $book_id})
                            SET book.title = coalesce($book_title, book.title),
                                book.updated_at = datetime()

                            MERGE (c:Chunk {id: $chunk_id})
                            MERGE (c)-[:FROM_BOOK]->(book)
                            """,
                            book_id=pair.book_id,
                            book_title=pair.book_title,
                            chunk_id=chunk_id,
                        )

                # Profile and Domain: same simplification as Concept.
                session.run(
                    """
                    MERGE (p:Profile {id: $profile})
                    SET p.updated_at = datetime()

                    MERGE (c:Chunk {id: $chunk_id})
                    MERGE (c)-[:BELONGS_TO_PROFILE]->(p)

                    MERGE (dm:Domain {id: $domain})
                    SET dm.updated_at = datetime()

                    MERGE (c)-[:BELONGS_TO_DOMAIN]->(dm)
                    """,
                    profile=profile,
                    domain=domain,
                    chunk_id=chunk_id,
                )

                chunk_count += 1

    return chunk_count, len(md_files), chunk_index


def link_rules(
    driver: Driver,
    specs: dict[str, Any],
    mapping: dict[str, Any],
    flat: dict[str, list[MappingPair]],
    chunk_index: dict[tuple[str, str], list[str]],
) -> tuple[int, int, int, int, list[str], list[str]]:
    """
    Create Rule -> CITES_CHUNK -> Chunk links.

    Status gate:
        active, implemented, draft

    Draft rules are allowed here only to pre-create citation links.
    Draft rules must still never emit runtime findings.

    Anchor support:
        When a MappingPair carries an anchor string, the script queries
        Neo4j for chunks matching (path, heading) and filters by whether
        the anchor text appears in the chunk body. This handles list-item
        concepts that share a heading but differ by content.

    Missing-mapping semantics (matches validate_mapping.py):
        - concept absent from the raw mapping     -> WARN (genuine gap)
        - concept present with grounding:
            "pending_source"                    -> INFO (intentional)
        - concept present but resolves to no pairs  -> WARN (unresolved)

    Returns:
        (links_created, skipped_mapping, missing_chunk,
         pending_source, skipped_examples, missing_examples)

    Note on the counter name:
        links_created counts MAPPING PAIRS that resolved to a chunk id, not
        unique graph edges. Because link_rules uses MERGE, N mapping pairs
        can produce fewer than N edges when two pairs collide on the same
        (Rule, Chunk) pair. The caller queries the graph for the unique-edge
        count so both numbers can be reported honestly.
    """
    links_created = 0
    skipped_mapping = 0
    missing_chunk = 0
    pending_source = 0

    skipped_examples: list[str] = []
    missing_examples: list[str] = []

    with driver.session() as session:
        for profile_name, bundle in specs.items():
            if not isinstance(bundle, dict):
                continue

            rules = bundle.get("rules") or []

            if not isinstance(rules, list):
                continue

            for rule in rules:
                if not isinstance(rule, dict):
                    continue

                rule_id = rule.get("id")
                if not rule_id:
                    continue

                status = str(rule.get("status", "active")).strip().lower()

                # Single status gate.
                # Includes draft only for citation pre-grounding.
                if status not in ("active", "implemented", "draft"):
                    continue

                references = rule.get("references") or []

                if not isinstance(references, list):
                    continue

                for ref in references:
                    if not isinstance(ref, dict):
                        continue

                    concept_key = ref.get("concept")
                    if not concept_key:
                        continue

                    concept_key = str(concept_key).strip()
                    pairs = flat.get(concept_key, [])

                    if not pairs:
                        # Distinguish genuine gaps from intentional
                        # pending_source sentinels using the SAME lookup
                        # path as validate_mapping.py.
                        mapping_entry = resolve_mapping_entry(mapping, concept_key)

                        if mapping_entry is None:
                            skipped_mapping += 1

                            if len(skipped_examples) < 10:
                                skipped_examples.append(
                                    f"rule={rule_id} concept={concept_key} "
                                    f"(no mapping entry)"
                                )

                            continue

                        if mapping_entry.get("grounding") == "pending_source":
                            pending_source += 1
                            continue

                        # Entry exists but produced no pairs
                        # (e.g., empty files/headings list).
                        skipped_mapping += 1

                        if len(skipped_examples) < 10:
                            skipped_examples.append(
                                f"rule={rule_id} concept={concept_key} "
                                f"(mapping entry has no resolvable sources)"
                            )

                        continue

                    book_hint = (
                        ref.get("book")
                        or ref.get("book_id")
                        or ref.get("book_title")
                    )

                    if book_hint:
                        hint = str(book_hint).strip().lower()
                        filtered = [
                            pair
                            for pair in pairs
                            if (pair.book_id and pair.book_id.lower() == hint)
                            or (pair.book_title and pair.book_title.lower() == hint)
                        ]

                        if filtered:
                            pairs = filtered

                    for pair in pairs:
                        chunk_ids = chunk_index.get(
                            (pair.rel_path, pair.heading), []
                        )

                        if pair.anchor:
                            # Query Neo4j for chunks matching path + heading,
                            # then filter by anchor text presence in chunk body.
                            result = session.run(
                                """
                                MATCH (c:Chunk {path: $path, heading: $heading})
                                RETURN c.id AS chunk_id, c.text AS text
                                """,
                                path=pair.rel_path,
                                heading=pair.heading,
                            )
                            records = list(result)

                            target_chunk_ids: list[str] = []
                            for record in records:
                                chunk_text = record["text"] or ""
                                if pair.anchor.lower() in chunk_text.lower():
                                    target_chunk_ids.append(record["chunk_id"])

                            if not target_chunk_ids:
                                missing_chunk += 1

                                if len(missing_examples) < 10:
                                    missing_examples.append(
                                        f"rule={rule_id} concept={concept_key} "
                                        f"path={pair.rel_path} "
                                        f"heading={pair.heading!r} "
                                        f"anchor={pair.anchor!r} "
                                        f"(not found in chunk text)"
                                    )

                                continue

                            chunk_ids = target_chunk_ids
                        else:
                            if not chunk_ids:
                                missing_chunk += 1

                                if len(missing_examples) < 10:
                                    missing_examples.append(
                                        f"rule={rule_id} concept={concept_key} "
                                        f"path={pair.rel_path} "
                                        f"heading={pair.heading!r}"
                                    )

                                continue

                        for chunk_id in chunk_ids:
                            # Rule keeps ON CREATE / ON MATCH because
                            # profile and created_at are set only on create,
                            # while status and updated_at are set on match.
                            session.run(
                                """
                                MERGE (r:Rule {id: $rule_id})
                                ON CREATE SET
                                    r.profile = $profile,
                                    r.status = $status,
                                    r.created_at = datetime()
                                ON MATCH SET
                                    r.status = $status,
                                    r.updated_at = datetime()

                                MERGE (c:Chunk {id: $chunk_id})
                                MERGE (r)-[:CITES_CHUNK]->(c)
                                """,
                                rule_id=str(rule_id),
                                profile=str(profile_name),
                                status=status,
                                chunk_id=chunk_id,
                            )

                            links_created += 1

    return (
        links_created,
        skipped_mapping,
        missing_chunk,
        pending_source,
        skipped_examples,
        missing_examples,
    )


def main() -> int:
    try:
        specs = load_json(SPECS_PATH)
    except Exception as exc:
        print(f"[FAIL] Cannot load {SPECS_PATH}: {exc}", file=sys.stderr)
        return 1

    if not MAPPING_PATH.exists():
        print(
            f"[WARN] Mapping file not found: {MAPPING_PATH}. "
            "Chunks will be ingested, but Rule -> CITES_CHUNK links "
            "will be skipped."
        )

    mapping = load_yaml(MAPPING_PATH)
    flat = flatten_mapping(mapping)
    reverse = build_reverse_index(flat)

    try:
        driver = GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USER, NEO4J_PASSWORD),
        )
        driver.verify_connectivity()
    except Exception as exc:
        print(f"[FAIL] Neo4j connection failed: {exc}", file=sys.stderr)
        return 1

    try:
        ensure_constraints(driver)

        chunk_count, file_count, chunk_index = ingest_chunks(driver, reverse)

        (
            links_created,
            skipped_mapping,
            missing_chunk,
            pending_source,
            skipped_examples,
            missing_examples,
        ) = link_rules(driver, specs, mapping, flat, chunk_index)

        print(f"[OK] Markdown files scanned: {file_count}")
        print(f"[OK] Chunks ingested: {chunk_count}")

        # Distinguish mapping-pair count from unique graph edges.
        # link_rules uses MERGE, so multiple mapping pairs can resolve to
        # the same (Rule, Chunk) pair and produce only one edge. Reporting
        # both numbers removes the ambiguity between, for example,
        # "54 mapping pairs processed" and "47 unique Rule -> Chunk edges".
        with driver.session() as session:
            unique_edges = session.run(
                "MATCH ()-[r:CITES_CHUNK]->() RETURN count(r) AS edges"
            ).single()["edges"]

        print(f"[OK] CITES_CHUNK mapping pairs processed: {links_created}")
        print(f"[OK] Unique CITES_CHUNK edges in Neo4j: {unique_edges}")
        print(f"[INFO] Skipped mapping references: {skipped_mapping}")

        if links_created > 0 and unique_edges == 0:
            raise RuntimeError(
                "CITES_CHUNK mapping pairs were processed but no graph edges exist."
            )

        if pending_source:
            print(
                f"[INFO] Pending-source concepts (no chunk authored yet): "
                f"{pending_source}"
            )

        if skipped_mapping:
            print(
                f"[WARN] References skipped due to missing mapping: "
                f"{skipped_mapping}"
            )
            for example in skipped_examples:
                print(f"  - {example}")

        if missing_chunk:
            print(
                f"[WARN] Mapping pairs without matching chunk: "
                f"{missing_chunk}"
            )
            for example in missing_examples:
                print(f"  - {example}")

        return 0
    finally:
        driver.close()


if __name__ == "__main__":
    raise SystemExit(main())