# 제노비아 (DNA)

## 기본 정보
- id: `genovia_sr`
- nameKo: 제노비아 / nameEn: Genovia
- (개념 모티브: DNA. genome(유전체)에서 딴 이름)
- continent: Biology
- country: 헬릭스 제국 (분자생물학)
- rarity: SR (학습 난이도 기준 — 이중 나선과 복제는 고등학교에서 배움)
- role: AllRounder (단일 폼)
- gender: Female

## 스탯 (Lv.1 기준)
- hp2000 / atk20 / def20 / spd20 / mp20
- (SR 올라운더 공식값 그대로)

## 프로필
- personality: 당당하고 책임감이 강한 황위 계승자. 선대의 말을 한 글자도 틀리지 않게 외우려 하며, 작은 오류도 그냥 넘기지 못한다
- weapon: 쌍검
- concept: 제국의 설계도를 이어받은 황위 계승자
- appearance:
  - 금빛과 남색 두 갈래 머리가 꼬여 흘러내림
  - 이중 나선 문양의 황실 예복, 쌍검
  - (헬릭스 제국 국가색 포인트는 생명과학 대륙 소속 포인트를 일괄 반영할 때 추가)
- loreKo: (미작성 — 생명과학 전체 설계 완료 후 일괄 작성)

## 모션 훅
- basicAttackMotion: 쌍검을 X자로 교차해 벤다

## 획득
- gachaObtainable: true
- acquireCondition: (없음)

---

## 스킬

기본기 1개 + 스킬 4개 = 총 5개. 슬롯 키는 [26_키-배정](../../../../../../설계도/26_키-배정.md)을 따른다
(0=좌클릭/오른쪽 Shift, 1=Q, 2=R, 3=F, 4=G).

### [0/좌클릭] 베기(염기쌍)
- skillId: `genovia_s0` / ownerId: `genovia_sr` / slot: 0
- skillType: Active / effectKind: Strike
- descKo: 쌍검을 교차해 벤다.
- mpCost: 0 / cooldown: 1.0 / range: 2.6 / halfAngle: 40 / damageMultiplier: 1.0
- formReq/unlockCond: (없음)
- 마일스톤(Lv.3): milestoneDescKo="피해 증가", 1.0→1.2
- **사실 기반**: DNA의 두 가닥은 A-T, G-C 염기쌍으로 이어진다. **게임적 설정**: 기본 공격의 이름.

### [1/Q] 중심 원리
- skillId: `genovia_s1` / ownerId: `genovia_sr` / slot: 1
- skillType: Active / effectKind: Strike
- nameKo: 중심 원리 (실제 용어 — central dogma)
- descKo: 이중 나선의 검기를 날리고, 한 가닥의 검기로 잇따른 뒤, 내려찍어 터뜨린다.
- mpCost: 5 / cooldown: 9 / range: 6
- 3연타:
  1. 나선 검기(DNA): 직선 관통, damageMultiplier 0.6
  2. 단일 가닥 검기(RNA): 직선, damageMultiplier 0.6
  3. 내려찍기 폭발(단백질): 앞쪽 원형 radius 2.5, damageMultiplier 1.4
- formReq/unlockCond: (없음)
- 마일스톤(Lv.3): milestoneDescKo="마지막 타격 강화", 3타 1.4→1.8
- **사실 기반**: 유전 정보는 DNA → RNA → 단백질로 흐른다. DNA는 두 가닥, RNA는 보통 한 가닥이다. **게임적 설정**:
  세 번의 공격으로 옮긴 것.

### [2/R] 반보존적 복제
- skillId: `genovia_s2` / ownerId: `genovia_sr` / slot: 2
- skillType: Active / effectKind: HealBuff
- nameKo: 반보존적 복제 (실제 용어 — semiconservative replication)
- descKo: 가닥이 풀려 또 하나의 자신을 만든다.
- mpCost: 6 / cooldown: 22 / buffDuration: 8
- 효과: 분신이 함께 공격(위력 40%)
- formReq/unlockCond: (없음)
- 마일스톤(Lv.3): milestoneDescKo="분신 위력 증가", 40%→50%
- **사실 기반**: 복제된 DNA는 원래 가닥 하나와 새 가닥 하나를 갖는다. **게임적 설정**: 분신 공격.

### [3/F] 유전자
- skillId: `genovia_s3` / ownerId: `genovia_sr` / slot: 3
- skillType: Active / effectKind: HealBuff
- nameKo: 유전자 (실제 용어 — gene)
- descKo: 설계도를 펼쳐 동료의 힘을 끌어낸다.
- mpCost: 6 / cooldown: 20 / buffAtkMultiplier: 1.1 / buffDuration: 8
- 효과: 파티 전체(대기 아군 + 자신) 공격력·방어력 +10%
- formReq/unlockCond: (없음)
- 마일스톤(Lv.3): milestoneDescKo="증가 강화", +10%→+15%
- **사실 기반**: 유전자는 단백질 등을 만드는 정보를 담은 DNA 구간이다. **게임적 설정**: 능력치 증가.

### [4/G] 수복 (패시브)
- skillId: `genovia_s4` / ownerId: `genovia_sr` / slot: 4
- skillType: Passive
- nameKo: 수복 (실제 용어 — DNA repair)
- descKo: 틀어진 곳을 스스로 고친다.
- 효과: 12초마다 자신 HP 6% 회복, 상태이상 1개 제거
- 마일스톤(Lv.3): milestoneDescKo="회복 증가", 6%→9%
- **사실 기반**: 세포에는 손상된 DNA를 고치는 수복 체계가 있다. **게임적 설정**: 회복과 상태이상 제거.

---

## 확인 필요
- 3연타 스킬(타마다 모양이 다름)·분신 공격·주기적 회복은 코드에 없으면 추가 필요.

## 수치·이름 확정 완료 (2026-12-25)
