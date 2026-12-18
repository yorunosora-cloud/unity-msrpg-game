using NUnit.Framework;

/// <summary>설계도 24 §3-6 — 기절·속박·조작 반전: 받는 피해 ×1.2, 주는 피해 ×0.6, 겹쳐도 한 번(OR).</summary>
public class ControlLossTests
{
    static StatusEffect Fx(StatusKind k) => new StatusEffect { Id = "t_" + k, Kind = k, Duration = 5f };

    [Test]
    public void NoEffect_NoMultiplier()
    {
        var s = new StatusHolder();
        Assert.AreEqual(1f, s.Mult(StatKind.DamageTaken), 1e-4f);
        Assert.AreEqual(1f, s.Mult(StatKind.SkillPower), 1e-4f);
        Assert.IsFalse(s.IsControlLost);
    }

    [TestCase(StatusKind.Stun)]
    [TestCase(StatusKind.Root)]
    [TestCase(StatusKind.Reverse)]
    public void EachControlEffect_Gives12Taken_And06Dealt(StatusKind k)
    {
        var s = new StatusHolder();
        s.Apply(Fx(k), true);
        Assert.IsTrue(s.IsControlLost);
        Assert.AreEqual(1.2f, s.Mult(StatKind.DamageTaken), 1e-4f);
        Assert.AreEqual(0.6f, s.Mult(StatKind.SkillPower), 1e-4f);
    }

    [Test]
    public void Overlapping_DoesNotStack()
    {
        var s = new StatusHolder();
        s.Apply(Fx(StatusKind.Stun), true);
        s.Apply(Fx(StatusKind.Root), true);
        s.Apply(Fx(StatusKind.Reverse), true);
        Assert.AreEqual(1.2f, s.Mult(StatKind.DamageTaken), 1e-4f);
        Assert.AreEqual(0.6f, s.Mult(StatKind.SkillPower), 1e-4f);
    }

    [Test]
    public void Blind_HasNoMultiplier_ButKeepsStyle()
    {
        var s = new StatusHolder();
        var b = Fx(StatusKind.Blind); b.BlindStyle = "paint";
        s.Apply(b, true);
        Assert.IsTrue(s.IsBlind);
        Assert.IsFalse(s.IsControlLost);
        Assert.AreEqual("paint", s.BlindStyle);
        Assert.AreEqual(1f, s.Mult(StatKind.DamageTaken), 1e-4f);
    }

    [Test]
    public void Expires_RestoresMultiplier()
    {
        var s = new StatusHolder();
        s.Apply(Fx(StatusKind.Root), true);
        s.Tick(6f, true, null);
        Assert.AreEqual(1f, s.Mult(StatKind.DamageTaken), 1e-4f);
    }
}
