#!/usr/bin/env python3
"""日本語フォント6択を Google Fonts 公式リポジトリから取得する。

6書体とも SIL OFL 1.1 で再配布可だが、ttf は容量が大きい（計約26MB）ため
リポジトリには同梱せず、このスクリプトで assets/fonts/ に落とす。
使い方: python3 assets/fonts/fetch_fonts.py
"""
import pathlib
import urllib.request

BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONTS = {
    "ZenMaruGothic-Black.ttf": "zenmarugothic/ZenMaruGothic-Black.ttf",
    "RocknRollOne-Regular.ttf": "rocknrollone/RocknRollOne-Regular.ttf",
    "YuseiMagic-Regular.ttf": "yuseimagic/YuseiMagic-Regular.ttf",
    "KaiseiDecol-Bold.ttf": "kaiseidecol/KaiseiDecol-Bold.ttf",
    "ShipporiMincho-Bold.ttf": "shipporimincho/ShipporiMincho-Bold.ttf",
    "ZenKurenaido-Regular.ttf": "zenkurenaido/ZenKurenaido-Regular.ttf",
}

def main() -> None:
    here = pathlib.Path(__file__).resolve().parent
    for name, rel in FONTS.items():
        dest = here / name
        if dest.exists() and dest.stat().st_size > 100_000:
            print(f"skip {name}")
            continue
        print(f"fetch {name}")
        req = urllib.request.Request(
            BASE + rel, headers={"User-Agent": "Mozilla/5.0 (reelkit fetch_fonts)"})
        with urllib.request.urlopen(req) as resp, open(dest, "wb") as f:
            f.write(resp.read())
    print("done")

if __name__ == "__main__":
    main()
