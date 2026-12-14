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


def streams(page):
    """[(video_id, live, title)] read from a channel's /streams page."""
    m = re.search(r"ytInitialData\s*=\s*(\{.*?\});\s*</script>", page, re.S)
    if not m:
        return []
    out = []

    def walk(node):
        if isinstance(node, list):
            for x in node:
                walk(x)
        elif isinstance(node, dict):
            v = node.get("lockupViewModel") or node.get("videoRenderer")
            if not v:
                for x in node.values():
                    walk(x)
                return
            raw = json.dumps(v, separators=(",", ":"))
            live = "THUMBNAIL_OVERLAY_BADGE_STYLE_LIVE" in raw or '"style":"LIVE"' in raw
            try:
                title = v["metadata"]["lockupMetadataViewModel"]["title"]["content"]
            except KeyError:
                title = "".join(r.get("text", "") for r in v.get("title", {}).get("runs", []))
            vid = v.get("contentId") or v.get("videoId")
            if vid:
                out.append((vid, live, title))

    walk(json.loads(m.group(1)))
    return out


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


def read(handle):
    return streams(fetch(f"https://www.youtube.com/{handle}/streams"))


def check(topic, sent):
    """One pass over every channel. Returns the names that could not be read."""
    broken = []
    for firm, handle in CHANNELS.items():
        try:
            found = read(handle)
            print(f"{firm}: {len(found)} streams listed, {sum(x[1] for x in found)} live")
            if not found:
                broken.append(firm)
            for vid, live, title in found:
                link = f"https://youtu.be/{vid}"
                if live and link not in sent:
                    notify(topic, f"LIVE: {firm}", title or "Stream started", link)
                    sent.add(link)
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
    if test:  # a channel that streams around the clock, to prove live detection works here
        print("self-check @NASA live:", sum(x[1] for x in read("@NASA")))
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
