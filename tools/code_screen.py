# -*- coding: utf-8 -*-
"""특전 비밀번호 안내 화면(항목 1758, 512×448 32비트): 푸른 빛 글씨 지우고(인페인트) 한글 — 흰 몸통 + 원래 빛 색 번짐. 버튼 그림 줄(y 300~360)·✕ 그림은 그대로."""
import os, sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import tex32, bigfile3
FONT = r'C:\claude\utils\font\nanum-myeongjo\NanumMyeongjoExtraBold.ttf'
ID = 1758; SS = 4
BOX = [(96, 108, 416, 150), (96, 136, 416, 160), (110, 146, 400, 186), (136, 266, 374, 298), (176, 374, 236, 400), (258, 374, 334, 400)]
LINES = [('게임의 모든 특전을 열려면', 256, 131, 21), ('시작 화면에서', 256, 166, 21), ('위 버튼을 차례로 누르십시오', 256, 283, 18), ('눌러 나가기', None, 388, 12)]
def render(d):
    img = tex32.decode(d); rgb = img[..., :3].astype(np.int16); lum = rgb.mean(2)
    m = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in BOX:
        sub = lum[y0:y1, x0:x1]; m[y0:y1, x0:x1] = sub > np.percentile(lum[y0 - 20:y0, x0:x1], 75) + 4
    glow = np.median(rgb[m & (lum < np.percentile(lum[m], 50))], 0)
    m8 = cv2.dilate(m.astype(np.uint8) * 255, np.ones((7, 7), np.uint8))
    clean = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(img[..., :3].copy(), cv2.COLOR_RGB2BGR), m8, 5, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB).astype(float)
    lay = Image.new('L', (512 * SS, 448 * SS), 0); dr = ImageDraw.Draw(lay)
    for s, cx, cy, px in LINES:
        f = ImageFont.truetype(FONT, px * SS)
        x = (cx * SS - f.getlength(s) / 2) if cx else 262 * SS
        dr.text((x, cy * SS), s, font=f, fill=255, anchor='lm')
    A = np.asarray(lay, float).reshape(448, SS, 512, SS).mean((1, 3)) / 255
    G = np.asarray(lay.filter(ImageFilter.GaussianBlur(3 * SS)), float).reshape(448, SS, 512, SS).mean((1, 3)) / 255
    G = np.clip(G * 2.2, 0, 1)
    out = clean * (1 - G[..., None]) + glow * G[..., None]
    out = out * (1 - A[..., None]) + 245 * A[..., None]
    res = img.copy(); res[..., :3] = np.clip(out, 0, 255).round().astype(np.uint8); return res
def build(big=None):
    big = big or bigfile3.Big(); d = big.data(ID); k = render(d)
    a = k.copy(); a[..., 3] = 255; Image.fromarray(a[..., :3]).save(os.path.join(ROOT, 'work/preview/특전비밀번호화면_한글.png'))
    raw = tex32.encode(k, d); assert len(raw) == len(d); return {ID: raw}
if __name__ == '__main__': build()
