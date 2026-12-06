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
    script_dir = os.path.dirname(os.path.abspath(__file__))  # scripts/kg
    # project root is two levels up: scripts/kg -> scripts -> project_root
    # but scripts is inside the project, so go up to find it.
    # We look for the marker "public/knowledge/specs.json" going upwards.
    cur = os.path.dirname(__file__)
    for _ in range(10):
        candidate = os.path.join(cur, "public", "knowledge", "specs.json")
        if os.path.isfile(candidate):
            return os.path.abspath(cur)
        cur = os.path.dirname(cur)
    # fallback: use cwd
    return os.path.abspath(".")


SPECS_PATH = os.path.join(_project_root(), "public", "knowledge", "specs.json")
MAPPING_PATH = os.path.join(_project_root(), "docs", "notes", "_mapping.yaml")
NOTES_ROOT = os.path.join(_project_root(), "docs", "notes")


def load_specs():
    with open(SPECS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_mapping():
    with open(MAPPING_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def find_heading_lines(markdown_path, heading_regex):
    """Return set of stripped heading texts found in the Markdown file.

    Returns None if the file is unreadable.
    """
    try:
        with open(markdown_path, "r", encoding="utf-8", errors="replace") as f:
            headings = set()
            for line in f:
                m = heading_regex.match(line)
                if m:
                    headings.add(m.group(2).strip())
            return headings
    except Exception:
        return None


def classify_concept(concept_key, mapping, specs):
    """
    Classify a concept referenced by specs rules.
    Returns (mapping_key_present, file, heading, classification).
    """
    mapping_entry = mapping.get(concept_key)
    mapping_key_present = mapping_entry is not None

    if mapping_entry is not None and mapping_entry.get("grounding") == "pending_source":
        return True, "pending_source", "pending_source", "PENDING_SOURCE"

    if not mapping_key_present:
        return False, "N/A", "N/A", "MISSING_CONCEPT"

    file_rel = mapping_entry.get("file", "N/A")
    heading_yaml = mapping_entry.get("heading", "N/A")
    anchor = mapping_entry.get("anchor")

    # Determine the Markdown file path relative to NOTES_ROOT
    markdown_full = os.path.join(NOTES_ROOT, file_rel)
    file_exists = os.path.isfile(markdown_full)

    if not file_exists:
        # Try with double backslashes for Windows paths
        markdown_full_win = os.path.join(NOTES_ROOT, file_rel.replace("/", os.sep))
        file_exists = os.path.isfile(markdown_full_win)

    if not file_exists:
        return True, file_rel, heading_yaml, "MISSING_CONCEPT"

    # Scan for heading lines in the Markdown file
    heading_regex = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)
    found_headings = find_heading_lines(markdown_full, heading_regex)

    if found_headings is None:
        return True, file_rel, heading_yaml, "MISSING_CONCEPT"

    # Normalize: strip the heading and compare
    # The YAML heading may have different casing/spacing; we do exact string compare
    # after stripping whitespace newlines
    yaml_heading_stripped = heading_yaml.strip()
    found_matched = False
    for h in found_headings:
        if h.strip() == yaml_heading_stripped:
            found_matched = True
            break

    if found_matched:
        return True, file_rel, heading_yaml, "EXACT_MATCH"
    else:
        return True, file_rel, heading_yaml, "HEADING_MISMATCH"


def main():
    specs = load_specs()
    mapping = load_mapping()

    # Collect ALL concept keys referenced by rules in specs.json
    referenced_concepts = set()
    rule_entries = []  # list of (rule_id, rule_status, concept)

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

    # Build classification rows
    rows = []
    per_class = {
      "EXACT_MATCH": 0,
      "HEADING_MISMATCH": 0,
      "MISSING_CONCEPT": 0,
      "PENDING_SOURCE": 0,
  }

    for rule_id, rule_status, concept in rule_entries:
        mapping_key_present, file, heading, classification = classify_concept(
            concept, mapping, specs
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

    # Print the table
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

    # Print totals
    print()
    print(f"Total pairs examined: {len(rows)}")
    print(f"Distinct concepts: {len(referenced_concepts)}")
    print(f"Per-class counts: EXACT_MATCH={per_class['EXACT_MATCH']}, "
          f"HEADING_MISMATCH={per_class['HEADING_MISMATCH']}, "
          f"MISSING_CONCEPT={per_class['MISSING_CONCEPT']}, "
          f"PENDING_SOURCE={per_class['PENDING_SOURCE']}")

    # Exit non-zero on any HEADING_MISMATCH, MISSING_CONCEPT, or unreadable file
    has_error = any(
        row["classification"] in ("HEADING_MISMATCH", "MISSING_CONCEPT")
        for row in rows
    )
    if has_error:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()