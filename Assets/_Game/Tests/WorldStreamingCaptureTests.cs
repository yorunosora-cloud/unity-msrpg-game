using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.Profiling;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

/// <summary>
/// 수동 실행 전용(설계도 27 §7). MSRPG_SHOTS 폴더에 화면과 측정값을 남긴다.
/// MSRPG_SCENE으로 분할 전(Mesoria)·후(Bootstrap)를 고른다. 측정값은 에디터 값이다.
/// </summary>
public class WorldStreamingCaptureTests
{
    static readonly (string name, Vector3 pos)[] Route =
    {
        ("south_gate",   new Vector3(0, 1, -540)),
        ("south_road",   new Vector3(0, 1, -300)),
        ("swap_far",     new Vector3(0, 1, -230)),
        ("swap_near",    new Vector3(0, 1, -180)),
        ("hub_south",    new Vector3(0, 1, -100)),
        ("hub_west",     new Vector3(-87, 1, -30)),
        ("north",        new Vector3(0, 1, 250)),
        ("north_coast",  new Vector3(0, 1, 480)),
        ("west",         new Vector3(-450, 1, 0)),
        ("east",         new Vector3(450, 1, 0)),
        // 실루엣이 진짜 건물로 바뀌는 경계(거리 190)의 바로 바깥·안쪽: 의회궁, 조약의 탑
        ("palace_far",   new Vector3(0, 1, 283)),
        ("palace_near",  new Vector3(0, 1, 288)),
        ("tower_far",    new Vector3(0, 1, -133)),
        ("tower_near",   new Vector3(0, 1, -127)),
    };

    readonly List<string> _errors = new List<string>();

    void OnLog(string msg, string stack, LogType type)
    {
        if (type == LogType.Error || type == LogType.Exception) _errors.Add(msg);
    }

