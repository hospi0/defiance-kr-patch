# -*- coding: utf-8 -*-
r"""SLUS_207.73 한글 훅 — 아무도 부르지 않는 함수 자리 0x167DB0~0x1688FC(2,892 B, jal·분기·포인터·런타임 램 참조 0 확인)에 코드.
  0x13CCE0  jal 0x13C508(글자 그리기, a0=&font*, a1=기록, a2=글자, s1=글자 포인터) → K_DRAW
  0x13CFD4  jal 0x13C8C0(글자 폭, a0=&font*, a1=&폭, a2=&높이(0), a3=글자, s1=글자 포인터) → K_WIDTH
한글 = 앞 바이트(0x81~0x99, 0x8A 제외) + 뒤 0xA0~0xFF. 앞 바이트는 폭 0·안 그림. 뒤 바이트는 s1-1 이 앞 바이트일 때만 한글.
한글 글자: 글꼴 구조체(+0x0C 파일 배열, +0x10 높이, +0x18 글자 표, +0x224/+0x228 배율)를 잠깐 바꿔 원래 함수를 'A'(표 0번)로 부름 →
  표 0번 = TMP{폭 18, 0, x, y} · 파일 배열 = 원래 + 8·(장+1)(font.ini Files 의 trebuchet 뒤 kfont0..) · 높이 21 · 배율 0.75 → 되돌림.
  파일 수(+0x08)가 장+2 보다 적으면(다른 글꼴) 폭 0·안 그림."""
import os, sys, struct
import keystone
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import krfont3
CAVE, CAVE_END = 0x167DB0, 0x1688FC
DRAW, WIDTH = 0x13C508, 0x13C8C0
SITE_DRAW, SITE_WIDTH = 0x13CCE0, 0x13CFD4
PER = krfont3.PER_PAGE

