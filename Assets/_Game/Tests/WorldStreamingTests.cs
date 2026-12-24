using System;
using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;

public class WorldStreamingTests
{
    [Test] public void LargeObjectsStayLoaded()
    {
        Assert.IsTrue(CellRules.IsAlways(new Vector3(580, 14, 2), 100f));
        Assert.IsTrue(CellRules.IsAlways(new Vector3(2, 14, 101), 100f));
        Assert.IsFalse(CellRules.IsAlways(new Vector3(100, 200, 100), 100f));
    }

    [Test] public void DistanceIsHorizontalToNearestEdge()
    {
        var b = new Bounds(new Vector3(100, 0, 0), new Vector3(20, 50, 20));
        Assert.AreEqual(90f, CellRules.HorizontalDistance(b, new Vector3(0, 500, 0)), 0.01f);
        Assert.AreEqual(0f, CellRules.HorizontalDistance(b, new Vector3(95, 0, 5)), 0.01f);
    }

    [Test] public void NegativePositionsMapToNegativeCells()
    {
        var c = ScriptableObject.CreateInstance<WorldGridConfig>();
        Assert.AreEqual(new Vector2Int(-1, -1), c.WorldToCell(new Vector3(-0.1f, 0, -100f)));
        Assert.AreEqual(new Vector2Int(0, -2), c.WorldToCell(new Vector3(0f, 0, -100.1f)));
    }

    class FakeLoader : ICellLoader
    {
        public readonly List<string> Loads = new List<string>(), Unloads = new List<string>();
        Action _pending;
        public bool Load(string s, Action done)   { Loads.Add(s); _pending = done; return true; }
        public bool Unload(string s, Action done) { Unloads.Add(s); _pending = done; return true; }
        public void Finish() { var p = _pending; _pending = null; p?.Invoke(); }
        public bool Busy => _pending != null;
    }

    static (WorldStreamer, FakeLoader) Make()
    {
        var c = ScriptableObject.CreateInstance<WorldGridConfig>();
        for (int x = -6; x <= 6; x++)
            for (int z = -6; z <= 6; z++) c.existingCells.Add(new Vector2Int(x, z));
        c.RebuildLookup();
        var s = new GameObject("streamer").AddComponent<WorldStreamer>();
        var f = new FakeLoader();
        s.Init(c, f);
        return (s, f);
    }

    static void Drain(WorldStreamer s, FakeLoader f, Vector3 pos)
    {
        for (int i = 0; i < 500; i++)
        {
            s.Tick(pos);
            if (!f.Busy) return;
            f.Finish();
        }
        Assert.Fail("끝나지 않음");
    }

    [Test] public void LoadsAlwaysSceneThenNearestCell_OneAtATime()
    {
        var (s, f) = Make();
        s.Tick(new Vector3(50, 0, 50));
        s.Tick(new Vector3(50, 0, 50));
        CollectionAssert.AreEqual(new[] { "World_Always" }, f.Loads);
        f.Finish();
        s.Tick(new Vector3(50, 0, 50));
        Assert.AreEqual("Cell_0_0", f.Loads[1]);
        UnityEngine.Object.DestroyImmediate(s.gameObject);
    }

    [Test] public void LoadsFiveByFive_AndUnloadsBeyondThree()
    {
        var (s, f) = Make();
        Drain(s, f, new Vector3(50, 0, 50));
        Assert.AreEqual(26, f.Loads.Count);
        Assert.IsFalse(s.IsLoading);
        Drain(s, f, new Vector3(350, 0, 50));      // 3칸 동쪽
        CollectionAssert.Contains(f.Unloads, "Cell_-2_0");
        CollectionAssert.Contains(f.Unloads, "Cell_-1_0");
        CollectionAssert.DoesNotContain(f.Unloads, "Cell_0_0");   // 거리 3은 유지
        UnityEngine.Object.DestroyImmediate(s.gameObject);
    }

    [Test] public void AreaReadyNeedsOnlyThreeByThree()
    {
        var (s, f) = Make();
        var p = new Vector3(50, 0, 50);
        Assert.IsFalse(s.IsAreaReady(p));
        for (int i = 0; i < 10; i++) { s.Tick(p); f.Finish(); }   // Always + 9칸
        Assert.IsTrue(s.IsAreaReady(p));
        Assert.IsTrue(s.IsLoading);
        UnityEngine.Object.DestroyImmediate(s.gameObject);
    }
}
