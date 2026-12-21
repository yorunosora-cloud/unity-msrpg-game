using System;

/// <summary>스킬 종류 (설계도 22 §4-2). Passive/FormChange는 P3~P4에서 사용.</summary>
/// <summary>Damage 효과의 기준 공격력(23-G).</summary>
public enum DamageBasis { CasterAtk, TargetAtk }

/// <summary>Damage 효과 위력을 상황에 비례해 키우는 방식(23-G).</summary>
public enum ScaleBy { None, SpeedDiff, MoveSpeedRatio, Height }

public enum SkillKind { Active, Passive, FormChange, Combo }   // Combo: 표식 연계기 — 슬롯 키로 발동하지 않고 SynergyResolver가 실행

/// <summary>조합 가능한 스킬 효과 종류 (설계도 22 §4-3).</summary>
public enum SkillEffectType
{
    Damage,          // value = Atk 배율
    Heal,            // value = 대상 MaxHp 비율
    Shield,          // value = 대상 MaxHp 비율, duration
    StatBuff,        // stat, value = 배율, duration
    StatDebuff,      // stat, value = 배율(<1), duration (적 대상)
    Dot,             // value = 시전자 Atk 대비 초당 비율, duration
    Slow,            // value = 이동속도 배율, duration
    Stun,            // duration
    DamageTakenMult, // value = 받는 피해 배율, duration (적 대상=취약, 아군 대상=피해 감소)
    Knockback,       // value = 거리(m), 적 대상
    Pull,            // value = 거리(m), 적 대상(시전자 방향으로 견인)
    Mark,            // 속성 표식 (03 시너지)
    SelfDamage,      // value = 자신 MaxHp 비율 소모(최소 1 남김)
    RestoreMp,       // value = 대상 MaxMp 비율
    Cleanse,         // 해로운 상태 해제
    Teleport,        // 전투 시작 위치로 이동(영벡터, 패시브)
    Reflect,         // value = 받은 피해의 비율을 공격자에게 반환(패시브 OnHitTaken, target=Attacker)
    Launch,          // value = 띄우는 높이(m), duration = 행동불능 시간(초). 스턴 + 공중에 띄우는 연출(적 대상)
    ReverseMove,     // duration = 반전 시간(초). 적 이동방향 반전(적 대상)
    Dispel,          // 대상의 이로운 상태 효과 해제(적 대상)
    RandomizeElement, // 대상의 공격 속성을 무작위 속성으로 바꾼다(적 대상)
    Converge,        // 자신과 대상이 각각 거리의 절반씩 서로에게 이동(도르래, 적 대상)
    SelfKnockback,   // value = 거리(m). 가장 가까운 적의 반대 방향으로 자신이 밀려난다(적 대상 범위 기준)
    Blink,           // value = 최대 거리(m). 전방 순간이동, 장애물 앞에서 멈춤(자신)
    Bind,            // 결합: duration초 동안 대상을 스턴시켜 끌고 다니며 interval마다 value×공격력 피해(적 대상, 보스·CC 면역 제외)
    RandomBlink,     // value = 반경(m). 근처 임의 위치로 순간이동(패시브 효과, 부활 위치)
    Taunt,           // duration = 도발 시간(초). 적이 감지 범위와 상관없이 시전자를 추적한다(적 대상, 보스 면역)
    StoreDamage,     // value = 방출 배율, duration = 저장 시간(초), areaRadius = 방출 반경(m). 받은 피해를 모았다가 끝나면 주변에 방출(자신 대상)
}

/// <summary>스킬 효과 1건. 한 스킬이 여러 효과(피해 + 둔화 + 아군 버프)를 낸다.</summary>
[Serializable]
public struct SkillEffectEntry
{
    public SkillEffectType type;
    public TargetScope     target;
    public StatKind        stat;        // StatBuff / StatDebuff 전용
    public float           value;
    public float           duration;
    public int             maxStacks;   // 0/1 = 스택 없음
    public int             targetCap;   // "최대 N명"(0=제한 없음). 아군 대상은 자신 포함
    public float           areaRadius;  // >0이면 스킬 형태 대신 적중 지점 중심 이 반경(콤프턴 1.0)
    public float           milestoneValue;     // Lv.3 교체값(0=교체 없음)
    public float           milestoneDuration;
    public string          whenForm;     // OnFormChange 패시브: 새 폼이 이 id일 때만 적용(비면 항상)
    public bool            consumeOnHit; // 버프가 다음 공격 행동에서 소모됨(가속도·양자화)

    // 계산 경로(23-G) — Damage 효과 전용
    public DamageBasis     damageBasis;          // CasterAtk(기본) / TargetAtk(상대 공격력 기반)
    public bool            ignoreEvasion;        // 대상의 회피를 무시하고 명중
    public bool            ignoreDefense;        // 방어력·약점 무시 고정 피해
    public ScaleBy         scaleBy;              // 상황 비례 위력: 위력 ×(1+bonus)
    public float           scaleCoeff;           // SpeedDiff: 속도 1당 증분
    public float           scaleCap;             // 최대 증분(+100% = 1)
    public float           milestoneScaleCap;    // Lv.3 교체 상한(0=교체 없음)
    public float           critMult;             // 급소 배율(0=급소 없음)
    public float           critHalfAngle;        // 조준 중앙 ±각도 안이면 급소
    public string          branchGroup;          // 같은 그룹에서 행동마다 branchId 하나만 균등 확률로 적용
    public string          branchId;

    public float           interval;             // Bind: 펄스 간격(초, 0이면 0.5)
    public int             chainCount;           // Damage: 연쇄 총 대상 수(0=연쇄 없음)
    public int             milestoneChainCount;  // Lv.3 교체값
    public float           chainRange;           // 연쇄 거리(m, 0이면 3)
    public AttackElement   elementMask;          // DamageTakenMult: 이 공격 속성에만 적용(없으면 전체)
    public bool            elementInvert;        // true면 그 속성이 아닌 공격에만 적용

    public string          markId;       // Mark 효과: 이 이름의 표식을 duration초(milestoneDuration, 난이도 배율) 동안 건다. 비면 속성 표식

    // 카운터 연동(23-A). counterId "@recent" = 최근 counterWindow초 안에 쓴 서로 다른 스킬 수
    public string          counterId;
    public CounterMode     counterMode;           // Damage: None=무시 / Linear=base+coeff×n / Quadratic=base+coeff×n²
    public float           counterCoeff;
    public float           milestoneCounterCoeff; // Lv.3 교체 계수(0=교체 없음)
    public bool            counterConsume;        // 행동 후 카운터 전부 소모
    public bool            requireCounterFull;    // 카운터가 가득일 때만 이 효과 적용
    public float           counterWindow;         // "@recent" 전용 창(초, 0이면 5)
}
