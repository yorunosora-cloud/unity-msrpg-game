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
    readonly HashSet<string> _failed = new HashSet<string>();   // 불러오기 실패: 다시 시도하지 않는다
    Vector3 _lastPos;

    public bool AlwaysLoaded => _alwaysLoaded;
    public int LoadedCellCount => _loaded.Count;
    public bool IsBusy => _busy;   // 불러오기·내리기가 진행 중
    public float SilhouetteDistance => config.silhouetteDistance;
    public bool IsCellLoaded(Vector2Int cell) => _loaded.Contains(cell);

    /// <summary>이 경계의 진짜 건물이 메모리에 있는가. 배정 규칙은 CellSplitter와 같다.</summary>
    public bool IsBuildingLoaded(Bounds b)
        => CellRules.IsAlways(b.size, config.cellSize)
            ? _alwaysLoaded
            : IsCellLoaded(config.WorldToCell(b.center));

    /// <summary>마지막 Tick 위치 기준으로 불러올 씬이 남았으면 true.</summary>
    public bool IsLoading => !IsRangeLoaded(_lastPos);

    /// <summary>pos 기준 불러올 범위가 다 있으면 true. 순간이동 직후에도 정확하다.</summary>
    public bool IsRangeLoaded(Vector3 pos) => _alwaysLoaded && Next(pos, config.loadRadius) == null;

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

        if (!_alwaysLoaded && !_failed.Contains(config.alwaysScene))
        {
            Load(config.alwaysScene, () => _alwaysLoaded = true);
            return;
        }

        var next = Next(playerPos, config.loadRadius);
        if (next != null)
        {
            var cell = next.Value;
            Load(WorldGridConfig.CellSceneName(cell), () => _loaded.Add(cell));
            return;
        }

        var far = Farthest(playerPos);
        if (far != null)
        {
            var cell = far.Value;
            _loaded.Remove(cell);   // 내리는 동안에는 준비된 칸이 아니다
            Unload(WorldGridConfig.CellSceneName(cell));
        }
    }

    void Load(string scene, System.Action loaded)
    {
        _busy = true;
        if (_loader.Load(scene, () => { loaded(); _busy = false; })) return;
        _failed.Add(scene);
        _busy = false;
        Debug.LogError($"[WorldStreamer] 씬 불러오기 실패: {scene} (Build Settings 확인)");
    }

    void Unload(string scene)
    {
        _busy = true;
        if (_loader.Unload(scene, () => _busy = false)) return;
        _busy = false;
        Debug.LogError($"[WorldStreamer] 씬 내리기 실패: {scene}");
    }

    Vector2Int? Next(Vector3 pos, int radius)
    {
        var center = config.WorldToCell(pos);
        Vector2Int? best = null;
        float bestDist = float.MaxValue;
        foreach (var cell in config.CellsInRadius(center, radius))
        {
            if (_loaded.Contains(cell) || _failed.Contains(WorldGridConfig.CellSceneName(cell))) continue;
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

    bool HasEnemy(Vector2Int cell)
    {
        // 생성된 적은 Bootstrap 씬에 있으므로 씬이 아니라 위치로 판단한다
        foreach (var e in Enemy.All)
            if (e != null && config.WorldToCell(e.transform.position) == cell) return true;
        return false;
    }
}
