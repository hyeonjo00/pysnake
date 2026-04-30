[🇰🇷 한국어](README.md) | [🇺🇸 English](README.en.md) | [🇯🇵 日本語](README.ja.md)

---

# 🐍 PySnake 2D

Python과 Ursina 엔진으로 제작한 2D 스네이크 게임입니다.  
귀여운 마우스를 먹으며 성장하고, 어둠 속 사냥꾼을 피해 살아남으세요.

---

## 📸 Screenshots

![Gameplay](docs/screenshots/gameplay.png)
![UI](docs/screenshots/ui.png)
![Game Over](docs/screenshots/gameover.png)

---

## ✨ 특징

- **유연한 뱀 이동** — 트레일 기반 세그먼트 시스템으로 자연스러운 곡선 이동
- **5종 먹이** — 일반 마우스, 황금, 속도 부스트, 실드, 점수 배율
- **적 AI** — 플레이어를 추격하는 헌터 (가속, 경로 흔들림, 무작위성 혼합)
- **콤보 시스템** — 연속 포식으로 보너스 점수 획득
- **파워업 HUD** — 남은 시간 표시 바와 상태 패널
- **카메라 효과** — 속도 연동 줌, 피격 시 화면 흔들림
- **캐릭터 애니메이션** — 마우스 (유휴 bobbing, 수염 떨림), 헌터 (보행, 눈 발광 펄스)

---

## 🎮 게임 개념

플레이어는 녹색 뱀을 조종하여 필드에 등장하는 마우스(먹이)를 포식합니다.  
먹이를 먹을수록 몸이 길어지고 속도가 상승하며, 시간이 지날수록 난이도가 높아집니다.  
검은 실루엣의 헌터가 플레이어를 추격하며, 접촉 시 게임 오버입니다.  
실드 파워업 중에는 헌터를 역으로 처치할 수 있습니다.

---

## 🛠 기술 스택

| 항목 | 내용 |
|------|------|
| 언어 | Python 3.10+ |
| 엔진 | [Ursina Engine](https://www.ursinaengine.org/) (Panda3D 기반) |
| 렌더링 | 직교 투영(Orthographic), 절차적 Circle 메시 |
| 물리 | 직접 구현 (지수 평활, 벡터 스티어링) |
| UI | Ursina Entity / Text 기반 HUD |

---

## 🚀 실행 방법

```bash
pip install ursina
python main.py
```

**조작키**

| 키 | 동작 |
|----|------|
| A / ← | 좌회전 |
| D / → | 우회전 |
| W / ↑ | 가속 |
| S / ↓ | 감속 |
| Space | 시작 / 재시작 |
| Escape | 종료 |

---

## 🔮 향후 계획

- 로컬 멀티플레이어 지원
- 레벨 선택 및 맵 다양화
- 사운드 및 음악 추가
- 리플레이 기록 시스템
- 웹 빌드 (Pygbag)

---

## 📄 기술 문서

- [기술 백서 (한국어)](docs/whitepaper_ko.md)
- [Technical Whitepaper (English)](docs/whitepaper_en.md)
