using System.Collections;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

/// <summary>설계도 24 P7 — pattern 열(모양 조합·개수 규칙).</summary>
public class AttackPatternTests
{
    [TearDown] public void TearDown()
    {
        foreach (var e in Enemy.All.ToArray()) if (e != null) Object.DestroyImmediate(e.gameObject);
        foreach (var t in Telegraph.All.ToArray()) if (t != null) Object.DestroyImmediate(t.gameObject);
        foreach (var p in GameObject.FindGameObjectsWithTag("Player")) Object.DestroyImmediate(p);
        PlayerRuntime.Active = null;
    }

    static PatternContext Ctx(EnemyAttackDef a, int cast = 0) => new PatternContext
    { Origin = Vector3.zero, Target = new Vector3(0, 0, 5f), Dir = Vector3.forward, Attack = a, Damage = 100, Warn = 1f, Cast = cast, Roll = () => 0f };

    static System.Collections.Generic.List<PatternStep> Build(string pattern, AttackForm form = AttackForm.Burst, int cast = 0)
        => AttackPattern.Build(pattern, Ctx(new EnemyAttackDef { Form = form, Radius = 2f, Length = 8f }, cast));

    [Test] public void EveryShippedPattern_IsKnownAndProducesSteps()
    {
        foreach (var e in EnemyCatalog.All)
            foreach (var a in EnemyCatalog.AttacksOf(e.id))
            {
                if (a.Pattern.Length == 0) continue;
                string n = AttackPattern.NameOf(a.Pattern);
                if (AttackPattern.RunnerPatterns.Contains(n) || EnemyAttackRunner.CoopPatterns.Contains(n) || n == "CounterHit") continue;
                Assert.IsTrue(AttackPattern.ShapePatterns.Contains(n) || AttackPattern.ShotPatterns.Contains(n), e.id + " " + a.Pattern);
                Assert.IsNotEmpty(AttackPattern.Build(a.Pattern, Ctx(a)), e.id + " " + a.Pattern);
            }
    }

    [Test] public void Ring_CenterIsSafe()
    {
        var s = Build("Ring:0.5")[0].Spec;
        Assert.IsFalse(s.Contains(Vector3.zero));
        Assert.IsTrue(s.Contains(new Vector3(0, 0, 1.5f)));
    }

    [Test] public void Intersect_OnlyOverlap()
    {
        var s = Build("Intersect")[0].Spec;
        Assert.IsTrue(s.Contains(new Vector3(0, 0, 5f)));
        Assert.IsFalse(s.Contains(new Vector3(-2.5f, 0, 5f)), "한쪽 원만 덮는 곳은 안전");
    }

    [Test] public void Grid_Even_LeavesOddCellsSafe_AndSequencePreviews()
    {
        var even = Build("Grid:Even");
        Assert.AreEqual(4, even.Count);
        Assert.IsFalse(even.Any(x => x.Spec.Contains(new Vector3(0, 0, 5f))), "가운데(5번)는 홀수라 안전");
        var diag = Build("Grid:Diag");
        Assert.AreEqual(10, diag.Count, "5칸 + 미리보기 5칸");
        Assert.AreEqual(5, diag.Count(x => x.Spec.Damage == 0));
        Assert.GreaterOrEqual(diag.Where(x => x.Spec.Damage > 0).Min(x => x.Delay), AttackPattern.PreviewSeconds);
    }

    [Test] public void Counts_CyclePerCast()
    {
        Assert.AreEqual(1, Build("Counts:2/4", AttackForm.Projectile, 0).Count / 2);
        Assert.AreEqual(4, Build("Counts:2/4", AttackForm.Projectile, 1).Count);
    }

    [Test] public void HitGroup_OncePerCast_ButZoneTicksRepeat()
    {
        var once = new HitGroup();
        Assert.IsTrue(once.TryHit(0f)); Assert.IsFalse(once.TryHit(100f));
        var zone = new HitGroup(0.45f);
        Assert.IsTrue(zone.TryHit(0f)); Assert.IsFalse(zone.TryHit(0.1f)); Assert.IsTrue(zone.TryHit(0.5f));
    }

    [UnityTest] public IEnumerator Cross_DamagesOnlyOnceAtIntersection()
    {
        var d = ScriptableObject.CreateInstance<CharacterDef>();
        d.id = "pt"; d.nameKo = "t"; d.rarity = Rarity.N; d.continent = Continent.Physics;
        d.baseStats = new CharacterStats { hp = 5000, atk = 10, def = 0, spd = 5, mp = 10 };
        var c = new CombatCharacter(d, new OwnedCharacter { id = d.id, level = 1 });
        PlayerRuntime.Active = c;
        var p = new GameObject("P"); p.tag = "Player"; p.transform.position = new Vector3(0, 0, 3f);
        var go = new GameObject("E"); go.AddComponent<Enemy>();
        var r = go.AddComponent<EnemyAttackRunner>();
        r.Attacks.Add(new EnemyAttackDef { Form = AttackForm.Line, Damage = 100, WarnSec = 0.3f, Length = 8f, Width = 1f, CooldownSec = 9f, Pattern = "Cross" });
        int hp = c.Hp;
        yield return new WaitForSeconds(1f);
        Assert.AreEqual(100, hp - c.Hp, "두 선이 겹치는 자리에서도 한 번만");
    }
}

/// <summary>부채꼴 탄은 개수가 짝수여도 한 발이 목표를 향한다.</summary>
public class FanAimTests
{
    [NUnit.Framework.Test] public void EvenCount_StillAimsAtTarget()
    {
        foreach (var pattern in new[] { "Fan:2:90", "Fan:3:60", "Counts:4" })
        {
            var steps = AttackPattern.Build(pattern, new PatternContext
            { Origin = UnityEngine.Vector3.zero, Dir = UnityEngine.Vector3.forward, Attack = new EnemyAttackDef { Form = AttackForm.Projectile }, Warn = 1f });
            NUnit.Framework.Assert.IsTrue(steps.Exists(s => UnityEngine.Vector3.Angle(s.Dir, UnityEngine.Vector3.forward) < 0.5f), pattern);
        }
    }
}
