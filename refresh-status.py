"""Refresh the private, root-level Notepad status page (Python standard library only)."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import re
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent
APPS = [
    ("Spec", "src/SpecNotepad", "9PKL8V9SQ8FH"),
    ("Plan", "PlanNotepad.App", "9PDKB18B7149"),
    ("Vibe", "src/VibeNotepad.Desktop", "9PFVTGC47050"),
    ("Test", "src/TestNotepad.Desktop", "9NMCZJGQB4GH"),
    ("Agents", "src/AgentsNotepad.Desktop", "9MT7RCJZWLQ0"),
    ("Prompts", "src/PromptsNotepad.Desktop", "9P4GVM7W8MJX"),
    ("RAG", "src/RAGNotepad.App", "9PCLSQ85DMXC"),
    ("SQL", "src/SQLNotepad", "9N40TCJ8G82J"),
    ("RPA", "src/RpaNotepad.Desktop", "9PPSVK5WPG1G"),
    ("Command", "src/CommandNotepad.App", "9NX058D06N8S"),
]
VERSION = re.compile(r"\d+\.\d+\.\d+(?:\.\d+)?")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def version_key(value):
    parts = tuple(map(int, value.split(".")))
    return parts + (0,) * (4 - len(parts))


def source_files(app):
    return [p for p in app.rglob("*") if p.is_file()
            and p.suffix in {".cs", ".xaml", ".axaml"}
            and not {"obj", "bin", "node_modules"}.intersection(p.relative_to(app).parts)]


def local_status(name, relative, workspace):
    repo = workspace / (name + "Notepad")
    app = repo / relative
    version_file = repo / "VERSION"
    version = version_file.read_text(encoding="utf-8-sig").strip() if version_file.is_file() else None
    if version is not None and not re.fullmatch(r"[1-9]\d*\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)", version):
        raise ValueError(f"{version_file} must contain MAJOR.MINOR.PATCH")
    files = source_files(app)
    texts = {str(p.relative_to(repo)): p.read_text(encoding="utf-8-sig") for p in files}
    all_text = "\n".join(texts.values())
    main_text = "\n".join(t for p, t in texts.items() if "MainWindow" in p or p.endswith("Shell.cs"))
    hub = repo / ("Notepad.Hub" if name == "Plan" else "src/Notepad.Hub")
    hub_updates = (hub / "HubStoreUpdates.cs").is_file() and any(
        "HubStoreUpdates.CheckAsync" in p.read_text(encoding="utf-8-sig")
        for p in (hub / "Presentation").glob("Hub*.cs"))
    features = {
        "Footer version": "InstalledVersionLabel" in all_text and any(x in main_text for x in ("AppVersionButton", "InstalledVersionText", "AppVersionInfo.Label")),
        "Startup check": "CheckAsync(" in main_text and "GetAppAndOptionalStorePackageUpdatesAsync" in all_text,
        "Store update link": "Newer version available" in main_text and "OpenStore(" in main_text,
        "Notepad Hub": any(x in main_text for x in ("HubButton", "ShowHubStatus", "HubStatusClick")),
        "Hub Store versions": hub_updates,
        "MCP integration": bool(re.search(r"new LocalHub\(|McpClient|McpServer|McpHost|PlanNotepad.Mcp", all_text)),
    }
    return {"developed": version, "packageEquivalent": f"{version}.0" if version else None,
            "versionSource": str(version_file), "features": features, "repoPresent": repo.exists()}


def packages(value):
    if isinstance(value, dict):
        if "PackageFullName" in value:
            yield value["PackageFullName"]
        for child in value.values():
            yield from packages(child)
    elif isinstance(value, list):
        for child in value:
            yield from packages(child)


def store_status(name, product, previous, offline):
    if offline:
        return {**previous, "refreshStatus": "Cached; offline refresh"} if previous else {"version": None, "refreshStatus": "Not checked"}
    url = f"https://displaycatalog.mp.microsoft.com/v7.0/products/{product}?market=GB&languages=en-GB"
    checked = now()
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "DevNotepads-Status/1.0"})
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.load(response)
        # Never interpret MinVersion (OS requirements) or a submitted package as the live app version.
        versions = sorted({p.split("_")[1] for p in packages(data)
                           if isinstance(p, str) and name.lower() + "notepad" in p.split("_")[0].lower()
                           and len(p.split("_")) > 1 and VERSION.fullmatch(p.split("_")[1])}, key=version_key)
        return {"version": versions[-1] if versions else None, "versions": versions,
                "checkedAt": checked, "source": url,
                "refreshStatus": "Verified catalogue" if versions else "No public package returned"}
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as error:
        return {**previous, "version": previous.get("version"), "lastAttemptAt": checked,
                "source": url, "refreshStatus": "Check unavailable; last known value" if previous.get("version") else "Not returned by GB catalogue (404)" if isinstance(error, urllib.error.HTTPError) and error.code == 404 else "Check unavailable",
                "error": str(error)}


def link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def render(data):
    rows = []
    for app in data["apps"]:
        local, store = app["local"], app["store"]
        partner = app.get("partner", {})
        listing = partner.get("listing", "Not checked")
        status_colour = {
            "In the Microsoft Store": "live",
            "Waiting to be released": "pending",
            "Not submitted": "neutral",
            "Unavailable in the Microsoft Store": "unavailable",
        }.get(listing, "neutral")
        status = f'<span class="pill listing-status {status_colour}">{escape(listing)}</span>'
        if partner:
            status += f'<small>{escape(partner["submission"])}</small>'
            checked_on = partner.get("checkedOn") or data["partnerCheckedOn"]
            status += f'<small>Checked {escape(checked_on)} · {link(app["partnerUrl"], "Partner Center")}</small>'
        version = local["developed"] or "Unknown"
        developed = f'<strong>{escape(version)}</strong>'
        if local["developed"] and store.get("version") and version_key(local["developed"]) < version_key(store["version"]):
            developed += '<small><span class="pill unknown">Local numbering trails Store</span></small>'
        developed += '<small>' + link(Path(local["versionSource"]).as_uri(), "Local evidence") + '</small>' if local["developed"] else ''
        package = store.get("version")
        published = ".".join(package.split(".")[:3]) if package else "Unverified"
        live = f'<strong>{escape(published)}</strong>'
        if package:
            live += f'<small>Package {escape(package)}</small>'
        live += f'<small>{escape(store["refreshStatus"])}</small>'
        if store.get("checkedAt"):
            live += f'<small>{escape(store["checkedAt"].replace("T", " "))}</small>'
        elif store.get("lastAttemptAt"):
            live += f'<small>Attempted {escape(store["lastAttemptAt"].replace("T", " "))}</small>'
        if listing == "In the Microsoft Store" or store.get("version"):
            live += '<small>' + link(app["storeUrl"], "Public Store listing") + '</small>'
        if store.get("source"):
            live += '<small>' + link(store["source"], "Catalogue evidence") + '</small>'
        features = ''.join(f'<td class="feature"><span class="pill {"yes" if present else "unknown"}">{"Detected" if present else "Not detected"}</span></td>' for present in local["features"].values())
        app_slug = escape(app["name"].lower(), quote=True)
        app_name = escape(app["name"])
        app_label = (
            '<span class="app-label">'
            f'<img src="docs/logos/{app_slug}.png" alt="" width="28" height="28">'
            f'{app_name} Notepad</span>'
        )
        rows.append(f'<tr data-name="{app_slug}"><th scope="row">{app_label}</th><td>{developed}</td><td>{status}</td><td>{live}</td><td>{link(app["site"], app["site"].removeprefix("https://").rstrip("/"))}</td>{features}</tr>')
    headings = ''.join(f'<th scope="col">{escape(h)}</th>' for h in data["apps"][0]["local"]["features"])
    verified = sum(bool(a["store"].get("version")) and a["store"]["refreshStatus"] == "Verified catalogue" for a in data["apps"])
    return '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Notepad apps · Development status</title>
<style>
:root{color-scheme:light;--ink:#172b42;--muted:#52667b;--line:#dce4ec;--accent:#205bb5}*{box-sizing:border-box}body{margin:0;background:#f3f6fa;color:var(--ink);font:14px/1.5 system-ui,sans-serif}main{max-width:1800px;margin:auto;padding:42px 32px}header{display:flex;justify-content:space-between;gap:30px;align-items:end;margin-bottom:28px}.eyebrow{color:var(--accent);font-weight:750;letter-spacing:.12em;font-size:11px;text-transform:uppercase}h1{font-size:34px;letter-spacing:-.04em;margin:6px 0}p{color:var(--muted);max-width:1000px}.stamp{text-align:right;font-size:12px;color:var(--muted)}.toolbar{display:flex;align-items:center;justify-content:space-between;gap:20px;margin:20px 0}input{font:inherit;padding:10px 13px;border:1px solid #bccbd9;border-radius:8px;width:260px;background:white}.table-wrap{overflow:auto;background:white;border:1px solid var(--line);border-radius:12px;max-height:70vh}table{border-collapse:separate;border-spacing:0;width:100%;min-width:1450px;text-align:left}caption{text-align:left;padding:15px 18px;color:var(--muted);border-bottom:1px solid var(--line)}th,td{padding:17px 15px;border-bottom:1px solid var(--line);vertical-align:top}thead th{background:#eaf0f7;position:sticky;top:0;z-index:2;font-size:12px}tbody th{white-space:nowrap;position:sticky;left:0;background:white;z-index:1;border-right:1px solid var(--line)}tbody tr:hover td,tbody tr:hover th{background:#f7faff}small{display:block;font-size:11px;color:var(--muted);margin-top:5px;max-width:220px}a{color:#2059ac;text-underline-offset:3px}strong{font-variant-numeric:tabular-nums;font-size:15px}.pill{display:inline-block;border-radius:5px;padding:4px 8px;white-space:nowrap;font-size:11px;font-weight:650}.yes{background:#e2f3eb;color:#205b40}.unknown{background:#fff1d6;color:#785414}.notes{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:22px}.note{background:white;border:1px solid var(--line);border-radius:10px;padding:20px}.note h2{font-size:15px;margin:0 0 8px}.note p{margin:7px 0}code{font:12px ui-monospace,monospace;overflow-wrap:anywhere}.empty{display:none;padding:20px}@media(max-width:700px){main{padding:24px 16px}header{display:block}.stamp{text-align:left}.notes{grid-template-columns:1fr}.toolbar{align-items:start;flex-direction:column}}@media print{.table-wrap{max-height:none;overflow:visible}table{min-width:0;font-size:9px}th,td{padding:6px}thead th,tbody th{position:static}.toolbar{display:none}main{padding:0}}
.app-label { display: inline-flex; align-items: center; gap: 9px; }
.app-label img { flex: none; object-fit: contain; }
.listing-status { display: inline-flex; align-items: center; gap: 6px; white-space: normal; }
.listing-status::before { content: ""; width: 7px; height: 7px; flex: none; border-radius: 50%; background: currentColor; }
.listing-status.live { background: #e2f3eb; color: #205b40; }
.listing-status.pending { background: #fff1d6; color: #785414; }
.listing-status.neutral { background: #eaf0f7; color: #43566b; }
.listing-status.unavailable { background: #fbe8e8; color: #8a3030; }
</style></head><body><main>
<header><div><div class="eyebrow">Dev Notepads / Internal status</div><h1>One view of every Notepad.</h1><p>Development versions, Microsoft Store package versions, product sites, and shared features across the ten apps.</p></div><div class="stamp">Generated ''' + escape(data["generatedAt"]) + '''<br>Store market: GB · language: en-GB</div></header>
<div class="toolbar"><label>Find an app <input id="search" type="search" placeholder="Filter Notepads…"></label><a href="notepad-analytics.html">Store analytics dashboard</a><span>10 apps · ''' + str(verified) + ''' Store versions verified this refresh</span></div>
<div class="table-wrap"><table><caption>Partner Center shows listing and submission status. Feature columns describe local source code.</caption><thead><tr><th scope="col">Application</th><th scope="col">Version developed</th><th scope="col">Store listing status</th><th scope="col">Version in Store</th><th scope="col">Product site</th>''' + headings + '</tr></thead><tbody>' + ''.join(rows) + '''</tbody></table><p class="empty" id="empty">No matching apps.</p></div>
<section class="notes"><div class="note"><h2>How to read this table</h2><p>Developed is the release number in each app’s VERSION file. The Store column displays the corresponding three-part release format and the exact published package version when verified.</p><p>Store = highest matching package version returned by Microsoft's public catalogue for GB. Rollouts, device eligibility and other markets can differ. A failed check retains the last known value and its original timestamp; “Unverified” does not mean unpublished.</p></div>
<div class="note"><h2>Keep it current</h2><p>From this folder run <code>python refresh-status.py</code>, then reload this page. It refreshes versions, source-feature detections and the live Store catalogue. Use <code>--offline</code> to refresh local evidence only.</p><p>No builds, installs, submissions or version increments are performed. This is a generated snapshot, not a background monitor. Files stay at the repository root, outside the public <code>docs/</code> site.</p><p>Suggested future columns: theme support, accessibility review, import/export, installer coverage and smoke-test status. Add these once each has a repeatable check.</p></div></section>
</main><script>
document.getElementById('search').addEventListener('input', e => {let count=0;document.querySelectorAll('tbody tr').forEach(row=>{row.hidden=!row.dataset.name.includes(e.target.value.trim().toLowerCase());if(!row.hidden)count++;});document.getElementById('empty').style.display=count?'none':'block';});
</script></body></html>'''


def render_analytics(data):
    columns = (
        ("Lifetime acquisitions", "lifetimeAcquisitions", "summary"),
        ("Installs · last month", "installsLastMonth", "acquisitions"),
        ("Sessions · last 30 days", "sessions30Days", "summary"),
        ("Avg. engagement · last 30 days", "averageEngagementMinutes", "summary"),
        ("Monthly active devices", "monthlyActiveDevices", "summary"),
    )
    rows = []
    for app in data["apps"]:
        product = app["productId"]
        partner = app.get("partner", {})
        metrics = partner.get("analytics", {})
        cells = []
        for _, key, report in columns:
            value = metrics.get(key)
            if value is None:
                cells.append('<td class="missing">—</td>')
                continue
            label = f"{value:,}" + (" min" if key == "averageEngagementMinutes" else "")
            url = f"https://partner.microsoft.com/en-us/dashboard/insights/analytics/store/{report}?productId={product}"
            cells.append(f"<td>{link(url, label)}</td>")
        rows.append(f'<tr><th scope="row">{escape(app["name"])} Notepad</th><td>{escape(partner.get("listing", "Not checked"))}</td>{"".join(cells)}</tr>')
    headings = "".join(f'<th scope="col">{escape(label)}</th>' for label, _, _ in columns)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Notepad Store analytics</title>
<style>
body {{ margin: 0; background: #f3f6fa; color: #172b42; font: 15px/1.6 system-ui, sans-serif; }}
main {{ max-width: 1250px; margin: auto; padding: 32px 24px; }}
a {{ color: #2059ac; text-underline-offset: 3px; }}
h1 {{ margin: 12px 0 0; }}
p {{ max-width: 78ch; }}
.table-wrap {{ overflow: auto; border: 1px solid #dce4ec; border-radius: 12px; background: white; }}
table {{ width: 100%; min-width: 850px; border-collapse: collapse; text-align: left; }}
th, td {{ padding: 13px 15px; border-bottom: 1px solid #dce4ec; }}
thead {{ background: #eaf0f7; }}
td {{ font-variant-numeric: tabular-nums; }}
.missing {{ color: #52667b; }}
</style></head><body><main>
<nav><a href="notepad-status.html">App and release status</a></nav>
<h1>Notepad Store analytics</h1>
<p>Partner Center snapshot checked {escape(data.get("partnerCheckedOn") or "on an unknown date")}. Select a value to open its source report.</p>
<div class="table-wrap"><table aria-label="Store analytics by Notepad app">
<thead><tr><th scope="col">App</th><th scope="col">Store status</th>{headings}</tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<p>A dash means there is no verified figure in this snapshot. A zero is a reported value. Installs count devices that completed installation in the selected period. Acquisitions count licences obtained.</p>
<p>Refresh the recorded Partner Center figures in <code>partner-center-snapshot.json</code>, then run <code>python refresh-status.py</code> to regenerate both pages.</p>
</main></body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--workspace", type=Path, default=ROOT.parent)
    args = parser.parse_args()
    cache_path = ROOT / "notepad-status.json"
    previous = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {"apps": []}
    old = {app["name"]: app["store"] for app in previous["apps"]}
    snapshot_path = ROOT / "partner-center-snapshot.json"
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8")) if snapshot_path.exists() else {}

    def collect(item):
        name, relative, product = item
        return {"name": name, "site": f"https://{name.lower()}notepad.com/",
                "productId": product,
                "partnerUrl": f"https://partner.microsoft.com/en-us/dashboard/products/{product}/overview",
                "partner": snapshot.get("products", {}).get(product, {}),
                "storeUrl": f"https://apps.microsoft.com/detail/{product}",
                "local": local_status(name, relative, args.workspace.resolve()),
                "store": store_status(name, product, old.get(name, {}), args.offline)}

    with ThreadPoolExecutor(max_workers=5) as pool:
        apps = list(pool.map(collect, APPS))
    data = {"generatedAt": now(), "partnerCheckedOn": snapshot.get("checkedOn"), "apps": apps}
    html = render(data)
    for target, contents in [(cache_path, json.dumps(data, indent=2) + "\n"),
                             (ROOT / "notepad-status.html", html),
                             (ROOT / "notepad-analytics.html", render_analytics(data))]:
        temporary = target.with_suffix(target.suffix + ".tmp")
        temporary.write_text(contents, encoding="utf-8")
        temporary.replace(target)
    for app in apps:
        print(f'{app["name"]:8} developed={app["local"]["developed"]} store={app["store"].get("version")} ({app["store"]["refreshStatus"]})')
    print(f"Updated {ROOT / 'notepad-status.html'}")


if __name__ == "__main__":
    main()
