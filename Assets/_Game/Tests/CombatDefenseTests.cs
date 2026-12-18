using NUnit.Framework;
using UnityEngine;

/// <summary>설계도 24 §3-1 — 받는 피해 = 원본 × K ÷ (K + DEF), K = 50 × (1 + (레벨−1) × 0.08).</summary>
public class CombatDefenseTests
{
    static CombatCharacter Make(int def, int level = 1, int hp = 5000)
    {
        var def_ = ScriptableObject.CreateInstance<CharacterDef>();
        def_.id = "d" + Random.Range(0, 99999); def_.nameKo = "d"; def_.rarity = Rarity.N;
        def_.continent = Continent.Physics; def_.portraitColor = Color.gray;
        def_.baseStats = new CharacterStats { hp = hp, atk = 10, def = def, spd = 5, mp = 10 };
        return new CombatCharacter(def_, new OwnedCharacter { id = def_.id, level = level, exp = 0 });
    }

    [Test]
    public void Lv1_DefEqualsK_HalvesDamage()
    {
        var c = Make(def: 50);                 // K = 50 → 50 ÷ (50 + 50) = 0.5
        Assert.AreEqual(0.5f, c.DefenseFactor(), 0.001f);
        int before = c.Hp;
        c.TakeHit(200);
        Assert.AreEqual(100, before - c.Hp);
    }

    [Test]
    public void ZeroDef_TakesFullDamage()
    {
        var c = Make(def: 0);
        Assert.AreEqual(1f, c.DefenseFactor(), 0.001f);
        int before = c.Hp;
        c.TakeHit(240);
        Assert.AreEqual(240, before - c.Hp);
    }

    [Test]
    public void HigherDef_TakesLess()
    {
        var low = Make(def: 10); var high = Make(def: 40);
        int l0 = low.Hp, h0 = high.Hp;
        low.TakeHit(240); high.TakeHit(240);
        Assert.Less(h0 - high.Hp, l0 - low.Hp);
    }
}
