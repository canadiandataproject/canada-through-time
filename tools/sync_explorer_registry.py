"""Write web/data/explorer/registry.json from registry/sources.yaml (the About page's source list), using the same
fields as pipeline/build_explorer_data.registry(), without rebuilding every dataset. Run after registering a source."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
from common import load_registry  # noqa: E402

KEEP = ("title", "publisher", "table_id", "doi", "landing_url", "reporting_period", "retrieved", "licence", "attribution",
        "quality_class", "methodology_notes", "limitations", "sha256", "units", "coverage", "licence_url", "release_in_file")
OUT = ROOT / "web/data/explorer/registry.json"
reg = load_registry()["sources"]
old = json.loads(OUT.read_text())
sep = (",", ":") if "\n" not in OUT.read_text()[:200] else None
OUT.write_text(json.dumps({k: {f: v[f] for f in KEEP if f in v} for k, v in reg.items()}, ensure_ascii=False, separators=sep, indent=None if sep else 1))
print(f"{OUT.relative_to(ROOT)}: {len(reg)} sources ({len(set(reg) - set(old))} added)")
