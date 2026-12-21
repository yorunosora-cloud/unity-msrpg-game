using System.Collections;
using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

/// <summary>23-D — 도르래(수렴)·자기 넉백·순간이동·연쇄·결합·부활 위치.</summary>
public class MovementEffectTests
{
    readonly List<GameObject> _spawned = new();

    [TearDown]
    public void TearDown()
    {
        SkillExecutor.Random01 = null;
        PlayerRuntime.Party = null; PlayerRuntime.Active = null;
        foreach (var g in _spawned) if (g != null) Object.DestroyImmediate(g);
        _spawned.Clear();
    }

    static SkillDef Skill(params SkillEffectEntry[] effects)
    {
        var s = ScriptableObject.CreateInstance<SkillDef>();
        s.id = "mv"; s.nameKo = "mv"; s.slot = 1; s.mpCost = 0; s.cooldown = 0f; s.effectKind = SkillEffectKind.Strike;
        s.shape = SkillShape.Cone; s.range = 8f; s.halfAngle = 60f; s.milestoneLevel = 3; s.effects = effects;
        return s;
    }

    static CombatCharacter Make(SkillDef s, int level = 1)
    {
        var def = ScriptableObject.CreateInstance<CharacterDef>();
        def.id = "mv" + Random.Range(0, 99999); def.nameKo = "c"; def.rarity = Rarity.N; def.continent = Continent.Physics;
        def.baseStats = new CharacterStats { hp = 1000, atk = 100, def = 10, spd = 5, mp = 100 };
        def.skills = new[] { s };
        var owned = new OwnedCharacter { id = def.id, level = 1 };
        var c = new CombatCharacter(def, owned);
        c.Unlock(0);
        owned.GetSkillProgress("mv").level = level;
        c.TickStatus(0f, true);
        return c;
    }

    Enemy Spawn(float x, float z, bool immune = false)
    {
        var go = new GameObject("E"); go.transform.position = new Vector3(x, 0, z); _spawned.Add(go);
        var e = go.AddComponent<Enemy>();
        var f = System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance;
        typeof(Enemy).GetField("maxHp", f).SetValue(e, 10000000);
        typeof(Enemy).GetField("ccImmune", f).SetValue(e, immune);
        return e;
    }

    Transform Caster() { var o = new GameObject("Caster"); _spawned.Add(o); return o.transform; }

    // ── 순수: 결합 추적기 ────────────────────────────────────────────────

    [Test]
    public void BindTracker_PulsesEveryInterval_UntilTheDurationEnds()
    {
        var b = new BindTracker();
        b.Begin(3f, 0.5f);
        Assert.AreEqual(0, b.Tick(0.4f));
        Assert.AreEqual(1, b.Tick(0.2f), "0.5초 경과 → 1회");
        Assert.AreEqual(4, b.Tick(2.0f), "2.6초 → 누적 5회");
        Assert.IsFalse(b.Done);
        Assert.AreEqual(1, b.Tick(1.0f), "3초에서 마지막(6번째) 1회, 이후 없음");
        Assert.IsTrue(b.Done);
        Assert.AreEqual(0, b.Tick(5f));
    }

    // ── 도르래 ────────────────────────────────────────────────────────────

    [UnityTest]
    public IEnumerator Converge_BothMoveHalfTheDistance_AndMeetInTheMiddle()
    {
        var s = Skill(new SkillEffectEntry { type = SkillEffectType.Converge, target = TargetScope.EnemyArea, targetCap = 1 });
        var c = Make(s); var e = Spawn(0, 6f); var o = Caster(); yield return null;
        SkillExecutor.Execute(s, 0, c, o);
        Assert.AreEqual(3f, e.transform.position.z, 0.05f, "적이 절반(3m) 끌려온다");
        Assert.AreEqual(3f, o.position.z, 0.05f, "시전자도 절반 이동 → 중간 지점에서 만난다");
    }

    // ── 자기 넉백 ─────────────────────────────────────────────────────────

