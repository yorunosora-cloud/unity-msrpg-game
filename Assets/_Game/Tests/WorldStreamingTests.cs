using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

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

    [Test] public void SilhouetteShowsOnlyBeyondDistance()
    {
        var b = new Bounds(Vector3.zero, new Vector3(20, 40, 20));
        Assert.IsFalse(LandmarkSilhouette.ShouldShow(b, new Vector3(200, 0, 0), 200f));
        Assert.IsTrue(LandmarkSilhouette.ShouldShow(b, new Vector3(220, 0, 0), 200f));
    }

    class FakeLoader : ICellLoader
    {
        public readonly List<string> Loads = new List<string>(), Unloads = new List<string>();
        public string FailScene;
        Action _pending;
        public bool Load(string s, Action done)   { Loads.Add(s); if (s == FailScene) return false; _pending = done; return true; }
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

    [Test] public void FailedCellIsNotLoadedRetriedOrUnloaded()
    {
        var (s, f) = Make();
        f.FailScene = "Cell_0_0";
        LogAssert.Expect(LogType.Error, new Regex("Cell_0_0"));
        var p = new Vector3(50, 0, 50);
        for (int i = 0; i < 100; i++) { s.Tick(p); f.Finish(); }
        Assert.AreEqual(1, f.Loads.FindAll(n => n == "Cell_0_0").Count);
        Assert.AreEqual(24, s.LoadedCellCount);
        for (int i = 0; i < 100; i++) { s.Tick(new Vector3(1050, 0, 50)); f.Finish(); }
        CollectionAssert.DoesNotContain(f.Unloads, "Cell_0_0");
        UnityEngine.Object.DestroyImmediate(s.gameObject);
    }

    [Test] public void FailedAlwaysSceneIsNotRetriedNorMarkedLoaded()
    {
        var (s, f) = Make();
        f.FailScene = "World_Always";
        LogAssert.Expect(LogType.Error, new Regex("World_Always"));
        var p = new Vector3(50, 0, 50);
        for (int i = 0; i < 100; i++) { s.Tick(p); f.Finish(); }
        Assert.AreEqual(1, f.Loads.FindAll(n => n == "World_Always").Count);
        Assert.IsFalse(s.AlwaysLoaded);
        Assert.IsFalse(s.IsAreaReady(p));
        UnityEngine.Object.DestroyImmediate(s.gameObject);
    }

    [Test] public void UnloadingCellIsNotReady()
    {
        var (s, f) = Make();
        Drain(s, f, new Vector3(50, 0, 50));
        var far = new Vector3(350, 0, 50);
        for (int i = 0; i < 500 && f.Unloads.Count == 0; i++)
        {
            if (f.Busy) f.Finish();
            s.Tick(far);
        }
        var name = f.Unloads[0].Split('_');          // Cell_-2_z, 내리는 중
        Assert.AreEqual("-2", name[1]);
        var near = new Vector3(-50, 0, Mathf.Clamp(int.Parse(name[2]), -1, 1) * 100 + 50);
        Assert.IsFalse(s.IsAreaReady(near));
        f.Finish();
        UnityEngine.Object.DestroyImmediate(s.gameObject);
    }

    [UnityTest] public System.Collections.IEnumerator LoadingScreenBlocksRightAfterTeleport()
    {
        var player = new GameObject("p") { tag = "Player" };
        player.transform.position = new Vector3(50, 0, 50);
        var (s, f) = Make();
        var screen = s.gameObject.AddComponent<LoadingScreen>();
        for (int i = 0; i < 100 && (i < 2 || screen.Blocking); i++) { yield return null; f.Finish(); }
        Assert.IsFalse(screen.Blocking);
        Assert.IsFalse(UIManager.IsAnyPanelOpen);

        player.transform.position = new Vector3(550, 0, 50);   // Tick 전
        screen.Refresh();
        Assert.IsTrue(screen.Blocking);
        Assert.IsTrue(UIManager.IsAnyPanelOpen);

        UnityEngine.Object.DestroyImmediate(s.gameObject);
        UnityEngine.Object.DestroyImmediate(player);
        Assert.IsFalse(UIManager.IsAnyPanelOpen);
    }

    [Test] public void SilhouetteStaysWhileBuildingCellIsNotLoaded()
    {
        var (s, f) = Make();
        var near = new Vector3(50, 0, 50);
        var house = new Bounds(new Vector3(60, 0, 60), new Vector3(20, 30, 20));     // Cell_0_0
        var palace = new Bounds(new Vector3(60, 0, 60), new Vector3(150, 30, 20));   // World_Always
        Assert.IsTrue(LandmarkSilhouette.ShouldShow(house, near, 190f, s.IsBuildingLoaded(house)));

        s.Tick(near); f.Finish();   // World_Always
        Assert.IsTrue(s.IsBuildingLoaded(palace));
        Assert.IsFalse(s.IsBuildingLoaded(house));

        s.Tick(near); f.Finish();   // Cell_0_0
        Assert.IsFalse(LandmarkSilhouette.ShouldShow(house, near, 190f, s.IsBuildingLoaded(house)));
        UnityEngine.Object.DestroyImmediate(s.gameObject);
    }

    [UnityTest] public System.Collections.IEnumerator LoadingScreenKeepsItsLockAndLeavesOthers()
    {
        UIManager.Close();
        var player = new GameObject("p") { tag = "Player" };
        player.transform.position = new Vector3(50, 0, 50);
        var (s, f) = Make();
        var screen = s.gameObject.AddComponent<LoadingScreen>();
        yield return null;
        Assert.IsTrue(screen.Blocking);
        Assert.IsNotNull(s.GetComponentInChildren<UnityEngine.UI.GraphicRaycaster>());

        UIManager.Close();   // 뒤의 패널이 닫히며 잠금을 푼 상황
        screen.Refresh();
        Assert.IsTrue(UIManager.IsAnyPanelOpen);

        UIManager.Close();
        Assert.IsTrue(UIManager.TryOpen());   // 다른 패널이 먼저 잡았다
        UnityEngine.Object.DestroyImmediate(s.gameObject);
        Assert.IsTrue(UIManager.IsAnyPanelOpen);

        UIManager.Close();
        UnityEngine.Object.DestroyImmediate(player);
    }

    [Test] public void RangeCheckUsesGivenPositionNotLastTick()
    {
        var (s, f) = Make();
        Drain(s, f, new Vector3(50, 0, 50));
        Assert.IsFalse(s.IsLoading);
        Assert.IsFalse(s.IsRangeLoaded(new Vector3(550, 0, 50)));
        UnityEngine.Object.DestroyImmediate(s.gameObject);
    }
}
