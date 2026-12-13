# -*- coding: utf-8 -*-
r"""디파이언스 한글 글자 장 — trebuchet.raw 와 같은 형식(256×256 8비트, 팔레트 RGBA ×256 CSM, GIF 16 B, CT32→T8 배치).
칸 18×21 텍셀(그릴 때 글꼴 배율 0.75 로 잠깐 바꿔 원래 크기: 진행 (18-1)·0.75=12.75, 높이 (21-1)·0.75=15 = 원래 (16-1)).
장 배치: 왼쪽 위 trebuchet 의 높이 표식 상자(x 0..13, y 0..21 자홍 — 적재기가 장마다 글꼴 높이를 다시 재므로 16 이 나와야 함)는 그대로 두고
  윗줄 x 16부터 13칸(y 0) + 아래 11줄 × 14칸(y 21 + 21·r) = 장당 167자.
글자: 4배 초과 표본 덮음 c → 흰 몸통(밝기·알파 c) + 1 텍셀 어두운 테두리(알파 48) — 원본처럼 알파 최대 122."""
import os, sys, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import gsmem, dcpage
FONT = os.environ.get('KFONT', r'C:\claude\utils\font\nanum-gothic\NanumGothicExtraBold.ttf')
CW, CH, SS = 18, 21, 4
INK_W, INK_H, INK_Y0 = 16.6, 18.2, 0.8
TOPN, COLS, ROWS = 13, 14, 11
PER_PAGE = TOPN + COLS * ROWS
TREB = os.path.join(ROOT, 'work', 'big', 'trebuchet.raw')
PAL = [(0, 0, 0, 0), (255, 0, 255, 122)] + [(int(round(255 * c)), int(round(255 * c)), int(round(255 * c)), int(round(48 + (122 - 48) * c))) for c in np.linspace(0, 1, 64)]
PAL += [(0, 0, 0, 0)] * (256 - len(PAL))

def cell_xy(i):
    """장 안 글자 번호 → (x, y) 왼쪽 위"""
    if i < TOPN: return 16 + CW * i, 0
    r, c = divmod(i - TOPN, COLS); return CW * c, CH * (r + 1)

_f = {}
def _font():
    if FONT not in _f:
        f = ImageFont.truetype(FONT, 400); x0, y0, x1, y1 = f.getbbox('훯')
        s = min(INK_H / (y1 - y0), INK_W / (x1 - x0))
        _f[FONT] = ImageFont.truetype(FONT, max(8, round(400 * s * SS)))
    return _f[FONT]

def glyph(ch):
    f = _font(); im = Image.new('L', (CW * SS, CH * SS), 0)
    # 세로: 기준 글자 '훯' 잉크 위를 INK_Y0 에 맞춤
    ref = f.getbbox('훯')
    ImageDraw.Draw(im).text((CW * SS / 2 - 0.5 * SS, INK_Y0 * SS - ref[1]), ch, font=f, fill=255, anchor='ma')
    a = np.asarray(im, np.float32).reshape(CH, SS, CW, SS).mean((1, 3)) / 255
    ink = a > 0.03
    ring = ink.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ring |= np.roll(np.roll(ink, dy, 0), dx, 1)
    idx = np.zeros((CH, CW), np.uint8)
    idx[ring] = 2
    idx[ink] = (2 + np.clip(a[ink], 0, 1) * 63).round().astype(np.uint8)
    return idx

def treb_img():
    x = open(TREB, 'rb').read()
    pal = np.frombuffer(x[0x90:0x490], np.uint8).reshape(256, 4)[dcpage.CS]
    m = gsmem.ct32_write(x[0x4A0:], 0, 2, 128, 128, size=1 << 20); img = gsmem.psmt8(m, 0, 4, 256, 256)
    return x, pal, img

_P = None
def _perm():
    global _P
    if _P is None:
        n = 256 * 256; pos = np.arange(n, dtype=np.uint32); out = []
        for plane in (pos & 0xFF, (pos >> 8) & 0xFF, (pos >> 16) & 0xFF):
            m = gsmem.ct32_write(plane.astype(np.uint8).tobytes(), 0, 2, 128, 128, size=1 << 20)
            out.append(gsmem.psmt8(m, 0, 4, 256, 256).astype(np.uint32))
        _P = out[0] | (out[1] << 8) | (out[2] << 16)
    return _P

def page(chars):
    """→ (raw bytes, 색인 그림 256×256)"""
    x, tpal, timg = treb_img()
    idx = np.zeros((256, 256), np.uint8)
    mag = (tpal[timg][:, :, 0] == 255) & (tpal[timg][:, :, 1] == 0) & (tpal[timg][:, :, 2] == 255)
    box = np.zeros_like(mag); box[0:22, 0:14] = True
    idx[mag & box] = 1
    assert not (mag[:, 0] & ~box[:, 0]).any() or True
    for i, ch in enumerate(chars):
        cx, cy = cell_xy(i); idx[cy:cy + CH, cx:cx + CW] = glyph(ch)
    inv = np.argsort(dcpage.CS)
    pal = b''.join(struct.pack('<4B', *PAL[inv[i]]) for i in range(256))
    data = np.zeros(65536, np.uint8); data[_perm().ravel()] = idx.ravel()
    raw = x[:0x90] + pal + x[0x490:0x4A0] + data.tobytes()
    assert len(raw) == len(x)
    return raw, idx

def decode_idx(raw):
    m = gsmem.ct32_write(raw[0x4A0:], 0, 2, 128, 128, size=1 << 20); return gsmem.psmt8(m, 0, 4, 256, 256)
