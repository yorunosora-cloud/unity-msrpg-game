using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 플레이어 주변 칸만 불러온다(설계도 01/27). 한 번에 씬 하나만 처리하고,
/// 가까운 칸부터 불러온 뒤 먼 칸을 내린다.
/// </summary>
public class WorldStreamer : MonoBehaviour
{
    [SerializeField] WorldGridConfig config;

    ICellLoader _loader = new SceneCellLoader();
    Transform _player;
    bool _busy, _alwaysLoaded;
    readonly HashSet<Vector2Int> _loaded = new HashSet<Vector2Int>();
    Vector3 _lastPos;

    public bool AlwaysLoaded => _alwaysLoaded;
    public int LoadedCellCount => _loaded.Count;

    /// <summary>불러올 범위에 아직 없는 씬이 있으면 true.</summary>
    public bool IsLoading => !_alwaysLoaded || Next(_lastPos, config.loadRadius) != null;

    /// <summary>발밑 3×3칸이 다 있으면 true. 아니면 조작을 멈춘다.</summary>
    public bool IsAreaReady(Vector3 pos) => _alwaysLoaded && Next(pos, 1) == null;

    public void Init(WorldGridConfig cfg, ICellLoader loader)
    {
        config = cfg;
        _loader = loader;
    }

    void Update()
    {
        if (_player == null)
        {
            var go = GameObject.FindGameObjectWithTag("Player");
            if (go == null) return;
            _player = go.transform;
        }
        Tick(_player.position);
    }

    public void Tick(Vector3 playerPos)
    {
        _lastPos = playerPos;
        if (_busy) return;

        if (!_alwaysLoaded)
        {
            Begin(config.alwaysScene, true, () => _alwaysLoaded = true);
            return;
        }

        var next = Next(playerPos, config.loadRadius);
        if (next != null)
        {
            var cell = next.Value;
            Begin(WorldGridConfig.CellSceneName(cell), true, () => _loaded.Add(cell));
            return;
        }

        var far = Farthest(playerPos);
        if (far != null)
        {
            var cell = far.Value;
            Begin(WorldGridConfig.CellSceneName(cell), false, () => _loaded.Remove(cell));
        }
    }

    void Begin(string scene, bool load, System.Action apply)
    {
        _busy = true;
        System.Action done = () => { apply(); _busy = false; };
        bool started = load ? _loader.Load(scene, done) : _loader.Unload(scene, done);
        if (!started)
        {
            Debug.LogError($"[WorldStreamer] 씬 {(load ? "불러오기" : "내리기")} 실패: {scene} (Build Settings 확인)");
            done();   // 같은 씬을 매 프레임 다시 시도하지 않는다
        }
    }

    Vector2Int? Next(Vector3 pos, int radius)
    {
        var center = config.WorldToCell(pos);
        Vector2Int? best = null;
        float bestDist = float.MaxValue;
        foreach (var cell in config.CellsInRadius(center, radius))
        {
            if (_loaded.Contains(cell)) continue;
            float d = (cell - center).sqrMagnitude;
            if (d < bestDist) { bestDist = d; best = cell; }
        }
        return best;
    }

    Vector2Int? Farthest(Vector3 pos)
    {
        var center = config.WorldToCell(pos);
        Vector2Int? best = null;
        int bestDist = config.unloadRadius;
        foreach (var cell in _loaded)
        {
            int d = Mathf.Max(Mathf.Abs(cell.x - center.x), Mathf.Abs(cell.y - center.y));
            if (d > bestDist && !HasEnemy(cell)) { bestDist = d; best = cell; }
        }
        return best;
    }

    static bool HasEnemy(Vector2Int cell)
    {
        string scene = WorldGridConfig.CellSceneName(cell);
        foreach (var e in Enemy.All)
            if (e != null && e.gameObject.scene.name == scene) return true;
        return false;
    }
}
