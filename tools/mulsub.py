# -*- coding: utf-8 -*-
"""MUL 흐름(소리+영상 자료) 자막 블록 찾기.
MUL: 머리 0x800(+0 표본율) · 블록 {u32 종류(0 소리, 1 영상 자료), u32 크기, 0, 0} + 자료.
자막 = 종류 1 블록 안 {u32 L, 글 L 바이트}: 글 = («언어번호»\\r«문장»\\r) 반복(순서 제각각, 0=영어), 뒤는 0 채움."""
import struct, re
PAIR = re.compile(rb'([0-9])\r([^\r]*)\r')
def is_mul(d):
    return len(d) >= 0x810 and 20000 < struct.unpack_from('<I', d, 0)[0] < 50000
def blocks(d):
    o = 0x800
    while o + 16 <= len(d):
        t, sz, a, c = struct.unpack_from('<4I', d, o)
        yield o, t, sz
        o += 16 + sz
def find_sub(blk):
    """블록 자료에서 (글 시작 오프셋 p(=L 뒤), L, [(언어, 문장 bytes)]) 또는 None"""
    for m in re.finditer(rb'[0-9]\r', blk):
        p = m.start()
        if p < 4: continue
        L = struct.unpack_from('<I', blk, p - 4)[0]
        if L < 4 or p + L > len(blk): continue
        t = blk[p:p + L]
        if not t.endswith(b'\r'): continue
        pairs = PAIR.findall(t)
        if b''.join(b'%s\r%s\r' % x for x in pairs) != t: continue
        if blk[p + L:].strip(b'\0'): continue
        return p, L, [(int(a), s) for a, s in pairs]
    return None
def scan(big):
    rows = []
    for i in range(big.n):
        d = big.data(i)
        if not is_mul(d): continue
        for o, t, sz in blocks(d):
            if t != 1: continue
            blk = d[o + 16:o + 16 + sz]
            if b'\r' not in blk: continue
            r = find_sub(blk)
            if r: rows.append(dict(file=i, blk=o, p=r[0], L=r[1], room=sz - r[0], pairs=r[2]))
    return rows
