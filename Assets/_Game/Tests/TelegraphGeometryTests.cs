using NUnit.Framework;
using UnityEngine;

/// <summary>설계도 24 P4 — 예고 도형 판정 기하(부채꼴·직선·원)와 부가 효과.</summary>
public class TelegraphGeometryTests
{
    static TelegraphSpec Sector(float r, float ang) =>
        new TelegraphSpec(TelegraphShape.Sector) { Origin = Vector3.zero, Direction = Vector3.forward, Radius = r, Angle = ang };

    [Test] public void Sector_FrontInside_SideOutside()
    {
        var s = Sector(2.5f, 120f);
        Assert.IsTrue(s.Contains(new Vector3(0, 0, 2f)));
        Assert.IsTrue(s.Contains(new Vector3(1.5f, 0, 1.5f * 0.8f)));      // 정면 기준 약 51° 안
        Assert.IsFalse(s.Contains(new Vector3(2f, 0, 0.2f)));               // 옆(약 84°)
        Assert.IsFalse(s.Contains(new Vector3(0, 0, -1f)));                 // 뒤
        Assert.IsFalse(s.Contains(new Vector3(0, 0, 3f)));                  // 사거리 밖
    }

    [Test] public void Sector_Margin_ExtendsRange()
    {
        var s = Sector(2f, 90f);
        Assert.IsFalse(s.Contains(new Vector3(0, 0, 2.2f)));
        Assert.IsTrue(s.Contains(new Vector3(0, 0, 2.2f), 0.3f));
    }

    [Test] public void Line_WidthAndLength()
    {
        var l = new TelegraphSpec(TelegraphShape.Line) { Origin = Vector3.zero, Direction = Vector3.forward, Length = 8f, Width = 0.8f };
        Assert.IsTrue(l.Contains(new Vector3(0.3f, 0, 5f)));
        Assert.IsFalse(l.Contains(new Vector3(0.6f, 0, 5f)));
        Assert.IsFalse(l.Contains(new Vector3(0, 0, 8.5f)));
        Assert.IsFalse(l.Contains(new Vector3(0, 0, -1f)));
    }

    [Test] public void Circle_Radius()
    {
        var c = new TelegraphSpec(TelegraphShape.Circle) { Origin = new Vector3(3, 0, 3), Radius = 1.2f };
        Assert.IsTrue(c.Contains(new Vector3(3.8f, 0, 3.8f)));
        Assert.IsFalse(c.Contains(new Vector3(5f, 0, 3f)));
    }

    [Test] public void HeightIsIgnored()
    {
        var c = new TelegraphSpec(TelegraphShape.Circle) { Origin = Vector3.zero, Radius = 1f };
        Assert.IsTrue(c.Contains(new Vector3(0.5f, 9f, 0)));
    }

    [Test] public void SectorMesh_HasUpwardFaces()
    {
        var m = Telegraph.BuildSectorMesh(2f, 90f, 8);
        Assert.AreEqual(10, m.vertexCount);
        foreach (var n in m.normals) Assert.Greater(n.y, 0.9f);
    }

    static CombatCharacter Char()
    {
        var d = ScriptableObject.CreateInstance<CharacterDef>();
        d.id = "tg" + Random.Range(0, 99999); d.nameKo = "t"; d.rarity = Rarity.N; d.continent = Continent.Physics;
        d.baseStats = new CharacterStats { hp = 1000, atk = 10, def = 0, spd = 5, mp = 10 };
        return new CombatCharacter(d, new OwnedCharacter { id = d.id, level = 1 });
    }

    [Test] public void Effects_RootAndSlowApplied()
    {
        var c = Char();
        HitEffects.Apply(HitEffect.Root | HitEffect.Slow, c, null, Vector3.zero, 0f);
        Assert.IsTrue(c.Status.IsRooted);
        Assert.AreEqual(0.7f, c.StatMult(StatKind.MoveSpeed), 1e-3f);
    }

    [Test] public void Effects_PullMovesTowardOrigin_PushAway()
    {
        var c = Char();
        var go = new GameObject("p"); go.transform.position = new Vector3(0, 0, 6);
        HitEffects.Apply(HitEffect.Pull, c, go.transform, Vector3.zero, 3f);
        Assert.AreEqual(3f, go.transform.position.z, 1e-3f);
        HitEffects.Apply(HitEffect.Push, c, go.transform, Vector3.zero, 2f);
        Assert.AreEqual(5f, go.transform.position.z, 1e-3f);
        Object.DestroyImmediate(go);
    }
}
