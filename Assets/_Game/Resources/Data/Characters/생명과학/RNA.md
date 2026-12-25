# 루나 (RNA)

## 기본 정보
- id: `runa_sr`
- nameKo: 루나 / nameEn: Runa
- (개념 모티브: RNA. RNA 글자를 살린 이름)
- continent: Biology
- country: 헬릭스 제국 (분자생물학)
- rarity: SR (학습 난이도 기준 — DNA와 같음)
- role: Dealer (단일 폼)
- gender: Female

## 스탯 (Lv.1 기준)
- hp2000 / atk35 / def10 / spd20 / mp15
- (SR 딜러 공식값 그대로)

## 프로필
- personality: 빠르고 덤벙대는 전령. 말을 전하는 순간까지만 기억하고 금방 잊어버리며, 제노비아를 언니처럼 따른다
- weapon: 채찍검
- concept: 황실의 명을 전하는 전령
- appearance:
  - 연분홍 외갈래 긴 머리
  - 짧은 전령복, 한쪽 어깨만 덮은 망토, 채찍검
  - (헬릭스 제국 국가색 포인트는 생명과학 대륙 소속 포인트를 일괄 반영할 때 추가)
- loreKo: (미작성 — 생명과학 전체 설계 완료 후 일괄 작성)

## 모션 훅
- basicAttackMotion: 채찍검을 한 줄기로 길게 휘두른다

## 획득
- gachaObtainable: true
- acquireCondition: (없음)

---

## 스킬

기본기 1개 + 스킬 4개 = 총 5개. 슬롯 키는 [26_키-배정](../../../../../../설계도/26_키-배정.md)을 따른다
(0=좌클릭/오른쪽 Shift, 1=Q, 2=R, 3=F, 4=G).

### [0/좌클릭] 휘두르기(가닥)
- skillId: `runa_s0` / ownerId: `runa_sr` / slot: 0
- skillType: Active / effectKind: Strike
- descKo: 채찍검을 한 줄기로 휘두른다.
- mpCost: 0 / cooldown: 0.8 / range: 3 / halfAngle: 25 / damageMultiplier: 0.9
- formReq/unlockCond: (없음)
- 마일스톤(Lv.3): milestoneDescKo="피해 증가", 0.9→1.1
- **사실 기반**: RNA는 보통 한 가닥이다. **게임적 설정**: 기본 공격의 이름.

### [1/Q] mRNA
- skillId: `runa_s1` / ownerId: `runa_sr` / slot: 1
- skillType: Active / effectKind: Strike / shape: Line (lineWidth 1.0)
- nameKo: mRNA (실제 용어 — 전령 RNA)
- descKo: 명령을 품고 적 사이를 곧게 달리며 벤다.
- mpCost: 4 / cooldown: 7 / range: 6 / damageMultiplier: 2.0
- 효과: 루나가 직선으로 돌진하며 경로의 적을 벰
- formReq/unlockCond: (없음)
- 마일스톤(Lv.3): milestoneDescKo="피해 증가", 2.0→2.4
- **사실 기반**: mRNA는 DNA의 유전 정보를 리보솜에 전한다. **게임적 설정**: 돌진 공격.

### [2/R] tRNA
- skillId: `runa_s2` / ownerId: `runa_sr` / slot: 2
- skillType: Active / effectKind: Aoe / shape: Circle
- nameKo: tRNA (실제 용어 — 운반 RNA)
- descKo: 주변 적의 아미노산을 빼앗아 동료에게 나른다.
- mpCost: 0 / cooldown: 16 / radius: 4 / damageMultiplier: 0.8
- 효과: 적에게 피해를 주고, 맞은 적 1마리당 파티(대기 아군 + 자신) MP 2 회복(최대 8)
- formReq/unlockCond: (없음)
- 마일스톤(Lv.3): milestoneDescKo="회복 증가", 1마리당 2→3(최대 12)
- **사실 기반**: tRNA는 아미노산을 리보솜으로 나른다. **게임적 설정**: 적의 아미노산을 빼앗아 MP를 회복하는 것.

### [3/F] RNA 간섭
- skillId: `runa_s3` / ownerId: `runa_sr` / slot: 3
- skillType: Active / effectKind: Aoe / shape: Circle
- nameKo: RNA 간섭 (실제 용어 — RNA interference)
- descKo: 적의 준비를 끊고 잠시 입을 막는다.
- mpCost: 6 / cooldown: 18 / range: 6 / radius: 2.5 / damageMultiplier: 1.6
- 효과: 적의 스킬 준비를 끊고 2초 침묵
- formReq/unlockCond: (없음)
- 마일스톤(Lv.3): milestoneDescKo="침묵 증가", 2초→3초
- **사실 기반**: 작은 RNA가 특정 유전자의 발현을 막는다. **게임적 설정**: 끊기와 침묵.
- 구현 메모: 보스는 24번 §3-6과 22번의 면역 규칙을 따른다.

### [4/G] rRNA (패시브)
- skillId: `runa_s4` / ownerId: `runa_sr` / slot: 4
- skillType: Passive / passiveTrigger: OnHit
- nameKo: rRNA (실제 용어 — 리보솜 RNA)
- descKo: 아미노산을 이어 붙여 한꺼번에 터뜨린다.
- 효과: 5회 적중하면 다음 공격이 추가 폭발(damageMultiplier 1.0, radius 1.5)
- 마일스톤(Lv.3): milestoneDescKo="필요 적중 감소", 5회→4회
- **사실 기반**: rRNA는 리보솜을 이루며 펩티드 결합을 촉매한다. **게임적 설정**: 누적 폭발.

---

## 확인 필요
- 침묵·스킬 준비 끊기, 파티 MP 회복, 누적 추가 폭발은 코드에 없으면 추가 필요.

## 수치·이름 확정 완료 (2026-12-25)
