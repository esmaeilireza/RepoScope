#!/usr/bin/env python3
"""
ingest_plc_registers.py
Week 6 Deliverable: PLC tag parser (CSV to Knowledge Graph nodes/edges).
Extracts tag names, types, addresses and generates (:PLCTag) nodes and (:Model)-[:HAS_TAG]->(:PLCTag) edges.
"""

import csv
import json
import sys
from pathlib import Path
from typing import Dict, List, Any

def parse_plc_csv(file_path: str) -> List[Dict[str, Any]]:
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    tags = []
    # Using utf-8-sig automatically strips any Windows BOM (\ufeff)
    with open(path, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Normalize headers by stripping whitespace and invisible chars
            clean_row = {k.strip().lstrip('\ufeff'): (v.strip() if v else '') for k, v in row.items() if k}
            
            tag_name = clean_row.get("TagName") or clean_row.get("tag_name") or ""
            data_type = clean_row.get("DataType") or clean_row.get("data_type") or "UNKNOWN"
            address = clean_row.get("RegisterAddress") or clean_row.get("address") or ""
            desc = clean_row.get("Description") or clean_row.get("description") or ""

            if not tag_name:
                continue

            tags.append({
                "id": f"plc-tag:{tag_name}",
                "name": tag_name,
                "dataType": data_type,
                "address": address,
                "description": desc,
                "type": "PLCTag"
            })
    return tags

def build_kg_graph(tags: List[Dict[str, Any]], model_id: str = "model:default") -> Dict[str, Any]:
    nodes = [{
        "id": model_id,
        "type": "Model",
        "name": "SystemModel"
    }]
    edges = []

    for tag in tags:
        nodes.append({
            "id": tag["id"],
            "type": "PLCTag",
            "name": tag["name"],
            "dataType": tag["dataType"],
            "address": tag["address"],
            "description": tag["description"]
        })
        edges.append({
            "source": model_id,
            "target": tag["id"],
            "relation": "HAS_TAG"
        })

    return {
        "nodes": nodes,
        "edges": edges,
        "stats": {
            "tag_count": len(tags),
            "edge_count": len(edges)
        }
    }

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "__tests__/broken-iiot/sample_tags_orphan.csv"
    parsed_tags = parse_plc_csv(target)
    kg = build_kg_graph(parsed_tags)
    print(json.dumps(kg, indent=2))
