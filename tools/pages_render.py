# -*- coding: utf-8 -*-
"""특전 배우·감사·팀 쪽(512×448 32비트) 한글 — data/pages_ko.tsv 줄마다: OCR 상자(work/tex32b_ocr.tsv) 중 y 범위에 든 것들의 글씨만 지우고(TELEA) 그 자리에 한글.
종류: name 나눔명조 ExtraBold 19(원래 이름 색) · role/caption 나눔고딕 Bold 13/15 · body 나눔고딕 14 왼쪽 정렬·폭 390 자동 줄바꿈·줄 간격 20 · label 어두운 글씨(밝은 종이 위).
감사 글의 사람 이름은 원문 유지(하스피 «남은거 ㄱ» 12-13, 전작 방침)."""
import os, sys, collections, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import tex32, bigfile3, punct
F = {'name': (r'C:\claude\utils\font\nanum-myeongjo\NanumMyeongjoExtraBold.ttf', 19, 25),
     'label': (r'C:\claude\utils\font\nanum-myeongjo\NanumMyeongjoExtraBold.ttf', 20, 26),
     'role': (r'C:\claude\utils\font\nanum-gothic\NanumGothicBold.ttf', 13, 18),
     'caption': (r'C:\claude\utils\font\nanum-gothic\NanumGothicBold.ttf', 15, 20),
     'body': (r'C:\claude\utils\font\nanum-gothic\NanumGothic.ttf', 14, 20)}
SS = 4; BODY_W = 430
def ocr():
    d = collections.defaultdict(list)
    for l in open(os.path.join(ROOT, 'work/tex32b_ocr.tsv'), encoding='utf-8'):
        f, x, y, w, h, t = l.rstrip('\n').split('\t'); d[int(f)].append((int(x) // 2, int(y) // 2, int(w) // 2, int(h) // 2))
    return d
def spec():
    out = collections.defaultdict(list)
    for l in open(os.path.join(ROOT, 'data/pages_ko.tsv'), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        i, yr, al, kind, t = l.rstrip('\n').split('\t'); xr = None
        if '@' in yr: yr, xr = yr.split('@'); xr = tuple(map(int, xr.split('-')))
        y0, y1 = map(int, yr.split('-'))
        out[int(i)].append((y0, y1, al, kind, punct.squeeze(t), xr))
    return out
def wrap(t, f, w):
    """띄어쓰기 + 부호 뒤(붙은 «...»·쉼표)에서 꺾음"""
    import re
    toks = []
    for k, wd in enumerate(t.split(' ')):
        parts = re.findall(r'.+?(?:\.\.\.|,)(?=.)|.+$', wd)
        for j, p in enumerate(parts): toks.append((p, ' ' if (j == 0 and k > 0) else ''))
    lines = ['']
    for p, sep in toks:
        c = lines[-1] + (sep if lines[-1] else '') + p
        if f.getlength(c) <= w * SS or not lines[-1]: lines[-1] = c
        else: lines.append(p)
    return lines
def render(i, items, d, bx):
    img = tex32.decode(d); rgb = img[..., :3].astype(np.int16); lum = rgb.mean(2)
    mask = np.zeros(lum.shape, bool); draws = []
    for y0, y1, al, kind, t, xr in items:
        bs = [(xr[0], y0, xr[1] - xr[0], y1 - y0)] if xr else [b for b in bx if y0 <= b[1] <= y1]; assert bs, (i, y0, y1)
        X0 = min(b[0] for b in bs); X1 = max(b[0] + b[2] for b in bs); Y0 = min(b[1] for b in bs); Y1 = max(b[1] + b[3] for b in bs)
        kind0 = kind.split(':')[0]
        up = 16 if kind0 == 'name' else 5; lft = 26 if kind0 == 'name' else 5
        reg = np.zeros(lum.shape, bool); reg[max(0, Y0 - up):Y1 + 5, max(0, X0 - lft):X1 + 6] = True
        bgl = np.median(lum[reg])
        tm = reg & ((lum < bgl - 40) if kind0 == 'label' else (lum > bgl + 40))
        mask |= tm
        col = np.median(rgb[tm & ((lum <= np.percentile(lum[tm], 40)) if kind0 == 'label' else (lum >= np.percentile(lum[tm], 60)))], 0)
        draws.append((X0, X1, Y0, Y1, al, kind, t, col))
    m8 = cv2.dilate(mask.astype(np.uint8) * 255, np.ones((5, 5), np.uint8))
    out = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(img[..., :3].copy(), cv2.COLOR_RGB2BGR), m8, 4, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB).astype(float)
    for X0, X1, Y0, Y1, al, kind, t, col in draws:
        bw = int(kind.split(':')[1]) if ':' in kind else BODY_W; kind = kind.split(':')[0]; fp, px, lh = F[kind]; f = ImageFont.truetype(fp, px * SS)
        lines = wrap(t, f, bw) if kind == 'body' else [t]
        if kind == 'body':
            room = (Y1 - Y0 + 4) // lh + 1
            assert len(lines) <= max(room, 1), ('줄 넘침', i, t, len(lines), room)
        lay = Image.new('L', (512 * SS, 448 * SS), 0); dr = ImageDraw.Draw(lay)
        for k, s in enumerate(lines):
            w = f.getlength(s); assert w <= 470 * SS, ('폭', i, s)
            x = (X0 + X1) / 2 * SS - w / 2 if al == 'c' else X0 * SS
            yc = ((Y0 + Y1) / 2 if kind != 'body' else Y0 + 8 + k * lh) * SS
            dr.text((x, yc), s, font=f, fill=255, anchor='lm')
        A = np.asarray(lay, float).reshape(448, SS, 512, SS).mean((1, 3)) / 255
        if kind != 'label':
            Sh = np.roll(np.roll(A, 1, 0), 1, 1); out = out * (1 - 0.6 * Sh[..., None])
        out = out * (1 - A[..., None]) + col * A[..., None]
    res = img.copy(); res[..., :3] = np.clip(out, 0, 255).round().astype(np.uint8); return res
def build(big=None):
    big = big or bigfile3.Big(); B = ocr(); res = {}
    od = os.path.join(ROOT, 'work/pages_kr'); os.makedirs(od, exist_ok=True)
    for i, items in spec().items():
        d = big.data(i); k = render(i, items, d, B[i]); raw = tex32.encode(k, d); assert len(raw) == len(d)
        a = k.copy(); a[..., 3] = 255; Image.fromarray(a[..., :3]).save(os.path.join(od, '%04d.png' % i)); res[i] = raw
    return res
if __name__ == '__main__':
    r = build(); print(len(r))
    ids = sorted(r); o = Image.new('RGB', (512 * 6, 448 * ((len(ids) + 5) // 6)))
    for k, i in enumerate(ids): o.paste(Image.open(os.path.join(ROOT, 'work/pages_kr/%04d.png' % i)), (512 * (k % 6), 448 * (k // 6)))
    o.save(os.path.join(ROOT, 'work/preview/특전배우감사_한글_전체.png'))