ASM = r'''
.set noreorder
  j k_draw
  nop
  j k_width
  nop
k_draw:
  andi $t0, $a2, 0xff
  move $v1, $ra
  bal kclass
  nop
  move $ra, $v1
  beqz $v0, d_orig
  addiu $t1, $zero, 1
  beq $v0, $t1, d_zero
  nop
  lw $t0, 0($a0)
  lw $t1, 8($t0)
  addiu $t2, $t7, 2
  slt $t3, $t1, $t2
  bnez $t3, d_zero
  nop
  addiu $sp, $sp, -48
  sw $ra, 0($sp)
  sw $t0, 4($sp)
  bal kswap
  nop
  lw $t0, 4($sp)
  lw $t1, 12($sp)
  sll $t2, $t7, 3
  addu $t1, $t1, $t2
  addiu $t1, $t1, 8
  sw $t1, 0xc($t0)
  addiu $t1, $zero, CH
  sb $t1, 0x10($t0)
  jal DRAW
  addiu $a2, $zero, 0x41
  lw $t0, 4($sp)
  bal krestore
  nop
  lw $ra, 0($sp)
  jr $ra
  addiu $sp, $sp, 48
d_zero:
  mtc1 $zero, $f0
  jr $ra
  nop
d_orig:
  j DRAW
  nop

k_width:
  andi $t0, $a3, 0xff
  move $v1, $ra
  bal kclass
  nop
  move $ra, $v1
  beqz $v0, w_orig
  addiu $t1, $zero, 1
  beq $v0, $t1, w_zero
  nop
  lw $t0, 0($a0)
  lw $t1, 8($t0)
  addiu $t2, $t7, 2
  slt $t3, $t1, $t2
  bnez $t3, w_zero
  nop
  addiu $sp, $sp, -48
  sw $ra, 0($sp)
  sw $t0, 4($sp)
  bal kswap
  nop
  jal WIDTH
  addiu $a3, $zero, 0x41
  lw $t0, 4($sp)
  bal krestore
  nop
  lw $ra, 0($sp)
  jr $ra
  addiu $sp, $sp, 48
w_zero:
  beqz $a1, w_z2
  nop
  sw $zero, 0($a1)
w_z2:
  jr $ra
  nop
w_orig:
  j WIDTH
  nop

# kclass: t0 = 글자 바이트, s1 = 포인터 → v0 = 0 원래 · 1 앞 바이트 · 2 한글(t7 = 장, t5 = 글자 칸 {폭, 0, x, y})
# 쓰는 레지스터: v0 t1..t9 (a0..a3 보존)
kclass:
  addiu $t1, $t0, -0x81
  sltiu $t2, $t1, 0x19
  beqz $t2, kc_trail
  addiu $t3, $zero, 0x8a
  beq $t0, $t3, kc_orig
  nop
  jr $ra
  addiu $v0, $zero, 1
kc_trail:
  sltiu $t2, $t0, 0xa0
  bnez $t2, kc_orig
  nop
  lbu $t4, -1($s1)
  addiu $t1, $t4, -0x81
  sltiu $t2, $t1, 0x19
  beqz $t2, kc_orig
  addiu $t3, $zero, 0x8a
  beq $t4, $t3, kc_orig
  sltiu $t2, $t4, 0x8b
  xori $t2, $t2, 1
  subu $t1, $t1, $t2
  sll $t5, $t1, 5
  sll $t6, $t1, 6
  addu $t5, $t5, $t6
  addiu $t6, $t0, -0xa0
  addu $t5, $t5, $t6
  addiu $t6, $zero, PER
  divu $zero, $t5, $t6
  mflo $t7
  mfhi $t8
  sltiu $t2, $t8, TOPN
  beqz $t2, kc_rows
  nop
  sll $t5, $t8, 4
  sll $t6, $t8, 1
  addu $t5, $t5, $t6
  addiu $t5, $t5, 16
  b kc_xy
  move $t6, $zero
kc_rows:
  addiu $t8, $t8, -TOPN
  addiu $t6, $zero, COLS
  divu $zero, $t8, $t6
  mflo $t9
  mfhi $t6
  sll $t5, $t6, 4
  sll $t6, $t6, 1
  addu $t5, $t5, $t6
  addiu $t9, $t9, 1
  sll $t6, $t9, 4
  sll $t2, $t9, 2
  addu $t6, $t6, $t2
  addu $t6, $t6, $t9
kc_xy:
  sll $t5, $t5, 16
  sll $t6, $t6, 24
  or $t5, $t5, $t6
  ori $t5, $t5, CW
  jr $ra
  addiu $v0, $zero, 2
kc_orig:
  jr $ra
  move $v0, $zero

# kswap: t0 = 글꼴, 스택(호출자 틀) 8..27 에 원래 값, 28 에 글자 칸(t5) → 표를 28(sp)로·배율 바꿈. ★코드 쪽(0x168xxx)에 쓰지 않음 — PCSX2 재컴파일러가 자기 수정 코드로 보고 블록을 지워 «Jump to unmapped recLUT page»(12-14)
kswap:
  lw $t1, 0x18($t0)
  sw $t1, 8($sp)
  lw $t1, 0xc($t0)
  sw $t1, 12($sp)
  lbu $t1, 0x10($t0)
  sw $t1, 16($sp)
  lw $t1, 0x224($t0)
  sw $t1, 20($sp)
  lw $t1, 0x228($t0)
  sw $t1, 24($sp)
  sw $t5, 28($sp)
  addiu $t1, $sp, 28
  sw $t1, 0x18($t0)
  lui $t1, 0x3f40
  sw $t1, 0x224($t0)
  jr $ra
  sw $t1, 0x228($t0)
krestore:
  lw $t1, 8($sp)
  sw $t1, 0x18($t0)
  lw $t1, 12($sp)
  sw $t1, 0xc($t0)
  lw $t1, 16($sp)
  sb $t1, 0x10($t0)
  lw $t1, 20($sp)
  sw $t1, 0x224($t0)
  lw $t1, 24($sp)
  jr $ra
  sw $t1, 0x228($t0)
'''

