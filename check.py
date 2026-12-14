#!/usr/bin/env python3
"""Push a phone notification when a watched YouTube channel is actually live."""
import json, os, re, sys, time, urllib.request

CHANNELS = {
    "Lucid Trading": "@LucidTradingYT",
    "My Funded Futures": "@MyFundedFuturesPropFirm",
    "Hyperprop": "@HyperpropTV",
}
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9", "Cookie": "SOCS=CAI"}


def fetch(url, data=None, headers=UA):
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def video_ids(page, limit=4):
    found = re.findall(r'"(?:videoId|contentId)":"([\w-]{11})"', page)
    return list(dict.fromkeys(found))[:limit]


def status(page):
    """(readable, live, title). readable is False for bot-check or consent pages."""
    live = re.search(r'"isLiveNow":(true|false)', page)
    upcoming = re.search(r'"isUpcoming":true', page)
    title = re.search(r'<meta name="title" content="([^"]*)"', page)
    readable = bool(live or upcoming or '"videoDetails"' in page and '"lengthSeconds"' in page)
    return readable, bool(live and live.group(1) == "true"), title.group(1) if title else ""


def already_sent(topic):
    """Video links sent in the last 12 hours, read back from ntfy."""
    try:
        lines = fetch(f"https://ntfy.sh/{topic}/json?poll=1&since=12h").splitlines()
        return {json.loads(l).get("click", "") for l in lines if l.strip()}
    except Exception as e:
        print("history unavailable:", e)
        return set()


def notify(topic, title, message, click=None):
    body = {"topic": topic, "title": title, "message": message, "priority": 4}
    if click:
        body["click"] = click
    fetch("https://ntfy.sh/", json.dumps(body).encode(), {"Content-Type": "application/json"})


def check(topic, sent):
    """One pass over every channel. Returns the names that could not be read."""
    broken = []
    for firm, handle in CHANNELS.items():
        try:
            ids = video_ids(fetch(f"https://www.youtube.com/{handle}/streams"))
            readable = 0
            for vid in ids:
                ok, live, title = status(fetch(f"https://www.youtube.com/watch?v={vid}"))
                readable += ok
                link = f"https://youtu.be/{vid}"
                print(f"{firm} {vid} readable={ok} live={live}")
                if live and link not in sent:
                    notify(topic, f"LIVE: {firm}", title or "Stream started", link)
                    sent.add(link)
            if not readable:
                broken.append(firm)
        except Exception as e:
            print(f"{firm}: {e}")
            broken.append(firm)
    return broken


def main():
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        sys.exit("NTFY_TOPIC is not set")
    minutes = float(os.environ.get("WINDOW_MINUTES") or 40)
    test = os.environ.get("TEST") == "true"
    end = time.time() + minutes * 60
    sent = already_sent(topic)
    ever_read = set()
    while True:
        broken = check(topic, sent)
        ever_read |= set(CHANNELS) - set(broken)
        if test or time.time() >= end:
            break
        time.sleep(90)
    failed = [c for c in CHANNELS if c not in ever_read]
    if test:
        notify(topic, "Stream alerts test", "Readable: " + (", ".join(ever_read) or "none"))
    if failed:
        notify(topic, "Stream alerts problem", "Could not read: " + ", ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
