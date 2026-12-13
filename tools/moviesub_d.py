# -*- coding: utf-8 -*-
r"""디파이언스 자막판 동영상(INTROS·ENDS) — 구워진 영어 자막 지우고 한글 굽기 (2026-12-13)
원리(전작 tools/moviesub.py 재사용): 영어 자막이 있거나 한글을 넣을 GOP 묶음만 해독 → 글자 줄 띠(아래 레터박스)를 그 그림의 레터박스 색(띠 아래 줄 중앙값)으로 메움
→ 한글(나눔고딕 ExtraBold, 흰 글자+검은 테두리, 원래 줄 위치·쌓임 그대로) → 같은 그림 수·원래 바이트 이하로 다시 인코딩 → pss_remux.
영어 자막 유무 = 띠 안 밝은 점(그림 레터박스 색 + 50 초과) 40개 이상. 구간표 data/movie_ko.tsv(표시 순번).
  python tools/moviesub_d.py [INTROS ENDS]  → work/build/movie/<이름>.PSS · 미리보기 work/movie/preview/"""
import os, sys, tempfile, subprocess, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import moviesub as MS, pss_remux as R, punct
J = lambda *a: os.path.join(ROOT, *a)
W, H = 640, 480
FONT = r'C:\claude\utils\font\nanum-gothic\NanumGothicExtraBold.ttf'
FS, STROKE = 17, 2
# 동영상별: 지우는 띠(행), 레터박스 색 표본 행, 줄 가운데 y(한 줄, 두 줄)
CFG = {'INTROS': dict(er=(406, 462), smp=(464, 476), y=(427, 449)),
       'ENDS': dict(er=(401, 454), smp=(456, 470), y=(417, 440))}
CFG['INTRO'] = CFG['INTROS']; CFG['END'] = CFG['ENDS']
# 무자막판(다크 크로니클 다시 보기·자막 끔이 트는 판, 하스피 12-14 «다크크로니클 동영상에 자막 안 나옴») = 자막판 구간을 그림 차이만큼 당겨 씀
SHIFT = {'INTRO': ('INTROS', -2), 'END': ('ENDS', -1)}

