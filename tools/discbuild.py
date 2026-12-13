# -*- coding: utf-8 -*-
r"""디파이언스 한글 ISO 만들기: 원본 ISO 복사 → 제자리·덧붙이기 수정.
  python tools/discbuild.py [--out work/out/<이름>.iso]
1) SLUS_207.73 제자리: 훅(tools/hook.py) — 원래 낱말 검사.
2) BIGFILE 제자리: 자막 든 MUL 파일들(같은 크기).
3) BIGFILE 끝(원래 끝 = UDF 앵커 섹터 자리)부터 덧붙임(2048 정렬, 항목 오프셋만 바꿈): locals.bin(번역), font.ini(Files 에 kfont0..N), ps2english\kfontN.raw(새 항목).
4) BIGFILE 머리(개수·해시 오름차순·{크기, 오프셋, 0}) 다시 씀 — 첫 파일(43008) 앞에 들어가야 함.
5) BIGFILE 크기(ISO9660·UDF) · 볼륨 크기 · UDF 파티션·앵커(isofs.grow).
6) 동영상 work/build/movie/*.PSS 가 있으면 원래 자리에 같은 크기로 덮어씀."""
import os, sys, struct, shutil, hashlib, glob, json, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import bigfile3, isofs, hook, kenc, krfont3, locals_build, mul_build, mulsub, area_render, gallery_render, code_screen, pages_render
SEC = 2048
FONT_INI = 2034; LOCALS = 2141

def kfont_pages(chars):
    pages = []
    for p in range(0, len(chars), krfont3.PER_PAGE):
        raw, idx = krfont3.page(chars[p:p + krfont3.PER_PAGE]); pages.append(raw)
    return pages

def font_ini(orig, npages):
    names = ','.join(['trebuchet'] + ['kfont%d' % i for i in range(npages)])
    s = orig.decode('latin1'); out = []; sec = None
    for line in s.split('\n'):
        st = line.strip()
        if st.startswith('['): sec = st
        if sec in ('[Default]', '[DefaultPAL]') and st.replace(' ', '').lower() == 'files=trebuchet':
            line = 'Files = ' + names + ('\r' if line.endswith('\r') else '')
        out.append(line)
    r = '\n'.join(out).encode('latin1'); assert r.count(b'kfont0') == 2, r[:200]
    return r

def main(out_iso):
    big = bigfile3.Big(); B = big.B
    chars = kenc.load_chars()
    # 바뀌는 파일 모으기
    slus = open(os.path.join(ROOT, 'work/SLUS_207.73'), 'rb').read()
    pt, info = hook.patches(slus)
    table = mul_build.ko_table(chars); st = collections.Counter(); muls = {}
    for i in range(big.n):
        d = big.data(i)
        if not mulsub.is_mul(d): continue
        nd = mul_build.rebuild(d, table, st)
        if nd != d: muls[i] = nd
    print('MUL', len(muls), '파일', dict(st))
    for i, raw in list(area_render.build(big).items()) + list(gallery_render.build(big).items()) + list(code_screen.build(big).items()) + list(pages_render.build(big).items()):
        assert len(raw) == big.ent[i][0]; muls[i] = raw
    print('제자리 파일 합계', len(muls))
    loc = locals_build.build(big.data(LOCALS), chars)
    pages = kfont_pages(chars)
    ini = font_ini(big.data(FONT_INI), len(pages))
    # 새 항목 해시
    H = {h: i for i, h in enumerate(big.hashes)}
    news = []
    for k, raw in enumerate(pages):
        # 게임 버그(0x13BD7C~: 쉼표로 나눌 때 시작 위치를 안 옮김) → k번째 장 이름 = «trebuchet,kfont0,…,kfontk»
        h = bigfile3.path_hash('ps2english\\' + ','.join(['trebuchet'] + ['kfont%d' % j for j in range(k + 1)]) + '.raw'); assert h not in H, '해시 겹침'
        news.append((h, raw))
    appended = [(LOCALS, loc), (FONT_INI, ini)] + news
    # 복사
    print('ISO 복사…'); shutil.copyfile(bigfile3.ISO, out_iso)
    fh = open(out_iso, 'r+b'); fs = isofs.IsoFs(fh)
    slba, ssz, _ = fs.iso['SLUS_207.73']
    for off, new, old in pt:
        fh.seek(slba * SEC + off); assert fh.read(len(old)) == old; fh.seek(slba * SEC + off); fh.write(new)
    for i, nd in muls.items():
        fh.seek(B + big.ent[i][1]); fh.write(nd)
    # 덧붙이기
    blba, bsz, _ = fs.iso['BIGFILE.DAT']; assert blba * SEC == B
    pos = (bsz + SEC - 1) // SEC * SEC
    ent = {h: list(e) for h, e in zip(big.hashes, big.ent)}
    for key, data in appended:
        if isinstance(key, int) and key < big.n: h = big.hashes[key]
        else: h = key
        fh.seek(B + pos); fh.write(data)
        ent[h] = [len(data), pos, 0]
        pos = (pos + len(data) + SEC - 1) // SEC * SEC
    newsize = pos
    # 머리
    hs = sorted(ent); hdr = struct.pack('<I', len(hs)) + struct.pack('<%dI' % len(hs), *hs) + b''.join(struct.pack('<3I', *ent[h]) for h in hs)
    first = min(e[1] for e in big.ent); assert len(hdr) <= first, (len(hdr), first)
    fh.seek(B); fh.write(hdr)
    fs.set_file('BIGFILE.DAT', blba, newsize)
    total = blba + newsize // SEC + 1
    fh.seek(total * SEC - 1); fh.write(b'\0'); fh.flush()
    fs.grow(total)
    # 동영상
    for p in sorted(glob.glob(os.path.join(ROOT, 'work/build/movie/*.PSS'))):
        nm = 'PSS/' + os.path.basename(p).upper(); lba, sz, _ = fs.iso[nm]
        d = open(p, 'rb').read(); assert len(d) == sz, nm
        fh.seek(lba * SEC); fh.write(d); print('동영상', nm)
    fh.close()
    print('훅', {k: hex(v) for k, v in info.items()}, '· locals', len(loc), '· 글자 장', len(pages), '· BIGFILE', bsz, '→', newsize, '· 섹터', total)
    return dict(muls=len(muls), loc=len(loc), pages=len(pages), total=total)

if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(ROOT, 'work/out/Legacy of Kain - Defiance (USA).iso')
    main(out)