    [UnityTest]
    public IEnumerator SelfKnockback_PushesTheCasterAwayFromTheNearestEnemy()
    {
        var s = Skill(new SkillEffectEntry { type = SkillEffectType.SelfKnockback, target = TargetScope.EnemyArea, value = 1.5f },
                      new SkillEffectEntry { type = SkillEffectType.Knockback, target = TargetScope.EnemyArea, value = 1.5f });
        var c = Make(s); var e = Spawn(0, 2f); var o = Caster(); yield return null;
        SkillExecutor.Execute(s, 0, c, o);
        Assert.AreEqual(-1.5f, o.position.z, 0.05f, "자신이 적 반대편으로 1.5 밀려난다");
        Assert.AreEqual(3.5f, e.transform.position.z, 0.05f, "대상도 1.5 밀려난다");
    }

    // ── 순간이동 ──────────────────────────────────────────────────────────

    [UnityTest]
    public IEnumerator Blink_TeleportsForwardUpToTheMaxDistance()
    {
        var s = Skill(new SkillEffectEntry { type = SkillEffectType.Blink, target = TargetScope.Self, value = 8f });
        var c = Make(s); var o = Caster(); yield return null;
        SkillExecutor.Execute(s, 0, c, o);
        Assert.AreEqual(8f, o.position.z, 0.05f);
    }

    [UnityTest]
    public IEnumerator Blink_StopsInFrontOfAnObstacle()
    {
        var s = Skill(new SkillEffectEntry { type = SkillEffectType.Blink, target = TargetScope.Self, value = 8f });
        var c = Make(s); var o = Caster();
        var wall = GameObject.CreatePrimitive(PrimitiveType.Cube); _spawned.Add(wall);
        wall.transform.position = new Vector3(0, 0.5f, 5f); wall.transform.localScale = new Vector3(4, 4, 0.5f);
        yield return null;
        Physics.SyncTransforms();
        SkillExecutor.Execute(s, 0, c, o);
        Assert.Less(o.position.z, 5f, "벽을 통과하지 않는다");
        Assert.AreEqual(4.25f - 0.5f, o.position.z, 0.3f, "벽(앞면 4.75) 앞 0.5m 근처");
    }

    // ── 연쇄(탄성충돌) ───────────────────────────────────────────────────

    SkillEffectEntry Chain(int count, float range, int msCount = 0)
        => new SkillEffectEntry { type = SkillEffectType.Damage, target = TargetScope.EnemyArea, value = 1f, chainCount = count, chainRange = range, milestoneChainCount = msCount };

    [UnityTest]
    public IEnumerator Chain_HitsTheNearestThenHopsToNeighbours_UpToTheCount()
    {
        var s = Skill(Chain(3, 3f));
        var c = Make(s);
        var a = Spawn(0, 2f); var b = Spawn(2.5f, 2f); var cc = Spawn(5f, 2f); var d = Spawn(7.5f, 2f); var far = Spawn(-20f, 2f); yield return null;
        var o = Caster();
        int[] before = { a.CurrentHp, b.CurrentHp, cc.CurrentHp, d.CurrentHp, far.CurrentHp };
        SkillExecutor.Execute(s, 0, c, o);
        Assert.Less(a.CurrentHp, before[0]); Assert.Less(b.CurrentHp, before[1]); Assert.Less(cc.CurrentHp, before[2]);
        Assert.AreEqual(before[3], d.CurrentHp, "4번째는 최대 3명 제한");
        Assert.AreEqual(before[4], far.CurrentHp, "멀리 떨어진 적은 연쇄되지 않는다");
        Assert.AreEqual(before[0] - a.CurrentHp, before[1] - b.CurrentHp, 2, "연쇄도 같은 피해");
    }

    [UnityTest]
    public IEnumerator Chain_RespectsRange_AndMilestoneAddsOneMoreTarget()
    {
        var s = Skill(Chain(3, 2f, msCount: 4));
        var lvl1 = Make(s, 1);
        var a = Spawn(0, 2f); var b = Spawn(2.5f, 2f); yield return null;
        int bb = b.CurrentHp;
        SkillExecutor.Execute(s, 0, lvl1, Caster());
        Assert.AreEqual(bb, b.CurrentHp, "연쇄 거리(2m)보다 멀어 이어지지 않는다");

        var s2 = Skill(Chain(3, 3f, msCount: 4));
        var lvl3 = Make(s2, 3);
        var c1 = Spawn(0, 12f); var c2 = Spawn(2.5f, 12f); var c3 = Spawn(5f, 12f); var c4 = Spawn(7.5f, 12f); yield return null;
        var o = Caster(); o.position = new Vector3(0, 0, 10f);
        int h4 = c4.CurrentHp;
        SkillExecutor.Execute(s2, 0, lvl3, o);
        Assert.Less(c4.CurrentHp, h4, "Lv.3에는 4명까지");
    }

