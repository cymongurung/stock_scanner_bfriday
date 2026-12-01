"""Find The Deal website photos for each style and write images.csv (vpn,url).

Run on your PC (needs internet), in the same folder as the Excel file:
    python fetch_images.py naya_calculation.xlsx FOOTWEAR
Use ALL instead of FOOTWEAR for every category (takes much longer).
Safe to stop and run again: styles already found are skipped.
Then put images.csv next to index.html in your GitHub repo.
"""
import sys, re, time, html, pathlib, urllib.request, urllib.parse
import pandas as pd

SRC = sys.argv[1] if len(sys.argv) > 1 else "naya_calculation.xlsx"
CAT = (sys.argv[2] if len(sys.argv) > 2 else "FOOTWEAR").upper()
OUT = pathlib.Path(__file__).with_name("images.csv")
IMG = r"https://www\.thedealoutlet\.com/dw/image/v2/[^\"'\s<>)]+?/images/\d{12}_1\.jpg(?:\?[^\"'\s<>)]*)?"
OG = re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\'](' + IMG + r')["\']', re.I)
ANY = re.compile(IMG)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}

def image_from(page):
    m = OG.search(page) or ANY.search(page)
    if not m:
        return None
    u = html.unescape(m.group(1) if m.re is OG else m.group(0))
    return re.sub(r"\?.*$", "", u) + "?sw=669&sh=1124"

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
        return r.read().decode("utf-8", "replace")

done = {}
if OUT.exists():
    for line in OUT.read_text(encoding="utf-8").splitlines():
        p = line.split(",", 1)
        if len(p) == 2 and p[1].startswith("http"):
            done[p[0]] = p[1]

df = pd.read_excel(SRC, dtype=str).dropna(subset=["Primary VPN", "Item No."])
if CAT != "ALL":
    df = df[df["Subclass"].str.upper() == CAT]
groups = {v: sorted(g["Item No."]) for v, g in df.groupby("Primary VPN") if "," not in v}
print(f"{len(groups)} styles to check, {len(done)} already done")

found = miss = 0
for n, (vpn, items) in enumerate(groups.items(), 1):
    if vpn in done:
        continue
    url = None
    for item in items[:4]:
        try:
            url = image_from(get("https://www.thedealoutlet.com/ae-en/search?q=" + urllib.parse.quote(item)))
        except Exception as e:
            print("  error:", item, e)
        time.sleep(0.6)
        if url:
            break
    if url:
        done[vpn] = url; found += 1
        with OUT.open("a", encoding="utf-8") as fh:
            fh.write(f"{vpn},{url}\n")
    else:
        miss += 1
    print(f"[{n}/{len(groups)}] {vpn}: {'ok' if url else 'no photo found'}")
print(f"Finished. Found {found}, not found {miss}. File: {OUT}")
