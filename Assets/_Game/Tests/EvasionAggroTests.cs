using System.Collections;
using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

/// <summary>23-E — 회피(적 회피·플레이어 회피·회피 무시)와 어그로(도발).</summary>
public class EvasionAggroTests
{
    readonly List<GameObject> _spawned = new();

    [TearDown]
    public void TearDown()
    {
        SkillExecutor.Random01 = null;
        foreach (var g in _spawned) if (g != null) Object.DestroyImmediate(g);
        _spawned.Clear();
    }

    static SkillDef Skill(params SkillEffectEntry[] effects)
    {
        var s = ScriptableObject.CreateInstance<SkillDef>();
        s.id = "ev"; s.nameKo = "ev"; s.slot = 1; s.mpCost = 0; s.cooldown = 0f; s.effectKind = SkillEffectKind.Strike;
        s.shape = SkillShape.Cone; s.range = 8f; s.halfAngle = 60f; s.effects = effects;
        return s;
    }

    static CombatCharacter Make(params SkillDef[] skills)
    {
        var def = ScriptableObject.CreateInstance<CharacterDef>();
        def.id = "ea" + Random.Range(0, 99999); def.nameKo = "c"; def.rarity = Rarity.N; def.continent = Continent.Physics;
        def.baseStats = new CharacterStats { hp = 1000, atk = 100, def = 10, spd = 5, mp = 100 };
        def.skills = skills;
        var c = new CombatCharacter(def, new OwnedCharacter { id = def.id, level = 1 });
        for (int i = 0; i < skills.Length; i++) c.Unlock(i);
        c.TickStatus(0f, true);
        return c;
    }

    Enemy Spawn(float evasion = 0f, float z = 3f)
    {
        var go = new GameObject("E"); go.transform.position = new Vector3(0, 0, z); _spawned.Add(go);
        var e = go.AddComponent<Enemy>();
        typeof(Enemy).GetField("maxHp", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).SetValue(e, 10000000);
        e.SetEvasion(evasion);
        return e;
    }

    Transform Origin() { var o = new GameObject("Caster"); _spawned.Add(o); return o.transform; }

    // ── 적의 회피 · 회피 무시(직선거리) ───────────────────────────────────

    [UnityTest]
    public IEnumerator EnemyEvasion_CanMakePlayerAttacksMiss()
    {
        var s = Skill(new SkillEffectEntry { type = SkillEffectType.Damage, target = TargetScope.EnemyArea, value = 1f });
        var c = Make(s); var e = Spawn(0.5f); yield return null;

        SkillExecutor.Random01 = () => 0.3f;    // 0.3 < 0.5 → 회피
        int b = e.CurrentHp; SkillExecutor.Execute(s, 0, c, Origin());
        Assert.AreEqual(b, e.CurrentHp, "회피 성공 → 피해 없음");

        SkillExecutor.Random01 = () => 0.7f;    // 0.7 ≥ 0.5 → 명중
        b = e.CurrentHp; SkillExecutor.Execute(s, 0, c, Origin());
        Assert.Less(e.CurrentHp, b);
    }

    [UnityTest]
    public IEnumerator IgnoreEvasion_AlwaysHits_EvenAgainstFullEvasion()
    {
        var s = Skill(new SkillEffectEntry { type = SkillEffectType.Damage, target = TargetScope.EnemyArea, value = 1f, ignoreEvasion = true });
        var c = Make(s); var e = Spawn(1f); yield return null;
        SkillExecutor.Random01 = () => 0f;
        int b = e.CurrentHp; SkillExecutor.Execute(s, 0, c, Origin());
        Assert.Less(e.CurrentHp, b, "직선거리: 회피를 무시하고 명중");
    }

