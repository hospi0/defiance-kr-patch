# -*- coding: utf-8 -*-
"""지역 이름판(512×96 32비트) 한글 그림 — 원본 글자 전부 지우고(알파 0) 한글을 원래 글자 띠 위치·높이로.
꼴: 나눔명조 ExtraBold · 몸통 = 원본 밝은 몸통의 단색(밝기 상위 중앙값) · 테두리 1.2 px = 원본 테두리 색조(중간 밝기 중앙값) · 바깥 어두운 외곽 · 4배 초과 표본 AA.
data/area_ko.tsv → work/area/kr/<항목>.png(미리보기) · build() → {항목: raw}"""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import tex32, bigfile3
FONT = r'C:\claude\utils\font\nanum-myeongjo\NanumMyeongjoExtraBold.ttf'
SS = 4
def rows():
    out = []
    for l in open(os.path.join(ROOT, 'data/area_ko.tsv'), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        p = l.rstrip('\n').split('\t'); out.append((int(p[0]), p[1:]))
    return out
def bands(al):
    ys = np.nonzero(al.max(1) > 40)[0]; grp = []; s = ys[0]; prev = ys[0]
    for y in ys[1:]:
        if y > prev + 2: grp.append((s, prev)); s = y
        prev = y
    grp.append((s, prev)); return grp
def colors(img):
    a = img[..., 3] > 100; rgb = img[..., :3][a].astype(float); lum = rgb.mean(1)
    body = np.median(rgb[lum >= np.percentile(lum, 80)], 0)
    rim = np.median(rgb[(lum >= np.percentile(lum, 25)) & (lum <= np.percentile(lum, 50))], 0)
    return body, rim
def text_mask(s, px):
    f = ImageFont.truetype(FONT, px * SS); x0, y0, x1, y1 = f.getbbox(s)
    im = Image.new('L', (x1 - x0 + 16 * SS, y1 - y0 + 16 * SS), 0)
    sw = max(1, int(px * SS * 0.015))
    ImageDraw.Draw(im).text((8 * SS - x0, 8 * SS - y0), s, font=f, fill=255, stroke_width=sw, stroke_fill=255)
    return im, (y1 - y0) / SS
def render(i, lines, d):
    img = tex32.decode(d).astype(float); al = img[..., 3]
    body, rim = colors(tex32.decode(d)); bs = bands(al)
    out = np.zeros((96, 512, 4), float)
    big = bs[0]; small = bs[1] if len(bs) > 1 and len(lines) > 1 else None
    specs = [(lines[0], big)] + ([(lines[1], small)] if small else [])
    W = np.zeros((96 * SS, 512 * SS), float)
    for s, (y0, y1) in specs:
        h = y1 - y0 + 1; target = h * (1.25 if (y0, y1) == small else 1.12)
        px = int(round(target * 1.15))
        m, ih = text_mask(s, px)
        sc = target / ih; m = m.resize((int(m.width * sc), int(m.height * sc)), Image.LANCZOS)
        if m.width > 500 * SS: m = m.resize((500 * SS, int(m.height * 500 * SS / m.width)), Image.LANCZOS)
        mm = np.asarray(m, float) / 255
        cy = (y0 + y1 + 1) / 2 * SS; x = (512 * SS - mm.shape[1]) // 2; y = int(cy - mm.shape[0] / 2)
        W[y:y + mm.shape[0], x:x + mm.shape[1]] = np.maximum(W[y:y + mm.shape[0], x:x + mm.shape[1]], mm)
    Wi = Image.fromarray((W * 255).astype(np.uint8))
    inner = np.asarray(Wi.filter(ImageFilter.MinFilter(int(1.3 * SS) * 2 + 1)), float) / 255   # 몸통(테두리 안쪽)
    outer = np.asarray(Wi.filter(ImageFilter.MaxFilter(SS * 2 + 1)).filter(ImageFilter.GaussianBlur(SS)), float) / 255
    def down(a): return a.reshape(96, SS, 512, SS).mean((1, 3))
    Wd, Id, Od = down(W), down(inner), down(outer)
    col = np.zeros((96, 512, 3)); col[:] = rim * 0.85
    col = col * (1 - Id[..., None]) + body * Id[..., None]
    col = col * Wd[..., None]                                    # 외곽은 검정
    alpha = np.maximum(Wd * 128, Od * 110)
    out[..., :3] = col; out[..., 3] = alpha
    return np.clip(out, 0, 255).round().astype(np.uint8)
def build(big=None):
    big = big or bigfile3.Big(); res = {}
    os.makedirs(os.path.join(ROOT, 'work/area/kr'), exist_ok=True)
    for i, lines in rows():
        d = big.data(i); k = render(i, lines, d); raw = tex32.encode(k, d); assert len(raw) == len(d)
        Image.fromarray(k).save(os.path.join(ROOT, 'work/area/kr/%04d.png' % i)); res[i] = raw
    return res
if __name__ == '__main__':
    r = build()
    prev = Image.new('RGB', (1024, 100 * len(r)), (40, 40, 40))
    for k, i in enumerate(r):
        for j, p in enumerate(['work/area/%04d.png' % i, 'work/area/kr/%04d.png' % i]):
            a = np.asarray(Image.open(os.path.join(ROOT, p)), float); al = np.clip(a[..., 3:] / 128, 0, 1)
            rgb = a[..., :3] * al + 40 * (1 - al); prev.paste(Image.fromarray(rgb.astype(np.uint8)), (512 * j, 100 * k))
    prev.save(os.path.join(ROOT, 'work/preview/지역이름판_원본_한글_비교.png')); print(len(r))
