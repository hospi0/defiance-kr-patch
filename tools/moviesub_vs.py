# -*- coding: utf-8 -*-
"""음성 녹음 특전 VS1~14 자막 굽기 — 전작 tools/moviesub.py 의 자막 그리기·인코딩 재사용, 글꼴 나눔고딕 ExtraBold 24.
VS 는 시퀀스 머리가 맨 앞에만 있고 열린 GOP(16~18장)라 묶음만 따로 해독하면 앞 B 그림이 빠짐 → 전체를 한 번 해독해 그 그림으로 자막 GOP 묶음만 다시 인코딩(같은 크기 이하·0 채움).
구간 data/movie_cues.tsv(data/vs_ko.tsv 에서 생성). 검산: 결과 전체 해독 그림 수 = 원본."""
import sys, os, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import moviesub as MS, pss_remux as R
MS.FONT = r'C:\claude\utils\font\nanum-gothic\NanumGothicExtraBold.ttf'; MS.FS = 24; MS.LINE = 30

def build(mv, cs):
    src = open(MS.J('work', 'movie', 'pss', mv + '.PSS'), 'rb').read()
    es = R.extract_es(src); G = MS.gops(es); il = MS.interlaced(es); total = G[-1][2] + G[-1][3]
    tmp = tempfile.mkdtemp(prefix='lokvs_'); allf = MS.decode(es, total, tmp)
    show = {}
    for c in cs:
        for t0, t1, ls in MS.pages(c):
            for d in range(int(round(t0 * MS.FPS)), min(total, int(round(t1 * MS.FPS)))): show[d] = tuple(ls)
    mark = [any(d in show for d in range(g[2], g[2] + g[3])) for g in G]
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
        fr = [MS.apply(allf[d0 + i], show[d0 + i]) if (d0 + i) in show else allf[d0 + i] for i in range(n)]
        kbps = (b - a) * 8 / (n / MS.FPS) / 1000
        for fac in (0.92, 0.8, 0.68, 0.56, 0.45):
            enc = MS.encode(fr, int(kbps * fac), il, tmp)
            assert enc.count(b'\x00\x00\x01\x00') == n
            if len(enc) <= b - a: break
        else: sys.exit('⛔ 크기 못 맞춤 %s' % mv)
        worst = min(worst, fac); new += enc + b'\x00' * (b - a - len(enc)); last = b
    new += es[last:]; assert len(new) == len(es)
    out, cap, ln = R.remux(src, bytes(new)); assert len(out) == len(src)
    open(MS.J('work', 'build', 'movie', mv + '.PSS'), 'wb').write(out)
    chk = MS.decode(R.extract_es(out), total, tmp)
    print('%-5s 자막 %3d · GOP %d/%d · 최저 비율 %.2f · 그림 수 같음 %s' % (mv, len(cs), sum(mark), len(G), worst, len(chk) == total), flush=True)

if __name__ == '__main__':
    C = MS.cues()
    for mv in sys.argv[1:] or sorted(C, key=lambda x: int(x[2:])):
        build(mv, C[mv]); MS.preview(mv, C[mv])
