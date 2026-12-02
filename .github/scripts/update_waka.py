"""Write last-7-days WakaTime coding time (by language) between the waka markers in README.md,
and the same numbers to waka.json for arashmparsa.github.io.

Source = WakaTime's public "Languages (Bar)" JSON embeddable (no secret needed; WakaTime API keys
only work inside editor plugins). WakaTime refreshes it daily. Skips quietly when there is no data yet."""
import json, re, sys, urllib.request

SHARE_URL = ("https://wakatime.com/share/@e5f87284-9f5e-4aa2-b669-833a01216bb8/"
             "f6646f74-4b1a-4861-a91d-b0570fdc1de1.json")
req = urllib.request.Request(SHARE_URL, headers={
    "User-Agent": "profile-readme-waka/1.0 (+https://github.com/arashmparsa/arashmparsa)",
    "Accept": "application/json"})
rows = json.load(urllib.request.urlopen(req, timeout=60)).get("data") or []


def secs(l):
    if "total_seconds" in l:
        return float(l["total_seconds"])
    return float(l.get("hours", 0)) * 3600 + float(l.get("minutes", 0)) * 60


def human(s):
    h, m = int(s // 3600), int(s % 3600 // 60)
    return f"{h} hrs {m} mins" if h else f"{m} mins"


langs = [l for l in rows if secs(l) >= 60 and l.get("name") != "Other"][:12]
if not langs:
    print("no activity yet; skipping"); sys.exit(0)
total = sum(secs(l) for l in rows)


def bar(pct, width=25):
    full = int(pct / 100 * width)
    return "█" * full + "░" * (width - full)


w = max(len(l["name"]) for l in langs)
lines = ["#### Coding time this week (WakaTime)", "", "```text", f"Last 7 days · total {human(total)}", ""]
lines += [f"{l['name']:<{w}}  {l.get('text') or human(secs(l)):<16} {bar(l['percent'])}  {l['percent']:5.1f} %"
          for l in langs]
lines += ["```"]
p = "README.md"; old = open(p, encoding="utf-8").read()
new, n = re.subn(r"(?s)(<!--START_SECTION:waka-->).*?(<!--END_SECTION:waka-->)",
                 lambda m: m[1] + "\n" + "\n".join(lines) + "\n" + m[2], old)
if n != 1:
    sys.exit("expected exactly one waka section")
summary = {"range": "Last 7 days", "total": human(total),
           "languages": [{"name": l["name"], "text": l.get("text") or human(secs(l)),
                          "percent": round(float(l["percent"]), 2)} for l in langs]}
open("waka.json", "w", encoding="utf-8").write(json.dumps(summary, indent=1) + chr(10))
if new != old:
    open(p, "w", encoding="utf-8").write(new); print("README updated")
