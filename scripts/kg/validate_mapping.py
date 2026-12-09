#!/usr/bin/env python3
"""
scripts/kg/validate_mapping.py

Deterministic mapping validator required by roadmap v1.2 Week 2 task 4
and the mandatory end-of-week gate.
"""

import json
import os
import re
import sys
import yaml


def _project_root():
    """Determine project root relative to this script's location."""
    cur = os.path.dirname(os.path.abspath(__file__))
    for _ in range(10):
        candidate = os.path.join(cur, "public", "knowledge", "specs.json")
        if os.path.isfile(candidate):
            return os.path.abspath(cur)
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.abspath(".")


SPECS_PATH = os.path.join(_project_root(), "public", "knowledge", "specs.json")
MAPPING_PATH = os.path.join(_project_root(), "docs", "notes", "_mapping.yaml")
NOTES_ROOT = os.path.join(_project_root(), "docs", "notes")

HEADING_REGEX = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


def normalize_rel_path(value):
    """Normalize paths to notes-relative POSIX-like paths."""
    s = str(value).replace("\\", "/").strip()
    if s.startswith("./"):
        s = s[2:]
    marker = "docs/notes/"
    idx = s.find(marker)
    if idx != -1:
        s = s[idx + len(marker):]
    return s.lstrip("/")


