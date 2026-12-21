using System.Linq;
using UnityEngine;

/// <summary>설계도 21 §4-4 레벨 스케일: 적 수치 = Lv1 값 × (1 + (L−1) × 0.08), 구역 보정은 급별.</summary>
public static class EnemyScaling
{
    public static float Factor(int level) => 1f + (Mathf.Max(1, level) - 1) * 0.08f;
    public static int Scale(int lv1Value, int level) => Mathf.RoundToInt(lv1Value * Factor(level));

    /// <summary>잡몹 +0 / 중간보스 +2 / 보스 +4. 히든 보스는 규정이 없어 중간보스와 같은 +2(초안).</summary>
    public static int ZoneOffset(EnemyTier tier)
        => tier == EnemyTier.Boss ? 4 : tier == EnemyTier.MiniBoss || tier == EnemyTier.Hidden ? 2 : 0;
}

/// <summary>도감 id로 적을 만든다: 스탯·공격을 CSV에서 읽고 레벨 스케일을 적용한다.</summary>
public static class EnemyFactory
{
    /// <param name="baseLevel">기준 레벨(계정 레벨과 진입 하한 중 큰 값). 구역 보정은 여기서 더한다.</param>
    public static Enemy Spawn(string id, Vector3 position, int baseLevel = 1)
    {
        var def = EnemyCatalog.Get(id);
        if (def == null) { Debug.LogError($"[EnemyFactory] 도감에 없는 적: {id}"); return null; }
        if (def.tier == EnemyTier.Boss) { Debug.LogError($"[EnemyFactory] 보스는 BossDef로 만든다: {id}"); return null; }

        int level = Mathf.Max(1, baseLevel) + EnemyScaling.ZoneOffset(def.tier);
        var go = new GameObject("Enemy_" + def.id);
        go.transform.position = position;
        var enemy = go.AddComponent<Enemy>();
        enemy.Configure(def.id, baseLevel, EnemyScaling.Scale(def.maxHp, level), EnemyScaling.Scale(def.def, level),
                        def.weakness, EnemyScaling.Scale(def.expReward, level));

        var attacks = EnemyCatalog.AttacksOf(def.id);
        if (attacks.Count > 0)
        {
            var runner = go.AddComponent<EnemyAttackRunner>();
            runner.Attacks.AddRange(attacks);
            runner.DamageScale = EnemyScaling.Factor(level);
            runner.MinionId = MinionOf(def);
            runner.BaseLevel = baseLevel;
        }
        return enemy;
    }

    /// <summary>소환 하수인: 같은 지역의 첫 번째 잡몹(없으면 null → 임시 하수인).</summary>
    public static string MinionOf(EnemyDef summoner)
        => EnemyCatalog.ByRegion(summoner.region).FirstOrDefault(e => e.tier == EnemyTier.Normal)?.id;
}
