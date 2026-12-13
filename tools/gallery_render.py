# -*- coding: utf-8 -*-
"""특전 갤러리 그림 설명(512×448 32비트) 한글: OCR 줄 상자(work/tex32b_ocr.tsv, 2배 좌표) 안의 황갈색 글씨(첫 글자 장식 포함, 상자 왼쪽 34 px까지)만
마스크 → 2 px 넓혀 OpenCV TELEA 인페인트 → 나눔고딕 Bold 한글(원래 글씨 밝은 색 중앙값, 1 px 그림자), 원래 첫 줄 위치·가운데 정렬. data/gallery_ko.tsv."""
import os, sys, collections, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import tex32, bigfile3, punct
FONT = r'C:\claude\utils\font\nanum-gothic\NanumGothicBold.ttf'
FS, LH, SS = 15, 20, 4
def boxes():
    d = collections.defaultdict(list)
    for l in open(os.path.join(ROOT, 'work/tex32b_ocr.tsv'), encoding='utf-8'):
        f, x, y, w, h, t = l.rstrip('\n').split('\t')
        if int(y) // 2 < 200: d[int(f)].append((int(x) // 2, int(y) // 2, int(w) // 2, int(h) // 2))
    return d
def rows():
    out = []
    for l in open(os.path.join(ROOT, 'data/gallery_ko.tsv'), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        i, t = l.rstrip('\n').split('\t'); out.append((int(i), [punct.squeeze(s) for s in t.split('|')]))
    return out
def render(i, lines, d, bx):
    img = tex32.decode(d); rgb = img[..., :3].astype(np.int16)
    lum = rgb.mean(2); tan = (rgb[..., 0] > rgb[..., 2] + 15) & (lum > 85)
    reg = np.zeros(lum.shape, bool)
    top0 = min(y for x, y, w, h in bx)
    for x, y, w, h in bx:
        up = 16 if y == top0 else 6
        reg[max(0, y - up):y + h + (9 if y == top0 else 5), max(0, x - (50 if y == top0 else 40)):x + w + 6] = True
    mask = reg & (tan | (lum > 170))
    tc = np.median(rgb[mask & (lum > np.percentile(lum[mask], 60))], 0) if mask.any() else np.array([215, 190, 140])
    m8 = cv2.dilate(mask.astype(np.uint8) * 255, np.ones((5, 5), np.uint8))
    bgr = cv2.cvtColor(img[..., :3].copy(), cv2.COLOR_RGB2BGR)
    clean = cv2.cvtColor(cv2.inpaint(bgr, m8, 4, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)
    f = ImageFont.truetype(FONT, FS * SS)
    top = min(y for x, y, w, h in bx); cx = np.mean([x + w / 2 for x, y, w, h in bx])
    cx = cx if abs(cx - 256) < 40 else 256
    lay = Image.new('L', (512 * SS, 448 * SS), 0); sh = Image.new('L', (512 * SS, 448 * SS), 0)
    for k, s in enumerate(lines):
        wpx = f.getlength(s); assert wpx <= 440 * SS, ('넘침', i, s, wpx / SS)
        X = cx * SS - wpx / 2; Y = (top + 2 + k * LH) * SS
        ImageDraw.Draw(lay).text((X, Y), s, font=f, fill=255)
        ImageDraw.Draw(sh).text((X + SS, Y + SS), s, font=f, fill=255)
    A = np.asarray(lay, float).reshape(448, SS, 512, SS).mean((1, 3)) / 255
    S = np.asarray(sh, float).reshape(448, SS, 512, SS).mean((1, 3)) / 255
    out = clean.astype(float)
    out = out * (1 - 0.75 * S[..., None])
    out = out * (1 - A[..., None]) + tc * A[..., None]
    res = img.copy(); res[..., :3] = np.clip(out, 0, 255).round().astype(np.uint8)
    return res
def build(big=None):
    big = big or bigfile3.Big(); B = boxes(); res = {}
    od = os.path.join(ROOT, 'work/gallery_kr'); os.makedirs(od, exist_ok=True)
    for i, lines in rows():
        d = big.data(i); k = render(i, lines, d, B[i]); raw = tex32.encode(k, d); assert len(raw) == len(d)
        a = k.copy(); a[..., 3] = 255; Image.fromarray(a[..., :3]).save(os.path.join(od, '%04d.png' % i)); res[i] = raw
    return res
if __name__ == '__main__':
    r = build(); print(len(r))
    ids = list(r)[:12]
    o = Image.new('RGB', (512 * 4, 224 * 6))
    for k, i in enumerate(ids):
        a = Image.open(os.path.join(ROOT, 'work/tex32b/%04d.png' % i)).resize((512, 448)).crop((0, 0, 512, 224))
        b = Image.open(os.path.join(ROOT, 'work/gallery_kr/%04d.png' % i)).crop((0, 0, 512, 224))
        o.paste(a, ((k % 2) * 1024, (k // 2) * 224)); o.paste(b, ((k % 2) * 1024 + 512, (k // 2) * 224))
    o.save(os.path.join(ROOT, 'work/preview/특전갤러리_원본_한글_비교1.png'))
