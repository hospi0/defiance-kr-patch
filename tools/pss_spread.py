# -*- coding: utf-8 -*-
"""이미 구운 PSS 의 영상 ES 에서 큰 0 덩어리(≥ 8 KB, 그림 시작 코드 바로 앞)를 앞쪽 그림 60장 사이로 고르게 나눠 옮김 → 원본 PSS 틀에 다시 채움(pss_remux).
  python tools/pss_spread.py <이름…>  (work/build/movie/<이름>.PSS 를 제자리 갱신, 원본 = work/movie/raw)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import pss_remux as R
PIC = b'\x00\x00\x01\x00'
def spread(es, span=60, minrun=8192):
    es = bytearray(es); i = 0; moved = 0
    while True:
        j = es.find(PIC, i)
        if j < 0: break
        z = j
        while z > 0 and es[z - 1] == 0: z -= 1
        run = j - z
        if run >= minrun:
            keep = 2                                   # 시작 코드 앞 0 몇 개는 남김
            blob = bytes(es[:z + keep]); cut = run - keep
            # 앞쪽 그림 시작 위치들
            ps = []; k = z
            while len(ps) < span:
                k = blob.rfind(PIC, 0, k)
                if k < 0: break
                ps.append(k)
            ps.sort()
            if ps:
                q, r = divmod(cut, len(ps)); out = bytearray(); last = 0
                for n, p in enumerate(ps):
                    out += blob[last:p] + b'\x00' * (q + (1 if n < r else 0)); last = p
                out += blob[last:]
                es[:j] = out; moved += 1
                j = len(out)
        i = j + 4
    return bytes(es), moved
if __name__ == '__main__':
    for n in sys.argv[1:]:
        src = open(os.path.join(ROOT, 'work/movie/raw', n + '.PSS'), 'rb').read()
        p = os.path.join(ROOT, 'work/build/movie', n + '.PSS'); cur = open(p, 'rb').read()
        es = R.extract_es(cur); new, moved = spread(es); assert len(new) == len(es)
        out, cap, ln = R.remux(src, new); assert len(out) == len(src)
        open(p, 'wb').write(out); print(n, '옮긴 덩어리', moved, flush=True)
