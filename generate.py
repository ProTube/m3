import json
import os

CONFIG_FILE = "channels.json"
OUT_DIR = "streams"
MASTER_M3U = "playlist.m3u"

def main():
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    portal_base = cfg["portal_base"].rstrip("/")
    mac = cfg["mac"].strip()
    ext = cfg.get("extension", "m3u8").strip()
    bandwidth = cfg.get("bandwidth", "5550000")
    raw_base = cfg["github_raw_base"].rstrip("/")

    os.makedirs(OUT_DIR, exist_ok=True)

    m3u_lines = ["#EXTM3U"]

    for ch in cfg["channels"]:
        tvg_id = ch.get("id", ch["stream_id"])
        stream_id = ch["stream_id"]
        name = ch["name"]
        group = ch.get("group", "Live")
        logo = ch.get("logo", "")

        # Individual .m3u8 master playlist file
        stream_url = f"{portal_base}?mac={mac}&stream={stream_id}&extension={ext}"
        m3u8_content = (
            "#EXTM3U\n"
            "#EXT-X-VERSION:3\n"
            f"#EXT-X-STREAM-INF:PROGRAM-ID=1,BANDWIDTH={bandwidth}\n"
            f"{stream_url}\n"
        )

        file_path = os.path.join(OUT_DIR, f"{stream_id}.m3u8")
        with open(file_path, "w", encoding="utf-8") as out:
            out.write(m3u8_content)

        # Entry in main playlist.m3u
        raw_link = f"{raw_base}/{stream_id}.m3u8"
        m3u_lines.append(
            f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{name}" tvg-logo="{logo}" group-title="{group}",{name}'
        )
        m3u_lines.append(raw_link)

    with open(MASTER_M3U, "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines) + "\n")

    print(f"Generated {len(cfg['channels'])} .m3u8 files and {MASTER_M3U}")

if __name__ == "__main__":
    main()
