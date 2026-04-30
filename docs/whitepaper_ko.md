# PySnake 2D — 기술 백서

[🇰🇷 한국어](whitepaper_ko.md) | [🇺🇸 English](whitepaper_en.md)

---

## 목차

1. [개요](#1-개요)
2. [시스템 아키텍처](#2-시스템-아키텍처)
3. [게임 메카닉](#3-게임-메카닉)
4. [적 AI 행동](#4-적-ai-행동)
5. [렌더링 및 UI 시스템](#5-렌더링-및-ui-시스템)
6. [도전 과제와 해결책](#6-도전-과제와-해결책)
7. [향후 계획](#7-향후-계획)

---

## 1. 개요

PySnake 2D는 Python과 Ursina Engine을 기반으로 제작된 아케이드 스네이크 게임입니다. 이 프로젝트는 외부 물리 엔진 없이 순수 Python으로 뱀의 체형 추종, 적 AI 스티어링, 화면 효과를 직접 구현하는 것을 목표로 합니다.

**핵심 설계 원칙:**

- 외부 의존성 최소화: Ursina만으로 렌더링, 입력, 씬 관리를 처리
- 프레임레이트 독립: 모든 이동과 보간에 `dt`(delta time) 적용
- 역할 분리: `Player`, `Enemy`, `Food`, `GameManager`, `CameraController` 모듈 독립

---

## 2. 시스템 아키텍처

### 모듈 구성

```
main.py              — 앱 초기화, 윈도우 설정
game_manager.py      — 게임 상태 관리, 스폰, 충돌, UI, 이펙트
player.py            — 플레이어 뱀 (이동, 성장, 파워업, 렌더링)
enemy.py             — 적 헌터 (AI 스티어링, 애니메이션, 경고 아우라)
food.py              — 먹이 마우스 (타입, 유휴 애니메이션, 빌드)
camera_controller.py — 카메라 추종, 줌, 흔들림
```

### 게임 루프 흐름

```
app.run()
  └─ GameManager.update()
       ├─ CameraController.update()
       ├─ 먹이 충돌 검사 → _collect_food()
       ├─ 자기 몸 충돌 검사 → game_over()
       ├─ 적 충돌 검사 → game_over() or 처치
       ├─ 적 스폰 타이머
       └─ HUD 업데이트
```

Ursina의 `Entity.update()` 메서드가 매 프레임 자동 호출되므로, `Player`, `Enemy`, `Food` 각각이 자체 `update()`를 가집니다.

### 충돌 감지

별도의 물리 엔진 없이 XY 거리 제곱 비교를 사용합니다.

```python
def _xy_distance_sq(a, b):
    dx = a.x - b.x
    dy = a.y - b.y
    return dx * dx + dy * dy
```

제곱근 연산을 생략해 매 프레임 다수 개체 간 비교 비용을 절감합니다.

---

## 3. 게임 메카닉

### 3.1 뱀 이동 및 체형 추종

뱀의 이동은 **트레일 큐(deque)** 기반으로 구현됩니다. 헤드가 이동할 때마다 일정 간격(`trail_resolution = 0.035`)으로 위치를 기록하고, 각 세그먼트는 트레일을 일정 거리(segment_spacing = 0.82) 따라 걸어가며 배치됩니다.

```python
def _walk_trail(self, target_dist):
    accumulated = 0.0
    for point in self.trail:
        length = (point - prev).length()
        if accumulated + length >= target_dist:
            return prev + (point - prev) * ((target_dist - accumulated) / length)
        accumulated += length
        prev = point
```

이 방식은 세그먼트 수와 무관하게 동일한 알고리즘으로 확장됩니다.

### 3.2 방향 및 속도 제어

입력을 즉시 적용하지 않고 지수 평활(exponential smoothing)로 부드럽게 보간합니다.

```python
# 지수 평활 유틸리티
def _exp_step(rate, dt):
    return 1.0 - math.exp(-rate * dt)
```

회전 입력 → `_turn_input` 보간 → ease-out cubic 적용 → `heading` 갱신 순서로 처리되어 즉각 반응하면서도 관성감이 유지됩니다.

### 3.3 먹이 시스템

| 타입 | 확률 | 점수 | 효과 |
|------|------|------|------|
| food | 70% | 10 | 성장 |
| golden | 10% | 35 | 성장 |
| speed | 8% | 15 | 6초 속도 부스트 |
| shield | 8% | 20 | 8초 실드 |
| multiplier | 4% | 15 | 10초 점수 ×2 |

### 3.4 난이도 스케일링

```python
def _difficulty(self):
    return min(18.0, self.elapsed_time / 18.0 + self.score / 120.0)
```

경과 시간과 점수를 모두 반영하며, 최대값 18.0으로 상한을 두어 극단적 난이도를 방지합니다. 이 값은 적 스폰 간격, 최대 적 수, 적 기본 속도에 동시 영향을 줍니다.

### 3.5 세계 경계 처리

벽에 부딪히는 대신 반대편으로 워프합니다. 워프 시 트레일 큐를 초기화하여 세그먼트가 화면을 가로지르는 시각적 오류를 방지합니다.

---

## 4. 적 AI 행동

### 4.1 스티어링 혼합

헌터는 세 가지 힘의 가중 합으로 이동 방향을 결정합니다.

```python
desired = chase + wobble * 0.16 + self.random_dir * randomness
```

| 요소 | 설명 |
|------|------|
| `chase` | 플레이어 방향 단위 벡터 |
| `wobble` | `sin(time)` 기반 측면 진동 (예측을 어렵게) |
| `random_dir` | 일정 간격으로 무작위 갱신되는 방향 벡터 |

거리가 8 미만일 때 무작위성 가중치를 줄여(`0.18 → 0.10`) 근거리에서 더 정확하게 추격합니다.

### 4.2 속도 제어

헌터는 즉시 최고 속도에 도달하지 않고 가속도로 수렴합니다.

```python
self.current_speed = lerp(
    self.current_speed,
    self.max_speed,
    self._exp_step(self.acceleration, dt),
)
```

`acceleration` 값은 헌터마다 `random.uniform(2.4, 3.8)`로 개체별로 다르며, 개체군 행동에 자연스러운 분산을 부여합니다.

### 4.3 스폰 위치 선택

플레이어로부터 최소 15, 최대 30 거리의 무작위 위치에 스폰합니다. 12번 재시도하여 최소 거리 조건을 만족하는 지점을 탐색합니다.

### 4.4 경고 아우라

헌터 주변의 붉은 원형 아우라는 플레이어와의 거리에 따라 불투명도와 크기가 동적으로 변합니다.

```python
near = max(0.0, 1.0 - min(to_player.length(), 12.0) / 12.0)
pulse = 1.42 + math.sin(time.time() * (5.5 + near * 3.0)) * (0.15 + near * 0.12)
```

가까울수록 더 빠르게, 더 강하게 맥동하여 플레이어에게 위험을 직관적으로 전달합니다.

---

## 5. 렌더링 및 UI 시스템

### 5.1 절차적 캐릭터 빌드

캐릭터는 단일 스프라이트가 아닌 여러 `Entity` 부품으로 구성됩니다. `_add_part()` 헬퍼가 부모 엔티티에 자식을 추가하고 `parts` 리스트에 등록하여, `cleanup()` 시 일괄 파괴합니다.

**마우스(Food) 구성 부품:**  
본체(Circle) → 꼬리(quad) → 귀×2 → 내이×2 → 주둥이 → 눈×2 → 코 → 수염×2 → 글로우

**헌터(Enemy) 구성 부품:**  
몸통(quad) → 머리(Circle) → 모자 챙/꼭대기 → 팔×2 → 다리×2 → 깃(collar) → 눈×2

### 5.2 스폰 애니메이션

새 엔티티는 `scale = (0.01, 0.01, 1)` 상태로 생성되어 `_spawn_t` 타이머로 크기를 보간합니다.

```python
overshoot = ease * (1.0 + math.sin(t * math.pi) * 0.25 * (1.0 - t))
self.scale = self.base_scale * overshoot
```

`sin` 기반 오버슈트로 스프링 느낌을 연출합니다.

### 5.3 카메라 시스템

카메라는 플레이어의 이동 방향으로 약간 앞서 위치(lead)하며, 속도에 비례해 FOV를 확대합니다.

```python
lead_x = self.target.x + self.target.direction.x * self.lead_amount * speed_ratio
target_fov = self.base_view + speed_ratio * 3.5
```

화면 흔들림은 `sin/cos(time * 고주파수)` 조합으로 비주기적 패턴을 만듭니다.

### 5.4 HUD 설계

HUD는 Ursina의 `camera.ui` 공간에 배치되어 카메라 이동과 무관하게 고정됩니다. 모든 요소는 `visible` 토글로만 표시/숨김 처리되며 재생성하지 않습니다. 점수는 즉시 갱신되지 않고 `dt * 12.0`으로 롤링 표시됩니다.

---

## 6. 도전 과제와 해결책

### 세그먼트 위치 정확도

**문제:** 세그먼트 수가 많아질수록 트레일 큐의 길이와 정밀도가 부족해 세그먼트가 잘못된 위치에 배치됨.  
**해결:** `trail_resolution = 0.035`의 촘촘한 샘플링과 `needed` 계산으로 큐 길이를 동적으로 관리합니다.

```python
needed = int((len(self.body_segments) + 2) * self.segment_spacing / self.trail_resolution) + 80
```

### 워프 시 세그먼트 시각 오류

**문제:** 플레이어가 경계를 넘어 워프하면 이전 위치의 트레일이 남아 세그먼트가 화면 전체를 가로지름.  
**해결:** 워프 발생 시 `_seed_trail()`을 호출하여 현재 위치와 방향 기준으로 트레일을 재초기화합니다.

### 적 개체 수 관리

**문제:** 적이 많아질수록 스폰 위치 탐색 비용이 증가.  
**해결:** `max_enemies = min(14, 3 + int(diff))`로 상한을 두고, 스폰 시 12회 재시도로 비용을 O(1)에 수렴시킵니다.

### UI 계층 깊이

**문제:** Ursina에서 UI 요소의 렌더링 순서가 명확하지 않아 겹침 오류 발생.  
**해결:** `z` 값을 `ui_bg_z`, `ui_panel_z`, `ui_decor_z`, `ui_text_z` 네 단계로 정의하여 일관된 레이어 순서를 유지합니다.

---

## 7. 향후 계획

| 항목 | 설명 |
|------|------|
| 로컬 멀티플레이 | 화면 분할 없이 동일 필드에서 두 플레이어 경쟁 |
| 사운드 시스템 | 먹이 포식, 파워업, 게임 오버 효과음 및 BGM |
| 맵 다양화 | 장애물, 좁은 통로, 테마 기반 배경 |
| 웹 빌드 | Pygbag를 통한 브라우저 실행 지원 |
| 리플레이 | 세션 데이터 직렬화 및 재생 |