    static void Shoot(string path)
    {
        var cam = Camera.main;
        var rt = new RenderTexture(960, 600, 24);
        cam.targetTexture = rt; cam.Render();
        RenderTexture.active = rt;
        var tex = new Texture2D(960, 600, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, 960, 600), 0, 0); tex.Apply();
        File.WriteAllBytes(path, tex.EncodeToPNG());
        cam.targetTexture = null; RenderTexture.active = null;
        Object.Destroy(tex); rt.Release(); Object.Destroy(rt);
    }

    /// <summary>불러오기와 내리기가 모두 멈출 때까지 기다린다. 내리기 하나가 느릴 수 있어 진행 중 여부를 직접 본다.</summary>
    static IEnumerator Settle(WorldStreamer s)
    {
        if (s == null) { for (int k = 0; k < 30; k++) yield return null; yield break; }
        var limit = System.Diagnostics.Stopwatch.StartNew();
        int idle = 0;
        while (idle < 5 && limit.ElapsedMilliseconds < 120000)
        {
            yield return null;
            idle = s.IsLoading || s.IsBusy ? 0 : idle + 1;
        }
        Assert.GreaterOrEqual(idle, 5, "불러오기·내리기가 끝나지 않음");
    }

    static Renderer[] Renderers() => Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None);

    static string Stats(WorldStreamer s)
    {
        var rs = Renderers();
        return $"cells={(s != null ? s.LoadedCellCount : 0)} scenes={SceneManager.sceneCount} " +
               $"renderers={rs.Length} enabled={rs.Count(r => r.enabled)} " +
               $"colliders={Object.FindObjectsByType<Collider>(FindObjectsSortMode.None).Length} " +
               $"markers={MapMarker.All.Count} memory_mb={Profiler.GetTotalAllocatedMemoryLong() / 1048576}";
    }

    /// <summary>플레이어 칸에서 내리기 거리(3)보다 먼데 남아 있는 칸 씬.</summary>
    static string Diag()
    {
        var pc = Object.FindFirstObjectByType<PlayerController>();
        var p = pc.transform.position;
        int px = Mathf.FloorToInt(p.x / 100f), pz = Mathf.FloorToInt(p.z / 100f);
        var far = new List<string>();
        for (int i = 0; i < SceneManager.sceneCount; i++)
        {
            var n = SceneManager.GetSceneAt(i).name.Split('_');
            if (n.Length == 3 && n[0] == "Cell" &&
                Mathf.Max(Mathf.Abs(int.Parse(n[1]) - px), Mathf.Abs(int.Parse(n[2]) - pz)) > 3)
                far.Add($"{n[1]},{n[2]}");
        }
        return $"pos={p} enemies={Enemy.All.Count} tagged={GameObject.FindGameObjectsWithTag("Player").Length} far=[{string.Join(" ", far)}]";
    }

    /// <summary>BuildingAction은 기본 어셈블리에 있어 이름으로 확인한다.</summary>
    static bool HasBuildingAction(string name)
    {
        var go = GameObject.Find(name);
        return go != null && go.GetComponent("BuildingAction") != null && go.GetComponent("Interactable") != null;
    }

    [UnityTest, Explicit("화면 캡처")] public IEnumerator Walk()
    {
        string dir = System.Environment.GetEnvironmentVariable("MSRPG_SHOTS");
        Assert.IsNotEmpty(dir);
        Directory.CreateDirectory(dir);
        string name = System.Environment.GetEnvironmentVariable("MSRPG_SCENE") ?? "Bootstrap";
        string report = Path.Combine(dir, $"{name}.txt");
        LogAssert.ignoreFailingMessages = true;   // 로그인 없이 뜨는 오류는 모아서 기록한다
        Application.logMessageReceived += OnLog;

        // 배치 모드에는 키보드가 없어 PlayerController가 움직이지 않고, 그러면 FallRecovery가 3초 뒤 시작 자리로 되돌린다
        var keyboard = UnityEngine.InputSystem.InputSystem.AddDevice<UnityEngine.InputSystem.Keyboard>();
        long before = Profiler.GetTotalAllocatedMemoryLong();
        var watch = System.Diagnostics.Stopwatch.StartNew();
        SceneManager.LoadScene(name);
        yield return null; yield return null;
        var streamer = Object.FindFirstObjectByType<WorldStreamer>();
        if (streamer != null)
            while ((!streamer.AlwaysLoaded || streamer.IsLoading) && watch.ElapsedMilliseconds < 120000)
                yield return null;
        yield return null;
        long loadMs = watch.ElapsedMilliseconds;
        File.WriteAllText(report,
            $"load_ms={loadMs}\nmemory_delta_mb={(Profiler.GetTotalAllocatedMemoryLong() - before) / 1048576}\n" +
            $"start {Stats(streamer)}\n");

        Time.captureDeltaTime = 1f / 30f;   // 카메라가 부드럽게 따라오므로, 프레임 시간을 고정해 다 따라온 뒤 찍는다
        var player = Object.FindFirstObjectByType<PlayerController>();
        var start = player.transform.position;
        yield return Settle(streamer);
        var startStats = (renderers: Renderers().Length, cells: streamer != null ? streamer.LoadedCellCount : 0,
                          markers: MapMarker.All.Count);
        bool labAtStart = HasBuildingAction("HubLab"), libAtStart = HasBuildingAction("HubLibrary");
        File.AppendAllText(report, $"start_pos={start} HubLab_action={labAtStart} HubLibrary_action={libAtStart}\n");

        for (int i = 0; i < Route.Length; i++)
        {
            var step = System.Diagnostics.Stopwatch.StartNew();
            player.TeleportTo(Route[i].pos);
            yield return Settle(streamer);
            long settleMs = step.ElapsedMilliseconds;
            for (int k = 0; k < 60; k++) yield return null;
            var off = player.transform.position - Route[i].pos;
            Assert.Less(new Vector2(off.x, off.z).magnitude, 5f, $"{Route[i].name}: 플레이어가 그 자리에 없음 {player.transform.position}");
            Assert.Less(Vector3.Distance(Camera.main.transform.position, player.transform.position), 12f, "카메라가 아직 따라오는 중");
            Shoot(Path.Combine(dir, $"{name}_{i}_{Route[i].name}.png"));
            File.AppendAllText(report, $"{i}_{Route[i].name} {Stats(streamer)} settle_ms={settleMs} {Diag()}\n");
        }

        // 왕복: 처음 자리로 돌아오면 같은 상태여야 하고, 먼 곳에서는 시작 칸이 내려가 있어야 한다
        player.TeleportTo(Route[9].pos);
        yield return Settle(streamer);
        bool labFar = GameObject.Find("HubLab") != null;
        player.TeleportTo(start);
        yield return Settle(streamer);
        bool labBack = HasBuildingAction("HubLab"), libBack = HasBuildingAction("HubLibrary");
        File.AppendAllText(report,
            $"round_trip {Stats(streamer)}\nHubLab_present_at_east={labFar} back: lab={labBack} library={libBack}\n" +
            $"errors={_errors.Count}\n{string.Join("\n", _errors.Distinct().Take(20))}\n");
        Time.captureDeltaTime = 0f;
        UnityEngine.InputSystem.InputSystem.RemoveDevice(keyboard);
        Application.logMessageReceived -= OnLog;

        Assert.IsTrue(labAtStart && libAtStart, "건물 상호작용이 없음");
        Assert.IsTrue(labBack && libBack, "왕복 뒤 건물 상호작용이 없음");
        Assert.AreEqual(startStats.markers, MapMarker.All.Count, "지도 마커 수가 달라짐");
        if (streamer != null)
        {
            Assert.IsFalse(labFar, "먼 칸이 내려가지 않음");
            Assert.Greater(startStats.cells, 0);
        }
    }
}
