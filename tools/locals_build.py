# -*- coding: utf-8 -*-
"""PS2English\\locals.bin(항목 2141) 다시 쓰기: u32 0 · u32 N(2444) · u32 오프셋[N](0=빈 칸) · NUL 문자열.
번역 = data/ui_ko.tsv(id → 글, \\n·\\xNN 표기). 원문 토큰(0x80 이상 바이트=버튼, \\n, %d) 개수가 같아야 함(아니면 중단)."""
import os, sys, struct, collections, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import kenc, punct

def load_ui():
    d = {}
    for l in open(os.path.join(ROOT, 'data/ui_ko.tsv'), encoding='utf-8'):
        l = l.rstrip('\n')
        if l: i, s = l.split('\t', 1); d[int(i)] = punct.squeeze(kenc.unescape(s))
    return d

BUTTONS = {0x80, 0x8A, 0x9A, 0x9E, 0xA2, 0xA3, 0xA5, 0xA6, 0xA7, 0xA9, 0xAB, 0xAC, 0xAD, 0xAE, 0xB8}   # font.ini 문자 표 끝 버튼 그림 칸

def toks(b):
    c = collections.Counter(x for x in b if x in BUTTONS or x == 0x0A)
    c['%d'] = b.count(b'%d'); c['%s'] = b.count(b'%s'); return c

def build(orig, chars):
    n = struct.unpack_from('<I', orig, 4)[0]; offs = struct.unpack_from('<%dI' % n, orig, 8)
    ui = load_ui(); out = bytearray(orig[:8 + 4 * n]); errs = []
    for i, o in enumerate(offs):
        if not o: continue
        s = orig[o:orig.index(b'\0', o)]
        if i in ui:
            k = kenc.encode(ui[i], chars)
            # 토큰 비교(한글 바이트 제외)
            kk = bytearray(); j = 0
            while j < len(k):
                if k[j] in kenc.LEADS and j + 1 < len(k) and k[j + 1] >= 0xA0: j += 2; continue
                kk.append(k[j]); j += 1
            if toks(bytes(kk)) != toks(s): errs.append((i, s, ui[i]))
            s = k
        struct.pack_into('<I', out, 8 + 4 * i, len(out)); out += s + b'\0'
    if errs:
        for e in errs: print('토큰 다름', e)
        raise SystemExit('locals: 토큰 불일치 %d' % len(errs))
    return bytes(out)

if __name__ == '__main__':
    orig = open(os.path.join(ROOT, 'work/big/2141.bin'), 'rb').read()
    print(len(load_ui()), '줄')
