# -*- coding: utf-8 -*-
"""'!WAR' 32비트 텍스처(머리 0x80) — GIF 태그마다 조각(폭 256, 높이 = 바이트/1024), 조각은 x 먼저(256 폭씩) 그다음 y. 512×96 지역 이름판 확정."""
import struct, numpy as np
def tiles(d):
    w, h = struct.unpack_from('<II', d, 0x14); p = 0x80; out = []
    while p + 16 <= len(d):
        n = struct.unpack_from('<H', d, p)[0] & 0x7FFF; out.append((p + 16, n * 16)); p += 16 + n * 16
    return w, h, out
def decode(d):
    w, h, ts = tiles(d); img = np.zeros((h, w, 4), np.uint8); x = y = 0
    for p, n in ts:
        th = n // (256 * 4); img[y:y + th, x:x + 256] = np.frombuffer(d[p:p + n], np.uint8).reshape(th, 256, 4)
        x += 256
        if x >= w: x = 0; y += th
    return img
def encode(img, orig):
    out = bytearray(orig); w, h, ts = tiles(orig); x = y = 0
    for p, n in ts:
        th = n // (256 * 4); out[p:p + n] = np.ascontiguousarray(img[y:y + th, x:x + 256]).tobytes()
        x += 256
        if x >= w: x = 0; y += th
    return bytes(out)
