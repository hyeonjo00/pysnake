[한국어](README.md) | [English](README.en.md) | [日本語](README.ja.md)

---

# PySnake 2D

Python과 Ursina 엔진으로 제작한 2D 스네이크 서바이벌 게임입니다. 트레일 기반 세그먼트 이동, 적 AI 스티어링, 다중 파워업 시스템을 순수 Python으로 구현했습니다.

---

## Screenshots

![Gameplay](docs/screenshots/gameplay.png)
![UI](docs/screenshots/ui.png)
![Game Over](docs/screenshots/gameover.png)

---

## Features

- **뱀 이동** — 트레일 큐 기반 세그먼트 시스템으로 자연스러운 곡선 이동 구현
- **먹이 종류** — 일반, 황금, 속도 부스트, 실드, 점수 배율 총 5종
- **적 AI** — 추격, 사인파 흔들림, 무작위성을 혼합한 스티어링 동작
- **콤보 시스템** — 연속 포식으로 누적 점수 보너스 획득
- **파워업 HUD** — 활성 파워업의 잔여 시간을 실시간 바 형태로 표시
- **카메라 시스템** — 속도 연동 FOV 확대, 피격 및 이벤트 시 화면 흔들림
- **캐릭터 애니메이션** — 절차적으로 조립된 마우스와 헌터 캐릭터, 유휴 및 이동 애니메이션 포함

---

## Game Concept

플레이어는 녹색 뱀을 조종하여 필드에 분산된 마우스를 포식하며 성장합니다. 먹이를 먹을수록 몸이 길어지고 기본 속도가 상승합니다. 경과 시간과 점수에 비례해 난이도가 상승하고, 헌터가 더 자주, 더 빠르게 스폰됩니다. 헌터와 접촉하면 게임 오버이며, 실드 파워업 상태에서는 헌터를 역으로 처치할 수 있습니다.

---

## Tech Stack

| 항목 | 내용 |
|------|------|
| 언어 | Python 3.10+ |
| 엔진 | [Ursina Engine](https://www.ursinaengine.org/) (Panda3D 기반) |
| 렌더링 | 직교 투영, 절차적 Circle 메시 |
| 물리 | 직접 구현 — 지수 평활, 벡터 스티어링 |
| UI | Ursina Entity / Text 기반 HUD |

---

## Getting Started

**요구 사항:** Python 3.10 이상

```bash
pip install ursina
python main.py
```

**조작키**

| 키 | 동작 |
|----|------|
| A / 왼쪽 화살표 | 좌회전 |
| D / 오른쪽 화살표 | 우회전 |
| W / 위쪽 화살표 | 가속 |
| S / 아래쪽 화살표 | 감속 |
| Space | 시작 / 재시작 |
| Escape | 종료 |

---

## Roadmap

- 로컬 멀티플레이어 지원
- 레벨 선택 및 맵 다양화
- 사운드 효과 및 배경 음악
- 리플레이 기록 및 재생 시스템
- Pygbag를 통한 웹 빌드

---

## Documentation

- [기술 백서 (한국어)](docs/whitepaper_ko.md)
- [Technical Whitepaper (English)](docs/whitepaper_en.md)
