#!/usr/bin/env python3
"""Post Slack or Teams alerts for new suspicious domains (WHOIS Data Center NRD feed).

  export WDC_API_KEY=YOUR_API_KEY
  export WEBHOOK_URL=https://hooks.slack.com/services/...
  python3 domain_alert_bot.py --keyword paypal --keyword mybrand
"""
import argparse, csv, datetime as dt, io, json, os, sys, urllib.parse, urllib.request, zipfile

_opener = urllib.request.build_opener()
_opener.addheaders = [("User-Agent", "wdc-domain-alert-bot/0.1")]
urllib.request.install_opener(_opener)

NRD = "https://api.whoisdatacenter.com/v4/download/nrd"


def fetch(api_key, day):
    url = NRD + "?" + urllib.parse.urlencode({"apiKey": api_key, "date": day})
    with urllib.request.urlopen(url, timeout=120) as r:
        blob = r.read()
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for name in z.namelist():
            with z.open(name) as f:
                yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8", errors="replace"))


def match(rows, keywords):
    for r in rows:
        dom = (r.get("domain_name") or "").lower()
        if any(k in dom for k in keywords):
            yield dom, r.get("domain_registrar_name") or "unknown registrar"


def post(webhook, text):
    # Slack and Teams incoming webhooks both accept {"text": ...}
    req = urllib.request.Request(webhook, json.dumps({"text": text}).encode(), {"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=30).close()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--keyword", action="append", required=True, help="word to watch (repeatable)")
    p.add_argument("--date", help="YYYY-MM-DD (default: yesterday, UTC)")
    p.add_argument("--limit", type=int, default=50, help="most domains listed in one message")
    p.add_argument("--dry-run", action="store_true", help="print instead of posting")
    a = p.parse_args()
    key, webhook = os.environ.get("WDC_API_KEY"), os.environ.get("WEBHOOK_URL")
    if not key or not (webhook or a.dry_run):
        sys.exit("Set WDC_API_KEY and WEBHOOK_URL (or use --dry-run)")
    day = a.date or (dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)).isoformat()
    words = [k.strip().lower() for k in a.keyword if k.strip()]
    if not words:
        sys.exit("Keyword is empty")
    hits = list(match(fetch(key, day), words))
    if not hits:
        print(f"{day}: no matches")
        return
    lines = [f"- {d.replace('.', '[.]')} ({reg})" for d, reg in hits[:a.limit]]
    if len(hits) > a.limit:
        lines.append(f"... and {len(hits) - a.limit} more")
    text = f"{len(hits)} new domains to check ({day}):\n" + "\n".join(lines)
    print(text) if a.dry_run else post(webhook, text)


if __name__ == "__main__":
    main()
