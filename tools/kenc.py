# -*- coding: utf-8 -*-
"""한글 2바이트 부호 — 앞 바이트 0x81~0x89·0x8B~0x99(24개, 원본 버튼 0x80·0x8A·0x9A·0x9E·0x9F 피함) × 뒤 0xA0~0xFF(96).
글자 번호 k → 앞 LEADS[k//96], 뒤 0xA0 + k%96. 글자 목록 = 자막·UI 번역의 한글 전부(가나다순) → data/kchars.txt 로 고정·추가만.
문자열 표기: TSV 안 \\n = 줄바꿈, \\xNN = 원본 바이트(버튼), ASCII·Latin-1 은 그대로 1바이트."""
import os, re, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
LEADS = [b for b in range(0x81, 0x9A) if b != 0x8A]
assert len(LEADS) == 24
NTRAIL = 96
KCHARS = os.path.join(ROOT, 'data', 'kchars.txt')

def is_hangul(ch): return '가' <= ch <= '힣'

def load_chars():
    return open(KCHARS, encoding='utf-8').read().strip() if os.path.exists(KCHARS) else ''

def update_chars(texts):
    """새 한글을 끝에 덧붙임(기존 번호 유지)"""
    cur = load_chars(); have = set(cur)
    new = sorted({ch for t in texts for ch in t if is_hangul(ch)} - have)
    if new:
        cur += ''.join(new); open(KCHARS, 'w', encoding='utf-8').write(cur)
    assert len(cur) <= len(LEADS) * NTRAIL
    return cur

def unescape(s):
    return re.sub(r'\\x([0-9a-fA-F]{2})|\\n|\\\\', lambda m: chr(int(m.group(1), 16)) if m.group(1) else ('\n' if m.group(0) == '\\n' else '\\'), s)

def encode(s, chars=None):
    chars = chars if chars is not None else load_chars()
    idx = {c: i for i, c in enumerate(chars)}
    out = bytearray()
    for ch in s:
        if is_hangul(ch):
            if ch not in idx: raise KeyError('글꼴 밖 한글 %r in %r' % (ch, s))
            k = idx[ch]; out += bytes([LEADS[k // NTRAIL], 0xA0 + k % NTRAIL])
        elif ord(ch) < 0x100:
            out.append(ord(ch))
        else:
            raise KeyError('부호화할 수 없는 글자 %r in %r' % (ch, s))
    return bytes(out)
