# -*- coding: utf-8 -*-
"""게임 그리기 흉내 미리보기: 글자마다 텍스처 조각을 화면 단위 크기로 늘려 찍음(영문 = trebuchet 표, 한글 = krfont3 칸·배율 0.75). 화면 단위 × Z 배."""
import os, sys, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import krfont3
m = open(os.path.join(os.path.dirname(HERE), 'work/mem/자막/eeMemory.bin'), 'rb').read()
MP = m[0x794980 + 0x1c:0x794980 + 0x11c]; G = [tuple(m[0x798cd0 + 4 * i:0x798cd0 + 4 * i + 4]) for i in range(184)]
def render(lines, Z=3, W=560):
    x, tpal, timg = krfont3.treb_img(); trgba = tpal[timg].astype(np.float32)
    kpal = np.array(krfont3.PAL, np.float32)
    H = 18 * len(lines) + 8
    can = np.zeros((H * Z, W * Z, 3), np.float32); can[:] = (40, 36, 30)
    for li, s in enumerate(lines):
        gl = []
        for ch in s:
            if '가' <= ch <= '힣':
                g = krfont3.glyph(ch); gl.append((kpal[g], 0.75, (krfont3.CW - 1) * 0.75))
            else:
                w, _, gx, gy = G[MP[ord(ch)]]; gl.append((trgba[gy:gy + 16, gx:gx + w], 1.0, w - 1))
        tw = sum(a for _, _, a in gl); cx = (W - tw) / 2; cy = 4 + 18 * li
        for tex, sc, adv in gl:
            th, twd = tex.shape[:2]
            im = Image.fromarray(np.clip(tex, 0, 255).astype(np.uint8), 'RGBA').resize((max(1, round(twd * sc * Z)), max(1, round(th * sc * Z))), Image.BILINEAR)
            a = np.asarray(im, np.float32); al = np.clip(a[:, :, 3:] / 128, 0, 1)
            X, Y = round(cx * Z), round(cy * Z); h, w = a.shape[:2]
            can[Y:Y + h, X:X + w] = can[Y:Y + h, X:X + w] * (1 - al) + a[:, :, :3] * al
            cx += adv
    return Image.fromarray(np.clip(can, 0, 255).astype(np.uint8))
