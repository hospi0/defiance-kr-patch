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
        # ★게임은 다음 자료를 «(p+L) 16바이트 올림 = 블록 끝» 자리에서 읽음(원본 2,588 기록 전부 성립) → L 이 sz-p-15 미만이면
        #  자료가 어긋나 영상 실수 값을 주소로 읽고 튐(하스피 12-14 «때때로» 장면 R5900 예외). 쓰이지 않는 언어 칸 «9\r 공백 \r» 로 채움.
        lo = room - 15
        if len(new) < lo:
            k = max(3, lo - len(new)); assert len(new) + k <= room
            new += b'9\r' + b' ' * (k - 3) + b'\r'; stats['pad'] += 1
        assert (p + len(new) + 15) // 16 * 16 == sz, ('정렬', p, len(new), sz)
        struct.pack_into('<I', d, o + 16 + p - 4, len(new))
        d[o + 16 + p:o + 16 + sz] = new + b'\0' * (room - len(new))
        stats['rec'] += 1
    return bytes(d)
