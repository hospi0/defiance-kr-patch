# -*- coding: utf-8 -*-
"""자막 번역 모으기·검사: data/sub_ko_*.tsv(뒤 파일이 앞 파일을 덮음) ↔ work/tr/sub_src.tsv(고유 영어 2,274줄)."""
import glob, os, re, json, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
KADV, SPACE_W, LIMIT = 13, 4, 500
def src():
    out = []
    for l in open(os.path.join(ROOT, 'work/tr/sub_src.tsv'), encoding='utf-8'):
        i, f, s = l.rstrip('\n').split('\t', 2); out.append(s)
    return out
def ko():
    d = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'data/sub_ko_*.tsv'))):
        for l in open(p, encoding='utf-8'):
            l = l.rstrip('\n')
            if not l: continue
            i, s = l.split('\t', 1); d[int(i)] = s
    return d
def width(s, W, mp):
    w = 0
    for ch in s:
        if '가' <= ch <= '힣': w += KADV
        else: w += W[mp[ord(ch)]] - 1
    return w
if __name__ == '__main__':
    S, K = src(), ko()
    miss = [i for i in range(len(S)) if i not in K]; print('누락', len(miss), miss[:20])
    m = open(os.path.join(ROOT, 'work/mem/자막/eeMemory.bin'), 'rb').read()
    mp = m[0x794980 + 0x1c:0x794980 + 0x11c]; W = [m[0x798cd0 + 4 * i] for i in range(184)]
    bad = 0; over = []
    for i, s in K.items():
        for ch in s:
            if not ('가' <= ch <= '힣' or 32 <= ord(ch) < 127): print('글꼴 밖', i, repr(ch)); bad += 1
        if re.search(r'[A-Za-z]', s): print('영문 남음', i, s)
        w = width(s, W, mp)
        if w > LIMIT: over.append((w, i, s))
    print('넘침', len(over))
    for o in sorted(over, reverse=True): print(o)
    print('한글 글자 수', len(set(ch for s in K.values() for ch in s if '가' <= ch <= '힣')))