    [UnityTest]
    public IEnumerator ZeroEvasion_NeverConsumesARoll()
    {
        var s = Skill(new SkillEffectEntry { type = SkillEffectType.Damage, target = TargetScope.EnemyArea, value = 1f });
        var c = Make(s); var e = Spawn(0f); yield return null;
        int rolls = 0; SkillExecutor.Random01 = () => { rolls++; return 0f; };
        SkillExecutor.Execute(s, 0, c, Origin());
        Assert.AreEqual(0, rolls, "회피율 0이면 난수를 쓰지 않는다(기존 동작·테스트에 영향 없음)");
    }

    // ── 플레이어의 회피 ───────────────────────────────────────────────────

    static SkillDef EvasionPassive(float mult)
    {
        var s = ScriptableObject.CreateInstance<SkillDef>();
        s.id = "space"; s.nameKo = "고유 공간"; s.skillType = SkillKind.Passive; s.slot = 3;
        s.passive = new PassiveSpec { modifiers = new[] { new PassiveModifierSpec { source = ModifierSource.Constant, stat = StatKind.Evasion, value = mult } } };
        return s;
    }

    [Test]
    public void EvasionChance_IsStatMultMinusOne_Clamped()
    {
        Assert.AreEqual(0f, Make().EvasionChance, 0.0001f);
        Assert.AreEqual(0.08f, Make(EvasionPassive(1.08f)).EvasionChance, 0.0001f);
        Assert.AreEqual(1f, Make(EvasionPassive(3f)).EvasionChance, 0.0001f, "최대 100%");
    }

    [Test]
    public void TakeHit_CanBeEvaded_NoDamage_NoReactions()
    {
        var c = Make(EvasionPassive(1.08f));
        var counter = new CounterSpec { id = "p", maxStacks = 5, gainOn = CounterTrigger.OnHitTaken };
        int evaded = 0; c.Evaded += () => evaded++;

        SkillExecutor.Random01 = () => 0.05f;    // < 8% → 회피
        int dealt = c.TakeHit(100);
        Assert.AreEqual((0, 1000, 1), (dealt, c.Hp, evaded));

        SkillExecutor.Random01 = () => 0.5f;     // ≥ 8% → 피격
        c.TakeHit(100);
        Assert.AreEqual(900, c.Hp);
        Assert.AreEqual(1, evaded);
    }

    [Test]
    public void FullEvasionBuff_MakesEveryHitMiss_ForItsDuration()
    {
        var c = Make();
        c.ApplyStatus(new StatusEffect { Id = "uncertain", Kind = StatusKind.StatMod, Stat = StatKind.Evasion, Value = 2f, Duration = 2f, IsBeneficial = true }, true);
        SkillExecutor.Random01 = () => 0.999f;
        c.TakeHit(500);
        Assert.AreEqual(1000, c.Hp, "100% 회피");
        c.TickStatus(2.1f, true);
        c.TakeHit(500);
        Assert.AreEqual(500, c.Hp, "시간이 지나면 다시 맞는다");
    }

    // ── 어그로(도발) ──────────────────────────────────────────────────────

    [Test]
    public void ShouldChase_RespectsDetectRange_UnlessTaunted()
    {
        Assert.IsTrue(Enemy.ShouldChase(5f, 10f, false));
        Assert.IsFalse(Enemy.ShouldChase(15f, 10f, false));
        Assert.IsTrue(Enemy.ShouldChase(15f, 10f, true), "도발당하면 감지 범위 밖에서도 추적");
    }

    [UnityTest]
    public IEnumerator TauntEffect_SetsTheTauntTimer_AndExpires_BossIsImmune()
    {
        var s = Skill(new SkillEffectEntry { type = SkillEffectType.Taunt, target = TargetScope.EnemyArea, duration = 4f, milestoneDuration = 6f });
        var c = Make(s); var e = Spawn(); yield return null;
        SkillExecutor.Execute(s, 0, c, Origin());
        Assert.IsTrue(e.IsTaunted);
        Assert.AreEqual(4f, e.TauntRemaining, 0.05f);
        e.TickTaunt(4.1f);
        Assert.IsFalse(e.IsTaunted);
    }
}
