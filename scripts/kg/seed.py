#!/usr/bin/env python3
"""
scripts/kg/seed.py

Seed Neo4j with RepoScope canonical rule metadata from:

    public/knowledge/specs.json

This version identifies canonical nodes by stable IDs:

    Rule.id
    Concept.id
    Book.id
    Profile.id

It intentionally does NOT enforce uniqueness on:

    Book.title
    Concept.name
    Profile.name

because ingest_markdown.py also writes those nodes using IDs and mutable
display titles/names. Title-based uniqueness caused constraint collisions
such as:

    Data Management at Scale already exists

Recommended run order:

    python scripts/build_knowledge.py
    python scripts/kg/seed.py
    python scripts/kg/ingest_markdown.py

By default this script clears the graph before seeding.

If you have already run ingest_markdown.py and want to preserve
Chunk/Document nodes, run with:

    REPOSCOPE_SEED_CLEAR=0 python scripts/kg/seed.py

However, if you do not clear the graph, stale legacy nodes may remain
unless you clean them manually.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

try:
    from neo4j import GraphDatabase
except ImportError:
    print("ERROR: neo4j package not installed. Run: pip install neo4j")
    sys.exit(1)


NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD") or os.getenv("NEO4J_PASS", "reposcope")

SPECS_PATH = Path("public/knowledge/specs.json")

CLEAR_DB = os.getenv("REPOSCOPE_SEED_CLEAR", "1").strip().lower() not in {
    "0",
    "false",
    "no",
}

# Legacy constraint names created by older seed.py versions.
# These must be removed because canonical identity is now ID-based,
# not title/name-based.
LEGACY_CONSTRAINT_NAMES = [
    "rule_id",          # old seed constraint name; replaced by rule_id_unique
    "concept_name",     # old Concept.name uniqueness
    "book_title",       # old Book.title uniqueness
    "profile_name",     # old Profile.name uniqueness
]

# New ID-based constraints.
# These match the node identity model used by ingest_markdown.py.
ID_CONSTRAINTS = [
    ("rule_id_unique", "Rule", "id"),
    ("concept_id_unique", "Concept", "id"),
    ("book_id_unique", "Book", "id"),
    ("profile_id_unique", "Profile", "id"),
]


def slug(value: object) -> str:
    """
    Convert a human-readable title/name into a deterministic id-like slug.

    Examples:
        "The Data Warehouse Toolkit" -> "the-data-warehouse-toolkit"
        "Data Management at Scale"   -> "data-management-at-scale"
        "surrogate-keys"             -> "surrogate-keys"
    """
    return re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-") or "unknown"


def drop_legacy_constraints(session) -> None:
    """
    Remove old constraints that identify nodes by mutable display properties.

    This is required before seeding by ID. Otherwise Neo4j may still reject
    updates to Book.title, Concept.name, or Profile.name because of old
    uniqueness constraints.
    """
    for name in LEGACY_CONSTRAINT_NAMES:
        try:
            session.run(f"DROP CONSTRAINT {name} IF EXISTS")
        except Exception as exc:
            print(
                f"[FAIL] Could not drop legacy constraint {name}: {exc}",
                file=sys.stderr,
            )
            raise


def create_id_constraints(session) -> None:
    """
    Create uniqueness constraints on stable IDs.

    These constraints are compatible with ingest_markdown.py, which uses:

        MERGE (book:Book {id: $book_id})
        MERGE (concept:Concept {id: $concept_id})
        MERGE (profile:Profile {id: $profile_id})
        MERGE (rule:Rule {id: $rule_id})
    """
    for name, label, prop in ID_CONSTRAINTS:
        try:
            session.run(
                f"""
                CREATE CONSTRAINT {name} IF NOT EXISTS
                FOR (n:{label})
                REQUIRE n.{prop} IS UNIQUE
                """
            )
        except Exception as exc:
            print(
                f"[WARN] Could not ensure constraint {name}: {exc}",
                file=sys.stderr,
            )


def clear_database(session) -> None:
    """
    Remove all existing nodes and relationships.

    This keeps seeding deterministic. If you want to preserve Chunk/Document
    nodes created by ingest_markdown.py, run with:

        REPOSCOPE_SEED_CLEAR=0
    """
    session.run("MATCH (n) DETACH DELETE n")
    print("[ok] Cleared existing graph data")


def seed_graph(session, specs: dict) -> tuple[int, int, int, int]:
    """
    Seed Rule, Concept, Book, and Profile nodes from specs.json.

    Identity model:
        Rule.id
        Concept.id
        Book.id
        Profile.id

    Display properties:
        Rule.title
        Rule.severity
        Rule.status
        Rule.profile
        Concept.name
        Book.title
        Profile.name

    Relationships:
        (:Rule)-[:APPLIES_TO]->(:Profile)
        (:Rule)-[:GROUNDED_IN]->(:Concept)
        (:Concept)-[:DESCRIBED_IN]->(:Book)
    """
    rule_ids: set[str] = set()
    concept_ids: set[str] = set()
    book_ids: set[str] = set()
    profile_ids: set[str] = set()

    for profile_name, bundle in specs.items():
        if not isinstance(bundle, dict):
            continue

        profile_id = slug(profile_name)
        profile_ids.add(profile_id)

        session.run(
            """
            MERGE (p:Profile {id: $profile_id})
            SET p.name = $profile_name,
                p.updated_at = datetime()
            """,
            profile_id=profile_id,
            profile_name=str(profile_name),
        )

        rules = bundle.get("rules") or []

        if not isinstance(rules, list):
            continue

        for rule in rules:
            if not isinstance(rule, dict):
                continue

            raw_rule_id = rule.get("id")

            if not raw_rule_id:
                continue

            rule_id = str(raw_rule_id).strip()

            if not rule_id:
                continue

            rule_ids.add(rule_id)

            title = str(rule.get("title") or rule_id)
            severity = str(rule.get("severity") or "warning")
            status = str(rule.get("status") or "active")

            # A rule may carry its own profile field. Fall back to the bundle key.
            rule_profile_name = str(rule.get("profile") or profile_name)
            rule_profile_id = slug(rule_profile_name)
            profile_ids.add(rule_profile_id)

            session.run(
                """
                MERGE (p:Profile {id: $profile_id})
                SET p.name = $profile_name,
                    p.updated_at = datetime()

                MERGE (r:Rule {id: $rule_id})
                SET r.title = $title,
                    r.severity = $severity,
                    r.status = $status,
                    r.profile = $profile_name,
                    r.updated_at = datetime()

                MERGE (r)-[:APPLIES_TO]->(p)
                """,
                rule_id=rule_id,
                title=title,
                severity=severity,
                status=status,
                profile_name=rule_profile_name,
                profile_id=rule_profile_id,
            )

            references = rule.get("references") or []

            if not isinstance(references, list):
                continue

            for ref in references:
                if not isinstance(ref, dict):
                    continue

                raw_concept = ref.get("concept")

                if not raw_concept:
                    continue

                concept_name = str(raw_concept).strip()

                if not concept_name:
                    continue

                concept_id = slug(concept_name)
                concept_ids.add(concept_id)

                session.run(
                    """
                    MERGE (c:Concept {id: $concept_id})
                    SET c.name = $concept_name,
                        c.updated_at = datetime()

                    MERGE (r:Rule {id: $rule_id})
                    MERGE (r)-[:GROUNDED_IN]->(c)
                    """,
                    concept_id=concept_id,
                    concept_name=concept_name,
                    rule_id=rule_id,
                )

                raw_book = ref.get("book")

                if raw_book:
                    book_title = str(raw_book).strip()

                    if book_title:
                        book_id = slug(book_title)
                        book_ids.add(book_id)

                        session.run(
                            """
                            MERGE (b:Book {id: $book_id})
                            SET b.title = coalesce($book_title, b.title),
                                b.updated_at = datetime()

                            MERGE (c:Concept {id: $concept_id})
                            MERGE (c)-[:DESCRIBED_IN]->(b)
                            """,
                            book_id=book_id,
                            book_title=book_title,
                            concept_id=concept_id,
                        )

                # Standard-only references are intentionally not turned into Book nodes.
                # If you later want Standards in the graph, add a separate Standard label
                # and relationship, for example:
                #   (:Concept)-[:DEFINED_BY]->(:Standard)
                # But do not overload Book with standards.

    return (
        len(rule_ids),
        len(concept_ids),
        len(book_ids),
        len(profile_ids),
    )


def main() -> int:
    print(f"Connecting to Neo4j at {NEO4J_URI}...")

    try:
        driver = GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USER, NEO4J_PASSWORD),
        )
        driver.verify_connectivity()
    except Exception as exc:
        print(f"ERROR: Failed to connect to Neo4j: {exc}", file=sys.stderr)
        print("Make sure Neo4j is running.", file=sys.stderr)
        return 1

    if not SPECS_PATH.exists():
        print(f"ERROR: {SPECS_PATH} not found", file=sys.stderr)
        print("Run: python scripts/build_knowledge.py first", file=sys.stderr)
        driver.close()
        return 1

    try:
        specs = json.loads(SPECS_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: Failed to parse {SPECS_PATH}: {exc}", file=sys.stderr)
        driver.close()
        return 1

    if not isinstance(specs, dict):
        print(f"ERROR: {SPECS_PATH} must contain a top-level JSON object", file=sys.stderr)
        driver.close()
        return 1

    print(f"Loaded specs from {SPECS_PATH}")

    try:
        with driver.session() as session:
            print("[ok] Dropping legacy display-property constraints...")
            drop_legacy_constraints(session)

            if CLEAR_DB:
                clear_database(session)
            else:
                print(
                    "[warn] REPOSCOPE_SEED_CLEAR=0: preserving existing graph. "
                    "Stale legacy nodes may remain unless cleaned manually."
                )

            print("[ok] Creating ID-based constraints...")
            create_id_constraints(session)

            print("[ok] Seeding rules, concepts, books, and profiles...")
            rule_count, concept_count, book_count, profile_count = seed_graph(session, specs)

            print(
                f"[ok] Seeded {rule_count} rules, {concept_count} concepts, "
                f"{book_count} books, {profile_count} profiles"
            )
    finally:
        driver.close()

    print("[ok] Neo4j seeding complete")
    print("Verify at http://localhost:7474 (neo4j/reposcope)")
    print("Run: MATCH (n) RETURN labels(n)[0] AS type, count(n) AS count")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())