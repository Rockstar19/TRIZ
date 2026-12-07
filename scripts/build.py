#!/usr/bin/env python3
"""Synchronize canonical JSON files in data/ with embedded blocks in matriz-triz.html.

Modes:
  --extract  Extract embedded <script type="application/json"> blocks from matriz-triz.html to data/.
  --build    Inject data/*.json into matriz-triz.html (default).
  --check    Verify embedded blocks in matriz-triz.html match data/*.json.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML_PATH = ROOT / "matriz-triz.html"
DATA_DIR = ROOT / "data"

# (script_id, filename, pretty_in_html)
BLOCKS: list[tuple[str, str, bool]] = [
    ("data-parametros", "triz_parametros.json", False),
    ("data-principios", "triz_principios.json", False),
    ("data-matriz", "triz_matriz.json", False),
    ("data-ejemplos", "triz_ejemplos_casos.json", True),
    ("data-catalogo", "triz_1600_ejemplos.json", False),
]


def _block_pattern(script_id: str) -> re.Pattern[str]:
    return re.compile(
        rf'(<script\s+type="application/json"\s+id="{re.escape(script_id)}">)(.*?)(</script>)',
        re.DOTALL,
    )


def _safe_json_for_script(obj: object, pretty: bool) -> str:
    text = (
        json.dumps(obj, ensure_ascii=False, indent=1)
        if pretty
        else json.dumps(obj, ensure_ascii=False)
    )
    # Prevent accidental </script> termination inside HTML
    return text.replace("</", "<\\/")


def extract() -> int:
    html = HTML_PATH.read_text(encoding="utf-8")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for script_id, filename, _ in BLOCKS:
        m = _block_pattern(script_id).search(html)
        if not m:
            print(f"ERROR: Block #{script_id} not found in {HTML_PATH.name}", file=sys.stderr)
            return 1
        data = json.loads(m.group(2))
        out_path = DATA_DIR / filename
        out_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Extracted #{script_id} -> data/{filename}")
    return 0


def build() -> int:
    html = HTML_PATH.read_text(encoding="utf-8")
    for script_id, filename, pretty in BLOCKS:
        src_path = DATA_DIR / filename
        if not src_path.exists():
            print(f"ERROR: Missing {src_path}", file=sys.stderr)
            return 1
        data = json.loads(src_path.read_text(encoding="utf-8"))
        payload = _safe_json_for_script(data, pretty=pretty)
        pattern = _block_pattern(script_id)
        if not pattern.search(html):
            print(f"ERROR: Block #{script_id} not found in {HTML_PATH.name}", file=sys.stderr)
            return 1
        html = pattern.sub(lambda m, p=payload: f"{m.group(1)}{p}{m.group(3)}", html, count=1)
        print(f"Injected data/{filename} -> #{script_id}")
    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"Updated {HTML_PATH.name}")
    return 0


def check() -> int:
    html = HTML_PATH.read_text(encoding="utf-8")
    ok = True
    for script_id, filename, _ in BLOCKS:
        src_path = DATA_DIR / filename
        if not src_path.exists():
            print(f"FAIL: Missing data/{filename}", file=sys.stderr)
            ok = False
            continue
        m = _block_pattern(script_id).search(html)
        if not m:
            print(f"FAIL: Missing #{script_id} in {HTML_PATH.name}", file=sys.stderr)
            ok = False
            continue
        file_obj = json.loads(src_path.read_text(encoding="utf-8"))
        html_obj = json.loads(m.group(2))
        if file_obj != html_obj:
            print(f"FAIL: #{script_id} differs from data/{filename}", file=sys.stderr)
            ok = False
        else:
            print(f"OK: #{script_id} == data/{filename}")
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--extract", action="store_true", help="Extract HTML JSON blocks to data/")
    group.add_argument("--build", action="store_true", help="Inject data/*.json into HTML (default)")
    group.add_argument("--check", action="store_true", help="Verify HTML matches data/*.json")
    args = parser.parse_args()

    if args.extract:
        return extract()
    if args.check:
        return check()
    return build()


if __name__ == "__main__":
    raise SystemExit(main())