    // ── 결합(완전비탄성충돌) ─────────────────────────────────────────────

    [UnityTest]
    public IEnumerator Bind_StunsAndDragsTheTarget_PulsesDamage_ThenReleases()
    {
        var s = Skill(new SkillEffectEntry { type = SkillEffectType.Bind, target = TargetScope.EnemyArea, targetCap = 1, value = 0.3f, duration = 3f, interval = 0.5f });
        var c = Make(s); var e = Spawn(0, 2f); var o = Caster(); yield return null;
        SkillExecutor.Execute(s, 0, c, o);
        var host = o.GetComponent<PassiveHost>();
        Assert.IsNotNull(host, "결합 관리는 PassiveHost가 맡는다");
        Assert.IsTrue(e.Status.IsStunned, "결합 중 행동불능");

        o.position = new Vector3(0, 0, 6f);            // 시전자가 이동
        int before = e.CurrentHp;
        host.TickBinds(1.0f);
        Assert.AreEqual(8f, e.transform.position.z, 0.05f, "대상이 시전자와 같은 간격(+2)을 유지하며 끌려온다");
        Assert.Less(e.CurrentHp, before, "0.5초마다 추가 피해(2회)");

        host.TickBinds(2.5f);
        Assert.AreEqual(0, host.ActiveBinds, "시간이 끝나면 결합 해제");
        int hp = e.CurrentHp;
        host.TickBinds(1f);
        Assert.AreEqual(hp, e.CurrentHp, "해제 후에는 피해가 더 들어가지 않는다");
    }

    [UnityTest]
    public IEnumerator Bind_DoesNotAffectCcImmuneEnemies()
    {
        var s = Skill(new SkillEffectEntry { type = SkillEffectType.Bind, target = TargetScope.EnemyArea, targetCap = 1, value = 0.3f, duration = 3f });
        var c = Make(s); var e = Spawn(0, 2f, immune: true); var o = Caster(); yield return null;
        SkillExecutor.Execute(s, 0, c, o);
        Assert.IsFalse(e.Status.IsStunned);
        Assert.AreEqual(0, o.GetComponent<PassiveHost>()?.ActiveBinds ?? 0);
    }

    // ── 부활 위치 ─────────────────────────────────────────────────────────

    [UnityTest]
    public IEnumerator RandomBlink_OnRevive_MovesThePlayerWithinTheRadius()
    {
        var pas = ScriptableObject.CreateInstance<SkillDef>();
        pas.id = "bottom"; pas.nameKo = "바텀"; pas.skillType = SkillKind.Passive; pas.slot = 5; pas.startUnlocked = true;
        pas.passive = new PassiveSpec
        {
            trigger = PassiveTriggerType.OnLethal, value = 0.3f,
            effects = new[] { new SkillEffectEntry { type = SkillEffectType.RandomBlink, target = TargetScope.Self, value = 3f } },
        };
        var def = ScriptableObject.CreateInstance<CharacterDef>();
        def.id = "rb"; def.nameKo = "c"; def.rarity = Rarity.N; def.continent = Continent.Physics;
        def.baseStats = new CharacterStats { hp = 1000, atk = 100, def = 10, spd = 5, mp = 100 };
        def.skills = new[] { pas };
        var c = new CombatCharacter(def, new OwnedCharacter { id = "rb", level = 1 });
        c.Unlock(0); c.TickStatus(0f, true);
        PlayerRuntime.Active = c; PlayerRuntime.Party = new Party(new[] { c });
        var player = new GameObject("TestPlayer"); _spawned.Add(player);
        player.AddComponent<PassiveHost>();
        yield return null; yield return null;

        var rolls = new Queue<float>(new[] { 0.25f, 0.64f });   // 각도 90°, 거리 3×√0.64 = 2.4
        SkillExecutor.Random01 = () => rolls.Count > 0 ? rolls.Dequeue() : 0f;
        c.TakeHit(99999);
        Assert.IsFalse(c.IsDowned);
        Assert.AreEqual(2.4f, player.transform.position.x, 0.05f, "근처 임의 위치(반경 3m 이내)");
        Assert.AreEqual(0f, player.transform.position.z, 0.05f);
    }
}
