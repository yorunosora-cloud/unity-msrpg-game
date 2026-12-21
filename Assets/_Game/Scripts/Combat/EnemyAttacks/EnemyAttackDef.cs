using System;
using System.Collections.Generic;

/// <summary>적 공격 기본 동작 9가지 (설계도 24 §3-7).</summary>
public enum AttackForm { Strike, Charge, Leap, Projectile, Line, Burst, Zone, Summon, SelfBuff }

/// <summary>
/// 적 공격 1건의 데이터(enemy_attacks.csv 1행). damage는 Lv1 원본값, DamageType: Hit / PerSecond / None.
/// 열 의미는 폼마다 다르다: Strike=length(거리)·angle / Charge·Line=width·length / Leap·Burst·Zone=radius /
/// Projectile=radius(탄 크기)·length(사거리)·speed / Zone·SelfBuff=duration.
/// </summary>
public class EnemyAttackDef
{
    public string     AttackName;
    public string     Grade;            // Mob / Normal / Strong
    public AttackForm Form;
    public int        Order = 1;
    public int        Damage;
    public string     DamageType = "Hit";
    public float      WarnSec = 0.8f;
    public float      CooldownSec = 3f;  // 이 공격 뒤 쉬는 시간
    public float      Radius, Width, Length, Angle, Speed, Duration;
    public int        Hits = 1;
    public string     EffectCodes = "";
    public string     Note = "";
    public string     Minion = "";      // Summon 전용: 불러낼 적의 도감 id
    public string     Pattern = "";     // 모양 조합·개수 규칙(AttackPattern)

    public const float ZoneDefaultDuration = 4f;
    public const float BuffDefaultDuration = 5f;

    /// <summary>부가 효과 코드 중 이 단계에서 지원하는 것(Slow·Root·Stun·Reverse·Blind·Pull·Push)을 합친다.</summary>
    public HitEffect Effects => ParseEffects(EffectCodes, out _);

    public static HitEffect ParseEffects(string codes, out List<string> unsupported)
    {
        unsupported = new List<string>();
        var fx = HitEffect.None;
        if (string.IsNullOrWhiteSpace(codes)) return fx;
        foreach (var raw in codes.Split(';'))
        {
            string c = raw.Trim();
            if (c.Length == 0) continue;
            if (Enum.TryParse(c, true, out HitEffect one) && one != HitEffect.None) fx |= one;
            else unsupported.Add(c);
        }
        return fx;
    }

    /// <summary>궤적 코드(없으면 직선).</summary>
    public TrajectoryKind Trajectory
    {
        get
        {
            foreach (var k in new[] { TrajectoryKind.Accel, TrajectoryKind.Curve, TrajectoryKind.SCurve, TrajectoryKind.Spiral, TrajectoryKind.Ellipse, TrajectoryKind.Bend90 })
                if (Has(k.ToString())) return k;
            return TrajectoryKind.Straight;
        }
    }

    public const float DelayedExtraWarn = 1f;   // Delayed: 예고 뒤 1초 더 늦게 발동

    public bool Has(string code)
    {
        foreach (var raw in (EffectCodes ?? "").Split(';')) if (string.Equals(raw.Trim(), code, StringComparison.OrdinalIgnoreCase)) return true;
        return false;
    }

    /// <summary>이 공격을 시작할 수 있는 플레이어와의 거리.</summary>
    public float TriggerRange
    {
        get
        {
            switch (Form)
            {
                case AttackForm.Strike:     return Length > 0f ? Length : 1.5f;
                case AttackForm.Charge:
                case AttackForm.Line:       return Length > 0f ? Length : 6f;
                case AttackForm.Projectile: return Length > 0f ? Length : 10f;
                case AttackForm.Burst:      return (Radius > 0f ? Radius : 1.2f) + 0.3f;
                case AttackForm.Leap:       return 6f;
                case AttackForm.Zone:       return 8f;
                default:                    return 10f;   // Summon, SelfBuff
            }
        }
    }

    /// <summary>이 공격으로 추적을 멈추는 거리(근접형은 트리거보다 가까이 붙는다).</summary>
    public float PreferredRange
    {
        get
        {
            switch (Form)
            {
                case AttackForm.Strike:
                case AttackForm.Burst: return Math.Max(1f, TriggerRange * 0.8f);
                default:               return Math.Max(1f, TriggerRange * 0.6f);
            }
        }
    }

    /// <summary>소환된 하수인이 쓰는 기본 공격(잡몹 Strike).</summary>
    public static EnemyAttackDef MinionStrike() => new EnemyAttackDef
    {
        AttackName = "하수인타격", Grade = "Mob", Form = AttackForm.Strike, Damage = 50, WarnSec = 0.8f, CooldownSec = 3f, Length = 1.5f, Angle = 90f,
    };
}
