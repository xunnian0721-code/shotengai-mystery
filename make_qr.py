"""生成谜解用的二维码。
用法：python make_qr.py https://你的网址/    （网址是网页部署后的地址）
结果：qr 文件夹里每个店一张 PNG，加一张 qr_sheet.html 可一次打印。
"""
import sys, json, re, html, subprocess
from pathlib import Path
import qrcode
from qrcode.constants import ERROR_CORRECT_Q
from PIL import Image, ImageDraw, ImageFont

here = Path(__file__).parent
# story.js 是 JavaScript，交给 Node 读出来再转成 JSON（顺便检查文件有没有写坏）
js = ("const fs=require('fs');global.window={};eval(fs.readFileSync(process.argv[1],'utf8'));"
      "process.stdout.write(JSON.stringify(window.STORY))")
r = subprocess.run(["node", "-e", js, str(here / "story.js")], capture_output=True, encoding="utf-8")
if r.returncode != 0:
    sys.exit("story.js 读取失败，可能是文字里多了反引号或少了逗号：\n" + r.stderr[-600:])
story = json.loads(r.stdout)

if len(sys.argv) < 2:
    sys.exit("请给出网页地址，例如：python make_qr.py https://example.github.io/shotengai/")
base = sys.argv[1].rstrip("/")
if not base.endswith(".html"):
    base += "/"
base = base + "index.html" if base.endswith("/") else base

out = here / "qr"
out.mkdir(exist_ok=True)
for f in out.glob("*.png"):
    f.unlink()

def font(size):
    for p in (r"C:\Windows\Fonts\meiryo.ttc", r"C:\Windows\Fonts\msgothic.ttc"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()

rows = []
for i, s in enumerate(story["steps"], 1):
    url = f"{base}?k={s['id']}"
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_Q, box_size=12, border=3)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    w, h = img.size
    canvas = Image.new("RGB", (w, h + 70), "white")
    canvas.paste(img, (0, 0))
    d = ImageDraw.Draw(canvas)
    label = f"{story['title']}  {i}"
    f = font(22)
    d.text(((w - d.textlength(label, font=f)) / 2, h + 4), label, fill="black", font=f)
    shop = re.sub(r"[\\/:*?\"<>|「」]", "", s["shop"])
    name = f"{i:02d}_{shop}.png"
    canvas.save(out / name)
    rows.append((i, s["shop"], name, url))
    print(f"{name}  ->  {url}")

cells = "".join(
    f'<div class="c"><img src="qr/{html.escape(n)}"><div>№{i} {html.escape(shop)}（貼る場所）</div></div>'
    for i, shop, n, _ in rows)
(here / "qr_sheet.html").write_text(
    '<!DOCTYPE html><meta charset="utf-8"><title>QR一覧</title>'
    '<style>body{font-family:Meiryo,sans-serif}.c{display:inline-block;width:46%;margin:1%;text-align:center;'
    'page-break-inside:avoid}.c img{width:80%}</style>' + cells, encoding="utf-8")
print("\n已生成", len(rows), "张二维码，打印用：qr_sheet.html")
