# -*- coding: utf-8 -*-
"""MUL 자막 기록 다시 쓰기(파일 크기·블록 그대로). 영어(0) 칸이 있는 기록 = «0\\r한글\\r» + 자리 남으면 원래 다른 언어 칸을 원래 순서대로(통째로 들어가는 것만).
영어 칸 없는 기록(언어별로 나뉜 조각) = 그대로. 한 줄 255 바이트 이하(게임 복사 한계 0x112A44)."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import mulsub, subko, kenc, punct

def ko_table(chars):
    S, K = subko.src(), subko.ko()
    t = {}
    for i, en in enumerate(S):
        t[en.encode('latin1')] = kenc.encode(punct.squeeze(K[i]), chars)
    return t

def rebuild(d, table, stats):
    d = bytearray(d)
    for o, t, sz in mulsub.blocks(d):
        if t != 1: continue
        blk = bytes(d[o + 16:o + 16 + sz])
        if b'\r' not in blk: continue
        r = mulsub.find_sub(blk)
        if not r: continue
        p, L, pairs = r
        en = [s for l, s in pairs if l == 0]
        if not en: stats['noen'] += 1; continue
        ko = table[en[0]]
        assert len(ko) <= 255 and b'\r' not in ko and b'\0' not in ko
        room = sz - p
        new = b'0\r' + ko + b'\r'
        if len(new) > room: raise SystemExit('자리 부족 %r' % en[0])
        for l, s in pairs:
            if l == 0: continue
            piece = b'%d\r%s\r' % (l, s)
            if len(new) + len(piece) <= room: new += piece
            else: stats['dropped'] += 1
        struct.pack_into('<I', d, o + 16 + p - 4, len(new))
        d[o + 16 + p:o + 16 + sz] = new + b'\0' * (room - len(new))
        stats['rec'] += 1
    return bytes(d)
