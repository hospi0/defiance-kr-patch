# -*- coding: utf-8 -*-
"""Defiance(PS2 USA) BIGFILE.DAT: u32 N · u32 해시[N](오름차순) · {u32 크기, u32 오프셋(바이트, 2048 정렬), u32 0}[N] · 무압축."""
import struct, mmap
ISO = r"C:\claude\roms\ps2\Legacy of Kain - Defiance (USA).iso"
BIG_LBA = 1251702
class Big:
    def __init__(self, iso=ISO):
        self.f = open(iso, 'rb'); self.m = mmap.mmap(self.f.fileno(), 0, access=mmap.ACCESS_READ)
        B = self.B = BIG_LBA * 2048
        n = self.n = struct.unpack_from('<I', self.m, B)[0]
        self.hashes = struct.unpack_from('<%dI' % n, self.m, B + 4)
        self.ent = [struct.unpack_from('<3I', self.m, B + 4 + 4 * n + 12 * i) for i in range(n)]
    def data(self, i):
        s, o, _ = self.ent[i]; return self.m[self.B + o:self.B + o + s]

def path_hash(path):
    """EE 0x18ebe0: 소문자 경로 → CRC32(MSB 먼저, 0x04C11DB7, 초기 ~0, 끝 ~)"""
    c = 0xFFFFFFFF
    for ch in path.lower().encode('latin1'):
        c ^= ch << 24
        for _ in range(8):
            c = ((c << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if c & 0x80000000 else (c << 1) & 0xFFFFFFFF
    return c ^ 0xFFFFFFFF