def cues():
    out = {}
    for l in open(J('data', 'movie_ko.tsv'), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        p = l.rstrip('\n').split('\t')
        out.setdefault(p[0], []).append((int(p[1]), int(p[2]), tuple(punct.squeeze(x) for x in p[3:] if x)))
    return out

@functools.lru_cache(None)
def font(): return ImageFont.truetype(FONT, FS)

@functools.lru_cache(None)
def planes(mv, lines):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k, s in enumerate(lines):
        w = font().getlength(s); assert w <= 610, ('줄 넘침', s, w)
        d.text(((W - w) / 2, CFG[mv]['y'][k]), s, font=font(), fill=(255, 255, 255, 255), stroke_width=STROKE, stroke_fill=(0, 0, 0, 255), anchor='lm')
    a = np.asarray(im).astype(np.float32); al = a[..., 3] / 255
    y, u, v = MS.rgb2yuv(a[..., :3])
    al2 = al.reshape(H // 2, 2, W // 2, 2).mean((1, 3))
    return al, y, al2, u.reshape(H // 2, 2, W // 2, 2).mean((1, 3)), v.reshape(H // 2, 2, W // 2, 2).mean((1, 3))

def english(fr, mv):
    Y = fr[:H * W].reshape(H, W); r0, r1 = CFG[mv]['er']; s0, s1 = CFG[mv]['smp']
    base = np.median(Y[s0:s1]); return int((Y[r0:r1].astype(int) > base + 50).sum()) >= 40

def process(fr, mv, lines):
    Y = fr[:H * W].reshape(H, W).astype(np.float32); U = fr[H * W:H * W * 5 // 4].reshape(H // 2, W // 2).astype(np.float32)
    V = fr[H * W * 5 // 4:].reshape(H // 2, W // 2).astype(np.float32)
    r0, r1 = CFG[mv]['er']; s0, s1 = CFG[mv]['smp']
    Y[r0:r1] = np.median(Y[s0:s1]); U[r0 // 2:r1 // 2] = np.median(U[s0 // 2:s1 // 2]); V[r0 // 2:r1 // 2] = np.median(V[s0 // 2:s1 // 2])
    if lines:
        al, y, al2, u2, v2 = planes(mv, lines)
        Y = Y * (1 - al) + y * al; U = U * (1 - al2) + u2 * al2; V = V * (1 - al2) + v2 * al2
    return np.concatenate([Y.ravel(), U.ravel(), V.ravel()]).clip(0, 255).round().astype(np.uint8)

def build(mv, cs):
    src = open(J('work', 'movie', 'raw', mv + '.PSS'), 'rb').read()
    es = R.extract_es(src); G = MS.gops(es); il = MS.interlaced(es)
    total = G[-1][2] + G[-1][3]
    tmp = tempfile.mkdtemp(prefix='lokd_')
    allf = MS.decode(es, total, tmp)                      # 전체 해독(영어 유무 판정)
    eng = [english(f, mv) for f in allf]
    show = {}
    for f0, f1, ls in cs:
        for d in range(f0, min(total, f1)): show[d] = ls
    left = [d for d in range(total) if eng[d] and d not in show]
    print(mv, '그림', total, '영어 있는 그림', sum(eng), '· 한글 구간 밖 영어 그림', len(left), left[:10])
    mark = [any(eng[d] or d in show for d in range(g[2], g[2] + g[3])) for g in G]
    segs = []; k = 0
    while k < len(G):
        if mark[k]:
            j = k
            while j + 1 < len(G) and mark[j + 1]: j += 1
            segs.append((k, j)); k = j + 1
        else: k += 1
    new = bytearray(); last = 0; worst = 1
    for k, j in segs:
        a, b = G[k][0], G[j][1]; d0 = G[k][2]; n = sum(g[3] for g in G[k:j + 1])
        new += es[last:a]
        fr = [process(allf[d0 + i], mv, show.get(d0 + i)) for i in range(n)]
        kbps = (b - a) * 8 / (n / MS.FPS) / 1000
        for fac in (0.95, 0.9, 0.8, 0.68, 0.56, 0.45):
            enc = MS.encode(fr, int(kbps * fac), il, tmp)
            assert enc.count(b'\x00\x00\x01\x00') == n
            if len(enc) <= b - a: break
        else: sys.exit('⛔ 크기 못 맞춤 %s %d' % (mv, k))
        worst = min(worst, fac); new += enc + b'\x00' * (b - a - len(enc)); last = b
    new += es[last:]; assert len(new) == len(es)
    out, cap, ln = R.remux(src, bytes(new)); assert len(out) == len(src)
    os.makedirs(J('work', 'build', 'movie'), exist_ok=True)
    open(J('work', 'build', 'movie', mv + '.PSS'), 'wb').write(out)
    # 검산: 결과 해독 → 영어 남은 그림(한글 구간 밖) 0, 그림 수 같음
    res = MS.decode(R.extract_es(out), total, tmp)
    rem = [d for d in range(total) if d not in show and english(res[d], mv)]
    print(mv, '묶음', len(segs), 'GOP', sum(mark), '/', len(G), '최저 비율', worst, '· 결과에 영어 남은 그림', len(rem), rem[:10])
    od = J('work', 'movie', 'preview'); os.makedirs(od, exist_ok=True)
    for f0, f1, ls in cs:
        d = (f0 + f1) // 2; y = res[d][:H * W].reshape(H, W)
        Image.fromarray(y).save(os.path.join(od, '%s_%05d.png' % (mv, d)))
    return out

if __name__ == '__main__':
    C = cues()
    for k, (sv, off) in SHIFT.items(): C[k] = [(a + off, b + off, ls) for a, b, ls in C[sv]]
    for mv in sys.argv[1:] or ['INTROS', 'ENDS', 'INTRO', 'END']: build(mv, C[mv])
