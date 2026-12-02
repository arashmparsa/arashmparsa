"""Write last-7-days WakaTime coding time (by language) between the waka markers in README.md.
Skips quietly (no change) when WAKATIME_API_KEY is not set or there is no activity yet."""
import base64, json, os, re, sys, urllib.error, urllib.request

key = os.environ.get("WAKATIME_API_KEY", "").strip()
if not key:
    print("WAKATIME_API_KEY not set; skipping"); sys.exit(0)
req = urllib.request.Request("https://wakatime.com/api/v1/users/current/stats/last_7_days",
                             headers={"Authorization": "Basic " + base64.b64encode(key.encode()).decode(),
                                      "User-Agent": "profile-readme-waka/1.0 (+https://github.com/arashmparsa/arashmparsa)",
                                      "Accept": "application/json"})
try:
    resp = urllib.request.urlopen(req, timeout=60)
except urllib.error.HTTPError as e:
    sys.exit(f"WakaTime API returned HTTP {e.code}: {e.read()[:300]!r}")
if resp.status == 202:  # stats still being computed (new account)
    print("stats not ready yet (202); skipping"); sys.exit(0)
data = json.load(resp)["data"]
langs = [l for l in data.get("languages", []) if l.get("total_seconds", 0) >= 60 and l["name"] != "Other"][:12]
if not langs:
    print("no activity yet; skipping"); sys.exit(0)

def bar(pct, width=25):
    full = int(pct / 100 * width)
    return "█" * full + "░" * (width - full)

w = max(len(l["name"]) for l in langs)
lines = ["#### Coding time this week (WakaTime)", "", "```text",
         f"{data.get('human_readable_range', 'Last 7 days')} · total {data.get('human_readable_total', '')}", ""]
lines += [f"{l['name']:<{w}}  {l['text']:<16} {bar(l['percent'])}  {l['percent']:5.1f} %" for l in langs]
lines += ["```"]
p = "README.md"; old = open(p, encoding="utf-8").read()
new, n = re.subn(r"(?s)(<!--START_SECTION:waka-->).*?(<!--END_SECTION:waka-->)",
                 lambda m: m[1] + "\n" + "\n".join(lines) + "\n" + m[2], old)
if n != 1:
    sys.exit("expected exactly one waka section")
# Same numbers as JSON for arashmparsa.github.io (fetched from raw.githubusercontent.com).
summary = {"range": data.get("human_readable_range", "Last 7 days"),
           "total": data.get("human_readable_total", ""),
           "languages": [{"name": l["name"], "text": l["text"], "percent": round(l["percent"], 2)} for l in langs]}
open("waka.json", "w", encoding="utf-8").write(json.dumps(summary, indent=1) + chr(10))
if new != old:
    open(p, "w", encoding="utf-8").write(new); print("README updated")