def assemble():
    ks = keystone.Ks(keystone.KS_ARCH_MIPS, keystone.KS_MODE_MIPS64 + keystone.KS_MODE_LITTLE_ENDIAN)
    src = '\n'.join(l for l in ASM.split('\n') if not l.lstrip().startswith('#'))
    import re as _re
    REG = {'zero':0,'v0':2,'v1':3,'a0':4,'a1':5,'a2':6,'a3':7,'t0':8,'t1':9,'t2':10,'t3':11,'t4':12,'t5':13,'t6':14,'t7':15,'s1':17,'t8':24,'t9':25,'sp':29,'ra':31}
    src = _re.sub(r'\$(zero|v0|v1|a[0-3]|t[0-9]|s1|sp|ra)\b', lambda m: '$%d' % REG[m.group(1)], src)
    src = src.replace('mtc1 $0, $f0', 'mtc1 $0, $f0')
    for k, v in dict(CH=krfont3.CH, CW=krfont3.CW, PER=PER, TOPN=krfont3.TOPN, COLS=krfont3.COLS, DRAW=DRAW, WIDTH=WIDTH).items():
        src = src.replace(' ' + k + '\n', ' 0x%x\n' % v).replace(', ' + k + '\n', ', 0x%x\n' % v).replace('-' + k + '\n', '-0x%x\n' % v)
    # 두 번: 길이 → TMP 주소
    tmp = CAVE + 0x800
    for _ in range(2):
        s = src.replace('%hi(TMPADDR)', '0x%x' % ((tmp + 0x8000) >> 16)).replace('%lo(TMPADDR)', str(((tmp & 0xFFFF) ^ 0x8000) - 0x8000))
        enc, _n = ks.asm(s, CAVE)
        code = bytes(enc)
        tmp = (CAVE + len(code) + 15) & ~15
    labels = {}
    kw = CAVE + 8
    blob = code + b'\0' * (tmp - CAVE - len(code)) + b'\0' * 16
    assert CAVE + len(blob) <= CAVE_END
    return blob, CAVE, kw, tmp


def jal(t): return struct.pack('<I', 0x0C000000 | ((t >> 2) & 0x3FFFFFF))

def patches(slus):
    """→ [(파일 오프셋, 새 바이트, 원래 바이트)]"""
    blob, kd, kw, tmp = assemble()
    OFF = 0xFF000
    out = [(CAVE - OFF, blob, slus[CAVE - OFF:CAVE - OFF + len(blob)])]
    for site, old, new in [(SITE_DRAW, DRAW, kd), (SITE_WIDTH, WIDTH, kw)]:
        assert slus[site - OFF:site - OFF + 4] == jal(old), hex(site)
        out.append((site - OFF, jal(new), jal(old)))
    # 자막 기본값 켬(언어 0 = 영어 칸 = 한글): 0x20CD48 «sh $a1(-1), 0x26($v1)» → «sh $zero, 0x26($v1)»
    #  부팅 때 -1(꺼짐)이라 다크 크로니클·오프닝이 무자막판(INTRO·END)으로 나오고 장면 자막도 안 나옴(하스피 12-14). 켬/끔 전환 0x218B28 은 그대로.
    old = struct.pack('<I', 0xA4650026); new = struct.pack('<I', 0xA4600026)
    assert slus[0x20CD48 - OFF:0x20CD48 - OFF + 4] == old
    out.append((0x20CD48 - OFF, new, old))
    return out, dict(k_draw=kd, k_width=kw, tmp=tmp, size=len(blob))

if __name__ == '__main__':
    s = open(os.path.join(os.path.dirname(HERE), 'work', 'SLUS_207.73'), 'rb').read()
    p, info = patches(s)
    print({k: hex(v) for k, v in info.items()})
