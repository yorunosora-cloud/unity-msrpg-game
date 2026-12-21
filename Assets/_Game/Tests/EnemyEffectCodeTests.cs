using System.Collections;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

/// <summary>설계도 24 P7 — 공통 효과 코드(궤적·분열·폭발·지연·회복 등).</summary>
public class EnemyEffectCodeTests
{
    [TearDown] public void TearDown()
    {
        foreach (var e in Enemy.All.ToArray()) if (e != null) Object.DestroyImmediate(e.gameObject);
        foreach (var t in Telegraph.All.ToArray()) if (t != null) Object.DestroyImmediate(t.gameObject);
        foreach (var p in GameObject.FindGameObjectsWithTag("Player")) Object.DestroyImmediate(p);
        PlayerRuntime.Active = null;
    }

    static Vector3 Off(TrajectoryKind k, float t, float sign = 1f) => Trajectory.Offset(k, Vector3.forward, 5f, 10f, t, sign);

    [Test] public void Trajectories_Shapes()
    {
        Assert.AreEqual(10f, Off(TrajectoryKind.Straight, 2f).z, 1e-3f);
        Assert.AreEqual(10f, Off(TrajectoryKind.Accel, 2f).z, 1e-3f, "가속해도 T초에 사거리 도달");
        Assert.Less(Off(TrajectoryKind.Accel, 1f).z, 5f);
        Assert.Greater(Off(TrajectoryKind.Curve, 2f).x, 1f, "오른쪽으로 휜다");
        Assert.AreEqual(0f, Off(TrajectoryKind.SCurve, 2f).x, 1e-3f);
        Assert.AreEqual(0f, Off(TrajectoryKind.Ellipse, 4f).magnitude, 1e-3f, "타원은 제자리로 돌아온다");
        var bend = Off(TrajectoryKind.Bend90, 2f, -1f);
        Assert.AreEqual(5f, bend.z, 1e-3f); Assert.AreEqual(-5f, bend.x, 1e-3f);
    }

    [Test] public void EveryShippedEffectCode_IsHandled()
    {
        var known = new[] { "Slow","Root","Stun","Reverse","Blind","Pull","Push","DefUp","SpeedUp","Heal","Stealth","Accel","Curve","SCurve",
                            "Spiral","Ellipse","Bend90","Delayed","Grow","RandomPos","Teleport","Split","Explode","SkillLock","StealBuff","Linger","SendAway" };
        var unknown = EnemyCatalog.All.SelectMany(e => EnemyCatalog.AttacksOf(e.id))
            .SelectMany(a => a.EffectCodes.Split(';')).Select(c => c.Trim()).Where(c => c.Length > 0 && !known.Contains(c)).Distinct().ToList();
        Assert.IsEmpty(unknown, string.Join(", ", unknown));
    }

    [UnityTest] public IEnumerator Split_SpawnsTwoHalfHp_OnlyOnce()
    {
        var def = EnemyCatalog.All.First(e => EnemyCatalog.AttacksOf(e.id).Any(a => a.Has("Split")));
        var parent = EnemyFactory.Spawn(def.id, Vector3.zero);
        yield return null;
        int full = parent.Unit.MaxHp;
        parent.ReceiveFixedHit(99999);
        yield return null; yield return null;
        Assert.AreEqual(2, Enemy.All.Count);
        foreach (var c in Enemy.All) { Assert.AreEqual(Mathf.RoundToInt(full * 0.5f), c.Unit.MaxHp); Assert.IsTrue(c.NoRespawn); }
        Enemy.All[0].ReceiveFixedHit(99999);
        yield return null; yield return null;
        Assert.AreEqual(1, Enemy.All.Count, "분열체는 다시 분열하지 않는다");
    }

    [UnityTest] public IEnumerator Explode_DamagesPlayerNearCorpse()
    {
        var d = ScriptableObject.CreateInstance<CharacterDef>();
        d.id = "ex"; d.nameKo = "t"; d.rarity = Rarity.N; d.continent = Continent.Physics;
        d.baseStats = new CharacterStats { hp = 5000, atk = 10, def = 0, spd = 5, mp = 10 };
        var c = new CombatCharacter(d, new OwnedCharacter { id = d.id, level = 1 });
        PlayerRuntime.Active = c;
        var p = new GameObject("P"); p.tag = "Player"; p.transform.position = new Vector3(0, 0, 1f);
        var go = new GameObject("E"); var e = go.AddComponent<Enemy>();
        var r = go.AddComponent<EnemyAttackRunner>();
        r.Attacks.Add(new EnemyAttackDef { Form = AttackForm.Summon, Damage = 100, EffectCodes = "Explode", WarnSec = 9f, CooldownSec = 9f });
        yield return null;
        int hp = c.Hp;
        e.ReceiveFixedHit(99999);
        yield return new WaitForSeconds(1.4f);
        Assert.AreEqual(100, hp - c.Hp);
    }

    [UnityTest] public IEnumerator Heal_RestoresTwentyPercent()
    {
        var p = new GameObject("P"); p.tag = "Player"; p.transform.position = new Vector3(0, 0, 3f);
        var go = new GameObject("E"); var e = go.AddComponent<Enemy>();
        var r = go.AddComponent<EnemyAttackRunner>();
        r.Attacks.Add(new EnemyAttackDef { Form = AttackForm.SelfBuff, EffectCodes = "Heal", WarnSec = 0.2f, CooldownSec = 9f });
        yield return null;
        e.ReceiveFixedHit(e.Unit.MaxHp / 2);
        int before = e.Unit.Hp;
        yield return new WaitForSeconds(0.5f);
        Assert.AreEqual(before + Mathf.RoundToInt(e.Unit.MaxHp * 0.2f), e.Unit.Hp);
        Assert.AreEqual(1f, e.Status.Mult(StatKind.Def), 1e-3f);
    }
}
