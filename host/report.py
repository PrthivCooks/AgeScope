import json
from pathlib import Path


def render(report):
    assets = Path(__file__).parent
    template = (assets / "report.template").read_text(encoding="utf-8")
    styles = (assets / "view.css").read_text(encoding="utf-8")
    script = (assets / "view.js").read_text(encoding="utf-8")
    # Treat capture-derived content as data when embedding it in an HTML document.
    data = json.dumps(report, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    script = script.replace("/* REPORT_DATA */ null", data)
    return template.replace("/* VIEW_STYLES */", styles).replace("/* VIEW_SCRIPT */", script)
