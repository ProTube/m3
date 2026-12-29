import os
import re
import time
import urllib.parse
import urllib.request
import json

# Apna config yahan set karo
PORTAL_URL = "http://line.mag7070.eu:80/c/"
PLAY_BASE = "http://line.mag7070.eu:80/play/live.php"
MAC = "00:1B:79:39:03:73"
SERIAL = ""
DEVICE_ID = ""
DEVICE_ID2 = ""
BANDWIDTH = "5550000"
EXTENSION = "m3u8"

# Apne GitHub repo ka raw URL
GITHUB_RAW_BASE = "https://raw.githubusercontent.com/ProTube/m3/refs/heads/main/streams"

OUT_DIR = "streams"
MASTER_M3U = "playlist.m3u"
UA = "Mozilla/5.0 (QtEmbedded; U; Linux; C) AppleWebKit/533.3 (KHTML, like Gecko) MAG200 stbapp ver: 2 rev: 250 Safari/533.3"

def build_api_base(portal_url):
    clean = portal_url.strip().rstrip("/")
    if clean.endswith("/c"):
        clean = clean[:-2]
    if clean.endswith("/server/load.php"):
        return clean
    if "/stalker_portal/" in clean:
        idx = clean.index("/stalker_portal/") + len("/stalker_portal/")
        return clean[:idx] + "server/load.php"
    return clean + "/server/load.php"

def stalker_get(url, token=None):
    headers = {
        "User-Agent": UA,
        "X-User-Agent": "Model: MAG250; Link: Ethernet",
        "Cookie": f"mac={urllib.parse.quote(MAC)}; stb_lang=en; timezone=Europe%2FLondon",
        "Referer": PORTAL_URL,
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")

def stalker_auth(api_base):
    hs_url = f"{api_base}?type=stb&action=handshake&token=&JsHttpRequest=1-xml"
    hs_data = json.loads(stalker_get(hs_url))
    token = hs_data.get("js", {}).get("token", "")
    if not token:
        raise RuntimeError("Handshake failed: token nahi mila")

    # Optional profile call
    try:
        ver = "ImageDescription: 0.2.18-r23-250; PORTAL version: 5.6.2; API Version: JS API version: 343"
        ts = int(time.time())
        profile_url = (
            f"{api_base}?type=stb&action=get_profile&hd=1"
            f"&sn={urllib.parse.quote(SERIAL)}"
            f"&device_id={urllib.parse.quote(DEVICE_ID)}"
            f"&device_id2={urllib.parse.quote(DEVICE_ID2)}"
            f"&stb_type=MAG250&client_type=STB&timestamp={ts}"
            f"&ver={urllib.parse.quote(ver)}&token={urllib.parse.quote(token)}&JsHttpRequest=1-xml"
        )
        p_data = json.loads(stalker_get(profile_url, token))
        token = p_data.get("js", {}).get("token", token) or token
    except Exception:
        pass
    return token

def extract_stream_id(cmd, fallback_id):
    m = re.search(r"(?:stream=|/live/\w+/\w+/|/)(\d+)(?:\.\w+|&|$)", cmd)
    return m.group(1) if m else str(fallback_id)

def main():
    api_base = build_api_base(PORTAL_URL)
    token = stalker_auth(api_base)

    # Genres fetch
    genre_map = {}
    try:
        g_url = f"{api_base}?type=itv&action=get_genres&token={urllib.parse.quote(token)}&JsHttpRequest=1-xml"
        g_json = json.loads(stalker_get(g_url, token))
        for g in g_json.get("js", []):
            genre_map[str(g.get("id", ""))] = g.get("title", "Live Channels")
    except Exception:
        pass

    # All channels fetch
    ch_url = f"{api_base}?type=itv&action=get_all_channels&token={urllib.parse.quote(token)}&JsHttpRequest=1-xml"
    ch_json = json.loads(stalker_get(ch_url, token))
    js_data = ch_json.get("js", {})
    channels = js_data if isinstance(js_data, list) else js_data.get("data", [])

    if not channels:
        raise RuntimeError("Portal se koi channel nahi mila")

    os.makedirs(OUT_DIR, exist_ok=True)
    m3u_lines = ["#EXTM3U"]
    count = 0

    for ch in channels:
        ch_id = str(ch.get("id", ch.get("ch_id", count + 1)))
        name = (ch.get("name") or f"Channel {count + 1}").replace("\n", " ").strip()
        group = genre_map.get(str(ch.get("tv_genre_id", "")), "Live Channels").replace('"', "'")
        logo = (ch.get("logo") or "").replace('"', "")
        cmd = ch.get("cmd", "")
        stream_id = extract_stream_id(cmd, ch_id)

        stream_url = f"{PLAY_BASE}?mac={MAC}&stream={stream_id}&extension={EXTENSION}"
        m3u8_content = (
            "#EXTM3U\n"
            "#EXT-X-VERSION:3\n"
            f"#EXT-X-STREAM-INF:PROGRAM-ID=1,BANDWIDTH={BANDWIDTH}\n"
            f"{stream_url}\n"
        )

        with open(os.path.join(OUT_DIR, f"{stream_id}.m3u8"), "w", encoding="utf-8") as f:
            f.write(m3u8_content)

        raw_link = f"{GITHUB_RAW_BASE.rstrip('/')}/{stream_id}.m3u8"
        m3u_lines.append(
            f'#EXTINF:-1 tvg-id="{ch_id}" tvg-name="{name}" tvg-logo="{logo}" group-title="{group}",{name}'
        )
        m3u_lines.append(raw_link)
        count += 1

    with open(MASTER_M3U, "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines) + "\n")

    print(f"Done! {count} channels aur .m3u8 files generate ho gayi.")

if __name__ == "__main__":
    main()
