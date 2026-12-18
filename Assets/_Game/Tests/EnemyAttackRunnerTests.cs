using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

/// <summary>설계도 24 P5 — 적 공격 실행기: 데이터 해석과 예고→판정 동작.</summary>
public class EnemyAttackRunnerTests
{
    GameObject _player, _enemy;
    CombatCharacter _c;

    [SetUp] public void SetUp()
    {
        var d = ScriptableObject.CreateInstance<CharacterDef>();
        d.id = "ar" + Random.Range(0, 99999); d.nameKo = "t"; d.rarity = Rarity.N; d.continent = Continent.Physics;
        d.baseStats = new CharacterStats { hp = 5000, atk = 10, def = 0, spd = 5, mp = 10 };
        _c = new CombatCharacter(d, new OwnedCharacter { id = d.id, level = 1 });
        PlayerRuntime.Active = _c;
        _player = new GameObject("P"); _player.tag = "Player";
    }

    [TearDown] public void TearDown()
    {
        if (_player) Object.DestroyImmediate(_player);
        if (_enemy) Object.DestroyImmediate(_enemy);
        foreach (var t in Telegraph.All.ToArray()) if (t) Object.DestroyImmediate(t.gameObject);
        PlayerRuntime.Active = null;
    }

    EnemyAttackRunner MakeEnemy(EnemyAttackDef def, Vector3 at)
    {
        _enemy = new GameObject("E"); _enemy.transform.position = at;
        var e = _enemy.AddComponent<Enemy>();
        var r = _enemy.AddComponent<EnemyAttackRunner>();
        r.Attacks.Add(def);
        return r;
    }

    [Test] public void ParseEffects_KnownAndUnknown()
    {
        var fx = EnemyAttackDef.ParseEffects("Slow;Pull;Spiral", out var rest);
        Assert.AreEqual(HitEffect.Slow | HitEffect.Pull, fx);
        CollectionAssert.AreEqual(new[] { "Spiral" }, rest);
    }

    [Test] public void TriggerRange_PerForm()
    {
        Assert.AreEqual(1.5f, new EnemyAttackDef { Form = AttackForm.Strike, Length = 1.5f }.TriggerRange);
        Assert.AreEqual(8f, new EnemyAttackDef { Form = AttackForm.Line, Length = 8f }.TriggerRange);
        Assert.AreEqual(10f, new EnemyAttackDef { Form = AttackForm.Summon }.TriggerRange);
    }

    [UnityTest] public IEnumerator Burst_HitsPlayerAfterWarn_WithScaledDamage()
    {
        _player.transform.position = new Vector3(0, 0, 0.5f);
        var r = MakeEnemy(new EnemyAttackDef { Form = AttackForm.Burst, Damage = 100, WarnSec = 0.2f, Radius = 1.5f, CooldownSec = 9f }, Vector3.zero);
        r.DamageScale = 2f;
        int hp0 = _c.Hp;
        yield return new WaitForSeconds(0.1f);
        Assert.AreEqual(hp0, _c.Hp, "예고 중에는 피해 없음");
        yield return new WaitForSeconds(0.7f);
        Assert.AreEqual(200, hp0 - _c.Hp);
    }

    [UnityTest] public IEnumerator OutOfRange_DoesNotAttack()
    {
        _player.transform.position = new Vector3(0, 0, 30f);
        MakeEnemy(new EnemyAttackDef { Form = AttackForm.Burst, Damage = 100, WarnSec = 0.1f, Radius = 1.5f }, Vector3.zero);
        int hp0 = _c.Hp;
        yield return new WaitForSeconds(0.5f);
        Assert.AreEqual(hp0, _c.Hp);
    }

    [UnityTest] public IEnumerator Strike_MissesWhenPlayerBehind()
    {
        _player.transform.position = new Vector3(0, 0, 1f);
        MakeEnemy(new EnemyAttackDef { Form = AttackForm.Strike, Damage = 100, WarnSec = 0.2f, Length = 1.5f, Angle = 90f, CooldownSec = 9f }, Vector3.zero);
        yield return null;
        _player.transform.position = new Vector3(0, 0, -1f);   // 예고 뒤 뒤로 빠진다
        int hp0 = _c.Hp;
        yield return new WaitForSeconds(0.7f);
        Assert.AreEqual(hp0, _c.Hp);
    }

    [UnityTest] public IEnumerator Summon_CapsAtFour()
    {
        _player.transform.position = new Vector3(0, 0, 3f);
        var r = MakeEnemy(new EnemyAttackDef { Form = AttackForm.Summon, WarnSec = 0.1f, CooldownSec = 0.1f }, Vector3.zero);
        yield return new WaitForSeconds(1.5f);
        int minions = 0;
        foreach (var e in Enemy.All) if (e != null && e.gameObject.name == "Minion") minions++;
        Assert.AreEqual(4, minions);
        foreach (var e in Enemy.All.ToArray()) if (e != null && e.gameObject.name == "Minion") Object.DestroyImmediate(e.gameObject);
    }

    [UnityTest] public IEnumerator SelfBuff_RaisesDefAndSpeed()
    {
        _player.transform.position = new Vector3(0, 0, 3f);
        MakeEnemy(new EnemyAttackDef { Form = AttackForm.SelfBuff, WarnSec = 0.1f, CooldownSec = 9f, Duration = 5f, EffectCodes = "DefUp" }, Vector3.zero);
        yield return new WaitForSeconds(0.5f);
        var e = _enemy.GetComponent<Enemy>();
        Assert.AreEqual(1.3f, e.Status.Mult(StatKind.Def), 1e-3f);
        Assert.AreEqual(1f, e.Status.Mult(StatKind.MoveSpeed), 1e-3f);
    }

    [UnityTest] public IEnumerator Zone_TicksRepeatedly()
    {
        _player.transform.position = new Vector3(0, 0, 2f);
        MakeEnemy(new EnemyAttackDef { Form = AttackForm.Zone, Damage = 100, DamageType = "PerSecond", WarnSec = 0.1f, Radius = 1.5f, Duration = 2f, CooldownSec = 9f }, Vector3.zero);
        int hp0 = _c.Hp;
        yield return new WaitForSeconds(1.8f);
        int lost = hp0 - _c.Hp;
        Assert.GreaterOrEqual(lost, 100, "장판 위에 서 있으면 초당 피해");
    }
}
