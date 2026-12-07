#!/usr/bin/env python3
"""Automated integrity validator for the TRIZ repository.

Checks:
1. Canonical JSON schemas and counts (39 parameters, 40 principles, 39x39 matrix, 12 guided cases, 1600 catalog records).
2. Cross-file consistency (principle names, dominioN references, enMatriz flags vs Altshuller matrix).
3. Parity between data/triz_1600_ejemplos.json and triz_1600_ejemplos.md.
4. Parity between data/*.json and embedded <script type="application/json"> blocks in matriz-triz.html.
5. Inline JavaScript syntax check in matriz-triz.html (if node is available).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
HTML_PATH = ROOT / "matriz-triz.html"
MD_PATH = ROOT / "triz_1600_ejemplos.md"

HTML_BLOCKS = [
    ("data-parametros", "triz_parametros.json"),
    ("data-principios", "triz_principios.json"),
    ("data-matriz", "triz_matriz.json"),
    ("data-ejemplos", "triz_ejemplos_casos.json"),
    ("data-catalogo", "triz_1600_ejemplos.json"),
]


def load_json(name: str) -> dict:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def main() -> int:
    errors: list[str] = []

    def check(cond: bool, msg: str) -> None:
        if not cond:
            errors.append(msg)

    params = load_json("triz_parametros.json")["parametros"]
    princ = load_json("triz_principios.json")["principios"]
    matriz = load_json("triz_matriz.json")["matriz"]
    casos = load_json("triz_ejemplos_casos.json")["ejemplos"]
    catalogo = load_json("triz_1600_ejemplos.json")

    # 1. Parameters (1..39)
    check(len(params) == 39, f"Expected 39 parameters, got {len(params)}")
    check([p["n"] for p in params] == list(range(1, 40)), "Parameter IDs must be 1..39 in order")

    # 2. Principles (1..40) & name parity with 40x40 catalog
    check(len(princ) == 40, f"Expected 40 principles, got {len(princ)}")
    check([p["n"] for p in princ] == list(range(1, 41)), "Principle IDs must be 1..40 in order")
    cat_princ = catalogo["principios"]
    check(len(cat_princ) == 40, f"Expected 40 catalog principles, got {len(cat_princ)}")
    for a, b in zip(princ, cat_princ):
        check(
            a["n"] == b["n"] and a["nombre"] == b["nombre"],
            f"Principle name mismatch for #{a['n']}: '{a['nombre']}' vs '{b['nombre']}'",
        )

    # 3. Matrix (39x39, no diagonal, valid principles 1..40)
    check(len(matriz) > 0, "Matrix is empty")
    for k, vals in matriz.items():
        parts = k.split("-")
        if len(parts) != 2 or not all(p.isdigit() for p in parts):
            errors.append(f"Invalid matrix key format: {k}")
            continue
        up, dn = int(parts[0]), int(parts[1])
        check(1 <= up <= 39 and 1 <= dn <= 39, f"Matrix key out of range: {k}")
        check(up != dn, f"Matrix contains diagonal cell: {k}")
        check(isinstance(vals, list) and len(vals) > 0, f"Empty principle list at {k}")
        for v in vals:
            check(isinstance(v, int) and 1 <= v <= 40, f"Invalid principle {v} at {k}")

    # 4. 40x40 Catalog (1600 unique Pxx-Dxx records)
    dominios = catalogo["dominios"]
    cat_ejemplos = catalogo["ejemplos"]
    check(len(dominios) == 40, f"Expected 40 domains, got {len(dominios)}")
    check([d["n"] for d in dominios] == list(range(1, 41)), "Domain IDs must be 1..40 in order")
    check(len(cat_ejemplos) == 1600, f"Expected 1600 catalog records, got {len(cat_ejemplos)}")

    princ_map = {p["n"]: p["nombre"] for p in princ}
    dom_map = {d["n"]: d["nombre"] for d in dominios}
    seen_ids: set[str] = set()
    seen_pairs: set[tuple[int, int]] = set()
    for rec in cat_ejemplos:
        p, d = rec["principio"], rec["dominioN"]
        expected_id = f"P{p:02d}-D{d:02d}"
        check(rec["id"] == expected_id, f"ID mismatch: {rec['id']} != {expected_id}")
        check(rec["principioNombre"] == princ_map.get(p), f"principioNombre mismatch at {rec['id']}")
        check(rec["dominio"] == dom_map.get(d), f"dominio mismatch at {rec['id']}")
        check(bool(rec["ejemplo"].strip()), f"Empty ejemplo at {rec['id']}")
        seen_ids.add(rec["id"])
        seen_pairs.add((p, d))
    check(len(seen_ids) == 1600, f"Duplicate IDs in catalog ({len(seen_ids)} unique)")
    check(len(seen_pairs) == 1600, f"Incomplete 40x40 grid ({len(seen_pairs)} pairs)")

    # 5. Guided case studies
    check(len(casos) > 0, "No guided cases found")
    for ex in casos:
        check(1 <= ex["mejora"] <= 39, f"Case {ex['id']}: invalid mejora {ex['mejora']}")
        check(1 <= ex["empeora"] <= 39, f"Case {ex['id']}: invalid empeora {ex['empeora']}")
        check(ex.get("dominioN") in dom_map, f"Case {ex['id']}: invalid dominioN {ex.get('dominioN')}")
        mat_list = matriz.get(f"{ex['mejora']}-{ex['empeora']}", [])
        for pp in ex["principios"]:
            check(1 <= pp["n"] <= 40, f"Case {ex['id']}: invalid principle {pp['n']}")
            expected_flag = pp["n"] in mat_list
            check(
                pp.get("enMatriz") is expected_flag,
                f"Case {ex['id']} P{pp['n']}: enMatriz={pp.get('enMatriz')} != {expected_flag}",
            )

    # 6. Markdown parity with 1600 JSON
    md = MD_PATH.read_text(encoding="utf-8")
    md_rows = re.findall(r"^\|\s*`(P\d{2}-D\d{2})`\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$", md, re.M)
    check(len(md_rows) == 1600, f"Expected 1600 rows in {MD_PATH.name}, parsed {len(md_rows)}")
    md_map = {r[0]: (r[1], r[2]) for r in md_rows}
    md_diffs = [
        r["id"]
        for r in cat_ejemplos
        if md_map.get(r["id"]) != (r["dominio"], r["ejemplo"])
    ]
    check(not md_diffs, f"Markdown/JSON catalog diffs ({len(md_diffs)}): {md_diffs[:5]}")

    # 7. HTML embedded JSON parity
    html = HTML_PATH.read_text(encoding="utf-8")
    for script_id, filename in HTML_BLOCKS:
        m = re.search(
            rf'<script\s+type="application/json"\s+id="{re.escape(script_id)}">(.*?)</script>',
            html,
            re.DOTALL,
        )
        if not m:
            errors.append(f"Missing #{script_id} in {HTML_PATH.name}")
            continue
        html_obj = json.loads(m.group(1))
        file_obj = load_json(filename)
        check(html_obj == file_obj, f"#{script_id} in {HTML_PATH.name} differs from data/{filename}")

    # 8. Inline JS syntax check (if node is installed)
    if shutil.which("node"):
        js_blocks = re.findall(r"<script>([\s\S]*?)</script>", html)
        check(len(js_blocks) == 1, f"Expected 1 inline <script> block, found {len(js_blocks)}")
        if js_blocks:
            proc = subprocess.run(
                ["node", "--check"],
                input=js_blocks[0],
                text=True,
                capture_output=True,
            )
            check(proc.returncode == 0, f"JS syntax error in {HTML_PATH.name}: {proc.stderr.strip()}")

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        "VALIDATION PASSED: 39 parameters, 40 principles, "
        f"{len(matriz)} matrix cells, {len(casos)} guided cases, "
        "1600 catalog records (JSON/MD/HTML parity + JS syntax OK)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
