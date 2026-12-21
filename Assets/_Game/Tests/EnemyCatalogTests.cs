using System.Collections;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

/// <summary>설계도 17·24 P6 — 실제 CSV 임포트, 레벨 스케일, 도감 적 생성.</summary>
public class EnemyCatalogTests
{
    static string Text(string name) => Resources.Load<TextAsset>("Data/" + name).text;

    [TearDown] public void TearDown()
    {
        foreach (var e in Enemy.All.ToArray()) if (e != null) Object.DestroyImmediate(e.gameObject);
    }

    [Test] public void ShippedCsvs_ParseWithoutErrors()
    {
        var rep = new ImportReport();
        var cat = EnemyCsvImporter.ParseCatalog(Text("enemy_catalog"), rep);
        var atk = EnemyCsvImporter.ParseAttacks(Text("enemy_attacks"), rep);
        Assert.IsEmpty(rep.Errors, string.Join("\n", rep.Errors.Take(10)));
        Assert.IsEmpty(rep.Warnings, string.Join("\n", rep.Warnings.Take(10)));
        Assert.Greater(cat.Count, 500);
        Assert.Greater(atk.Count, 500);
    }

    [Test] public void EveryNonBossEnemy_HasStatsAndAttacks_AndEveryAttackHasEnemy()
    {
        var missing = EnemyCatalog.All.Where(e => e.tier != EnemyTier.Boss && (e.maxHp <= 0 || EnemyCatalog.AttacksOf(e.id).Count == 0))
                                  .Select(e => e.id).ToList();
        Assert.IsEmpty(missing, string.Join(", ", missing.Take(10)));
        var orphan = EnemyCsvImporter.ParseAttacks(Text("enemy_attacks"), new ImportReport()).Keys
                                  .Where(id => EnemyCatalog.Get(id) == null).ToList();
        Assert.IsEmpty(orphan, string.Join(", ", orphan.Take(10)));
    }

    [Test] public void EverySummon_NamesAnExistingMinion()
    {
        var bad = EnemyCatalog.All.SelectMany(e => EnemyCatalog.AttacksOf(e.id).Where(a => a.Form == AttackForm.Summon)
                                              .Where(a => EnemyCatalog.Get(a.Minion) == null).Select(a => e.id)).ToList();
        Assert.IsEmpty(bad, string.Join(", ", bad));
    }

    [UnityTest] public IEnumerator RecursiveSummon_StopsAtDepthThree()
    {
        var player = new GameObject("P"); player.tag = "Player"; player.transform.position = new Vector3(0, 0, 3f);
        var worker = EnemyCatalog.All.First(e => e.nameKo == "재귀 일꾼");
        var first = EnemyFactory.Spawn(worker.id, Vector3.zero);
        foreach (var a in EnemyCatalog.AttacksOf(worker.id)) Assert.IsNotNull(a);
        var runner = first.GetComponent<EnemyAttackRunner>();
        runner.SummonDepth = EnemyAttackRunner.MaxSummonDepth;
        runner.Attacks.RemoveAll(a => a.Form != AttackForm.Summon);
        yield return new WaitForSeconds(1.2f);
        Assert.AreEqual(1, Enemy.All.Count, "3단계에서는 더 부르지 않는다");
        runner.SummonDepth = EnemyAttackRunner.MaxSummonDepth - 1;
        yield return new WaitForSeconds(5f);
        Assert.AreEqual(2, Enemy.All.Count, "한 단계 앞에서는 1마리만 부른다");
        Object.DestroyImmediate(player);
    }

    [Test] public void Scaling_FollowsLinear8Percent()
    {
        Assert.AreEqual(100, EnemyScaling.Scale(100, 1));
        Assert.AreEqual(172, EnemyScaling.Scale(100, 10));
        Assert.AreEqual(4, EnemyScaling.ZoneOffset(EnemyTier.Boss));
        Assert.AreEqual(2, EnemyScaling.ZoneOffset(EnemyTier.MiniBoss));
    }

    [UnityTest] public IEnumerator Factory_BuildsScaledEnemyWithAttacks()
    {
        var def = EnemyCatalog.All.First(e => e.tier == EnemyTier.MiniBoss);
        var enemy = EnemyFactory.Spawn(def.id, new Vector3(50, 0, 50), 9);   // 적 레벨 11 = ×1.8
        yield return null;
        Assert.AreEqual(Mathf.RoundToInt(def.maxHp * 1.8f), enemy.Unit.MaxHp);
        var runner = enemy.GetComponent<EnemyAttackRunner>();
        Assert.AreEqual(EnemyCatalog.AttacksOf(def.id).Count, runner.Attacks.Count);
        Assert.AreEqual(1.8f, runner.DamageScale, 1e-3f);
    }
}
