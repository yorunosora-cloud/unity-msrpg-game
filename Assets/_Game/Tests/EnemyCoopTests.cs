using System.Collections;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

/// <summary>설계도 24 P7 — 적끼리 협력(C)과 플레이어 특수 효과(D).</summary>
public class EnemyCoopTests
{
    [TearDown] public void TearDown()
    {
        foreach (var e in Enemy.All.ToArray()) if (e != null) Object.DestroyImmediate(e.gameObject);
        foreach (var t in Telegraph.All.ToArray()) if (t != null) Object.DestroyImmediate(t.gameObject);
        foreach (var p in GameObject.FindGameObjectsWithTag("Player")) Object.DestroyImmediate(p);
        PlayerRuntime.Active = null;
    }

    static GameObject Player(Vector3 at) { var p = new GameObject("P"); p.tag = "Player"; p.transform.position = at; return p; }

    static EnemyAttackRunner Find(string pattern)
    {
        var def = EnemyCatalog.All.First(e => EnemyCatalog.AttacksOf(e.id).Any(a => a.Pattern == pattern));
        return EnemyFactory.Spawn(def.id, Vector3.zero).GetComponent<EnemyAttackRunner>();
    }

    static CombatCharacter Char(params SkillDef[] skills)
    {
        var d = ScriptableObject.CreateInstance<CharacterDef>();
        d.id = "co" + Random.Range(0, 99999); d.nameKo = "t"; d.rarity = Rarity.N; d.continent = Continent.Physics;
        d.baseStats = new CharacterStats { hp = 5000, atk = 10, def = 0, spd = 5, mp = 100 }; d.skills = skills;
        var c = new CombatCharacter(d, new OwnedCharacter { id = d.id, level = 1 });
        for (int i = 0; i < skills.Length; i++) c.Unlock(i);
        return c;
    }

    static SkillDef Skill(string id, int slot)
    {
        var s = ScriptableObject.CreateInstance<SkillDef>();
        s.id = id; s.nameKo = id; s.slot = slot; s.startUnlocked = true; s.cooldown = 0.1f;
        return s;
    }

    [UnityTest] public IEnumerator Merge_TwoBecomeOneBigger()
    {
        var a = Find("Merge");
        yield return null;
        int hp = a.GetComponent<Enemy>().Unit.MaxHp;
        var b = EnemyFactory.Spawn(a.GetComponent<Enemy>().CatalogId, new Vector3(1f, 0, 0));
        yield return null; yield return null;
        Assert.AreEqual(1, Enemy.All.Count);
        Assert.AreEqual(hp * 2, Enemy.All[0].Unit.MaxHp);
    }

    [UnityTest] public IEnumerator Flank_PartnerMovesAcrossThePlayer()
    {
        Player(new Vector3(0, 0, 1f));
        var a = Find("Flank");
        var b = EnemyFactory.Spawn(a.GetComponent<Enemy>().CatalogId, new Vector3(5f, 0, 0));
        yield return new WaitForSeconds(0.3f);
        Assert.AreEqual(2f, b.transform.position.z, 0.6f, "짝은 플레이어 건너편");
    }

    [Test] public void SkillLock_BlocksOneNonBasicSkill()
    {
        var c = Char(Skill("q", 0), Skill("r", 1));
        HitEffects.Apply(HitEffect.SkillLock, c, null, Vector3.zero, 0f);
        Assert.IsNull(c.CastSkill(1), "잠긴 스킬");
        Assert.IsNotNull(c.CastSkill(0), "기본기는 잠기지 않는다");
    }

    [UnityTest] public IEnumerator StealBuff_MovesBuffFromPlayerToEnemy()
    {
        var c = Char();
        c.Status.Apply(new StatusEffect { Id = "b", Kind = StatusKind.StatMod, Stat = StatKind.Atk, Value = 1.5f, Duration = 5f, IsBeneficial = true }, true);
        var e = new GameObject("E").AddComponent<Enemy>();
        yield return null;
        HitEffects.Apply(HitEffect.StealBuff, c, null, Vector3.zero, 0f, e);
        Assert.AreEqual(1f, c.Status.Mult(StatKind.Atk), 1e-3f);
        Assert.AreEqual(1.5f, e.Status.Mult(StatKind.Atk), 1e-3f);
    }

    [Test] public void Linger_And_SendAway()
    {
        var c = Char();
        var p = Player(new Vector3(0, 0, 2f));
        HitEffects.Apply(HitEffect.Linger | HitEffect.SendAway, c, p.transform, Vector3.zero, 0f, null, 100);
        Assert.AreEqual(8f, p.transform.position.z, 1e-3f);
        int hp = c.Hp;
        c.TickStatus(2f, true);
        Assert.AreEqual(100, hp - c.Hp, "초당 50씩 2초");
    }

    [UnityTest] public IEnumerator CounterHit_RecoilsAndAttacksAgain()
    {
        var c = Char(); PlayerRuntime.Active = c;
        Player(new Vector3(0, 0, 1f));
        var r = Find("CounterHit");
        r.Attacks[0].CooldownSec = 30f;
        yield return new WaitForSeconds(1.5f);      // 첫 공격 뒤 긴 쉼
        int hp = c.Hp; var e = r.GetComponent<Enemy>();
        float z = e.transform.position.z;
        GameObject.FindWithTag("Player").transform.position = e.transform.position + new Vector3(0, 0, 1f);
        e.ReceiveFixedHit(1);
        Assert.Less(e.transform.position.z, z, "뒤로 튕겨 나감");
        yield return new WaitForSeconds(1.5f);
        Assert.Less(c.Hp, hp, "쉬는 중에도 되받아친다");
    }
}
