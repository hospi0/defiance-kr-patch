# 레거시 오브 케인: 디파이언스 (PS2 북미판 SLUS-20773) 한글 패치

Legacy of Kain: Defiance (USA) PS2판의 시험 단계(v0.9) 한글 패치입니다. 배포 묶음(xdelta)은 릴리즈에 있습니다.

## 바뀌는 것

- 게임 속 대사 자막 (MUL 흐름 안 5개 언어 칸 중 영어 칸에 한글)
- 메뉴·옵션·메모리 카드·튜토리얼·목표·아이템 (`locals.bin` + 한글 2바이트 부호)
- 한글 글꼴: font.ini `Files` 에 글자 장 5장 덧붙임 + 실행 파일 빈 함수 자리 훅(글자 그리기·폭)
- 지역 이름판·특전 갤러리 설명·배우 소개·감사의 말·비밀번호 안내 그림
- 동영상: 오프닝·엔딩(구워진 영어 자막 지우고 한글), 소울 리버 1·2 오프닝, 음성 녹음 현장 14편

## 폴더

- `tools/` — BIGFILE(`bigfile3.py`)·MUL 자막(`mulsub.py`·`mul_build.py`)·UI(`locals_build.py`)·부호(`kenc.py`)·글자 장(`krfont3.py`)·훅(`hook.py`)·
  그림(`tex32.py`·`area_render.py`·`gallery_render.py`·`pages_render.py`·`code_screen.py`)·동영상(`moviesub_d.py`·`moviesub_vs.py`)·디스크 빌드(`discbuild.py`)·배포(`make_dist.py`)
- `docs/` — 조사·작업 기록

원본 게임 데이터(ROM·그림·음성·영상·대사 원문)는 들어 있지 않습니다.