def load_specs():
    with open(SPECS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_mapping():
    if not os.path.isfile(MAPPING_PATH):
        return {}
    with open(MAPPING_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def resolve_mapping_entry(mapping, concept_key):
    """
    Resolve a concept entry from _mapping.yaml across all supported shapes:
      1. Roadmap v1.2 list shape: mapping["mappings"] -> [{concept_id: ...}]
      2. Legacy flat shape: mapping[concept_key]
      3. Nested concepts block: mapping["concepts"][concept_key]
      4. Nested books block: mapping["books"][title]["concepts"][concept_key]
    """
    if not isinstance(mapping, dict):
        return None

    # 1. Roadmap v1.2: version: 1 / mappings: [...]
    mappings_list = mapping.get("mappings")
    if isinstance(mappings_list, list):
        for item in mappings_list:
            if isinstance(item, dict) and str(item.get("concept_id", "")).strip() == concept_key:
                return item

    # 2. Legacy flat shape
    entry = mapping.get(concept_key)
    if isinstance(entry, dict):
        return entry

    # 3. Nested concepts block
    concepts = mapping.get("concepts")
    if isinstance(concepts, dict):
        nested = concepts.get(concept_key)
        if isinstance(nested, dict):
            return nested

    # 4. Nested under books -> <title> -> concepts
    books = mapping.get("books")
    if isinstance(books, dict):
        for book in books.values():
            if not isinstance(book, dict):
                continue
            nested_concepts = book.get("concepts")
            if isinstance(nested_concepts, dict):
                nested = nested_concepts.get(concept_key)
                if isinstance(nested, dict):
                    return nested

    return None


def extract_file_heading_pairs(entry):
    """
    Extract normalized (rel_path, heading) pairs from a mapping entry.
    Supports:
      - files: [{path: ..., headings: [...]}]
      - files: [...] + headings: [...]
      - file: "..." + heading: "..."
    """
    pairs = []

    files_val = entry.get("files")
    if isinstance(files_val, list) and files_val and isinstance(files_val[0], dict):
        for file_obj in files_val:
            if not isinstance(file_obj, dict):
                continue
            raw_path = file_obj.get("path") or file_obj.get("file")
            if not raw_path:
                continue
            rel_path = normalize_rel_path(raw_path)
            h_val = file_obj.get("headings", file_obj.get("heading"))
            headings = h_val if isinstance(h_val, list) else ([h_val] if h_val else [])
            for h in headings:
                hs = str(h).strip()
                if hs:
                    pairs.append((rel_path, hs))
        return pairs

    file_val = entry.get("files", entry.get("file"))
    heading_val = entry.get("headings", entry.get("heading"))
    if not file_val or not heading_val:
        return pairs

    files = file_val if isinstance(file_val, list) else [file_val]
    headings = heading_val if isinstance(heading_val, list) else [heading_val]
    for f_item in files:
        rel_path = normalize_rel_path(f_item)
        for h_item in headings:
            hs = str(h_item).strip()
            if hs:
                pairs.append((rel_path, hs))

    return pairs


def find_heading_lines(markdown_path):
    """Return set of stripped heading texts found in the Markdown file, or None if unreadable."""
    try:
        with open(markdown_path, "r", encoding="utf-8", errors="replace") as f:
            headings = set()
            for line in f:
                m = HEADING_REGEX.match(line)
                if m:
                    headings.add(m.group(2).strip())
            return headings
    except Exception:
        return None


def classify_concept(concept_key, mapping):
    """
    Classify a concept referenced by specs rules.
    Returns (mapping_key_present, file, heading, classification).
    """
    mapping_entry = resolve_mapping_entry(mapping, concept_key)
    if mapping_entry is None:
        return False, "N/A", "N/A", "MISSING_CONCEPT"

    if str(mapping_entry.get("grounding", "")).strip().lower() == "pending_source":
        return True, "pending_source", "pending_source", "PENDING_SOURCE"

    pairs = extract_file_heading_pairs(mapping_entry)
    if not pairs:
        return True, "N/A", "N/A", "MISSING_CONCEPT"

    for rel_path, heading_yaml in pairs:
        markdown_full = os.path.join(NOTES_ROOT, rel_path.replace("/", os.sep))
        if not os.path.isfile(markdown_full):
            return True, rel_path, heading_yaml, "MISSING_CONCEPT"

        found_headings = find_heading_lines(markdown_full)
        if found_headings is None:
            return True, rel_path, heading_yaml, "MISSING_CONCEPT"

        if heading_yaml not in found_headings:
            return True, rel_path, heading_yaml, "HEADING_MISMATCH"

    return True, pairs[0][0], pairs[0][1], "EXACT_MATCH"


def main():
    specs = load_specs()
    mapping = load_mapping()

    referenced_concepts = set()
    rule_entries = []

    for profile, bundle in specs.items():
        if not isinstance(bundle, dict):
            continue
        for rule in bundle.get("rules", []):
            rule_id = rule.get("id", "UNKNOWN")
            rule_status = rule.get("status", "unknown")
            for ref in rule.get("references", []):
                concept = ref.get("concept")
                if concept:
                    c = str(concept).strip()
                    referenced_concepts.add(c)
                    rule_entries.append((rule_id, rule_status, c))

    rows = []
    per_class = {
        "EXACT_MATCH": 0,
        "HEADING_MISMATCH": 0,
        "MISSING_CONCEPT": 0,
        "PENDING_SOURCE": 0,
    }

    for rule_id, rule_status, concept in rule_entries:
        mapping_key_present, file, heading, classification = classify_concept(
            concept, mapping
        )
        rows.append(
            {
                "rule_id": rule_id,
                "rule_status": rule_status,
                "concept": concept,
                "mapping_key_present": mapping_key_present,
                "file": file,
                "heading": heading,
                "classification": classification,
            }
        )
        per_class[classification] = per_class.get(classification, 0) + 1

    header = (
        f"{'rule_id':<15} {'rule_status':<12} {'concept':<30} "
        f"{'mapping_key':<8} {'file':<35} {'heading':<40} {'classification':<18}"
    )
    print(header)
    print("-" * len(header))

    for row in rows:
        line = (
            f"{row['rule_id']:<15} {row['rule_status']:<12} "
            f"{row['concept']:<30} "
            f"{str(row['mapping_key_present']):<8} "
            f"{row['file']:<35} "
            f"{row['heading']:<40} "
            f"{row['classification']:<18}"
        )
        print(line)

    print()
    print(f"Total pairs examined: {len(rows)}")
    print(f"Distinct concepts: {len(referenced_concepts)}")
    print(
        f"Per-class counts: EXACT_MATCH={per_class['EXACT_MATCH']}, "
        f"HEADING_MISMATCH={per_class['HEADING_MISMATCH']}, "
        f"MISSING_CONCEPT={per_class['MISSING_CONCEPT']}, "
        f"PENDING_SOURCE={per_class['PENDING_SOURCE']}"
    )

    has_error = any(
        row["classification"] in ("HEADING_MISMATCH", "MISSING_CONCEPT")
        for row in rows
    )
    sys.exit(1 if has_error else 0)


if __name__ == "__main__":
    main()
