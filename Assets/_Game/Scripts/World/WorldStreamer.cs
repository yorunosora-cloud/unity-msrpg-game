using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Bootstrap 영구 씬에 배치. 플레이어 주변 그리드 셀만 애디티브로 로드/언로드한다
/// (마인크래프트 청크 로딩과 같은 방식). 설계도 01/20.
/// </summary>
public class WorldStreamer : MonoBehaviour
{
    [SerializeField] WorldGridConfig config;

    Transform _player;
    Vector2Int _lastCell;
    bool _hasLastCell;

    readonly HashSet<Vector2Int> _loadedCells = new HashSet<Vector2Int>();
    readonly HashSet<Vector2Int> _pendingLoadCells = new HashSet<Vector2Int>();
    readonly HashSet<Vector2Int> _pendingUnloadCells = new HashSet<Vector2Int>();

    readonly HashSet<string> _loadedTerrain = new HashSet<string>();
    readonly HashSet<string> _pendingTerrain = new HashSet<string>();

    /// <summary>로드/언로드 작업이 진행 중인 동안 true. 포탈 도착 직후 입력 보류에 사용.</summary>
    public bool IsLoading => _pendingLoadCells.Count > 0 || _pendingUnloadCells.Count > 0 || _pendingTerrain.Count > 0;

    void Start()
    {
        var playerGo = GameObject.FindGameObjectWithTag("Player");
        if (playerGo != null) _player = playerGo.transform;
        ForceRefresh();
    }

    void Update()
    {
        if (_player == null) return;
        var cell = config.WorldToCell(_player.position);
        if (_hasLastCell && cell == _lastCell) return;
        _lastCell = cell;
        _hasLastCell = true;
        Refresh(cell);
    }

    /// <summary>플레이어 위치를 즉시 다시 계산해서 셀을 갱신한다 (순간이동 직후 등).</summary>
    public void ForceRefresh()
    {
        if (_player == null)
        {
            var playerGo = GameObject.FindGameObjectWithTag("Player");
            if (playerGo != null) _player = playerGo.transform;
        }
        if (_player == null) return;
        _lastCell = config.WorldToCell(_player.position);
        _hasLastCell = true;
        Refresh(_lastCell);
    }

    void Refresh(Vector2Int center)
    {
        var needed = new HashSet<Vector2Int>(config.CellsInRadius(center, config.loadRadius));

        foreach (var cell in needed)
        {
            if (_loadedCells.Contains(cell) || _pendingLoadCells.Contains(cell)) continue;
            _pendingLoadCells.Add(cell);
            string sceneName = WorldGridConfig.CellSceneName(cell);
            var op = SceneManager.LoadSceneAsync(sceneName, LoadSceneMode.Additive);
            if (op == null) { _pendingLoadCells.Remove(cell); continue; }
            op.completed += _ => OnCellLoaded(cell, sceneName);
        }

        // unloadRadius 밖은 언로드 후보 (히스테리시스: loadRadius보다 넓게 유지)
        var toUnload = new List<Vector2Int>();
        foreach (var cell in _loadedCells)
        {
            int dx = Mathf.Abs(cell.x - center.x), dz = Mathf.Abs(cell.y - center.y);
            if (Mathf.Max(dx, dz) > config.unloadRadius) toUnload.Add(cell);
        }
        foreach (var cell in toUnload)
            TryUnloadCell(cell);

        RefreshTerrain(center);
    }

    void TryUnloadCell(Vector2Int cell)
    {
        if (_pendingUnloadCells.Contains(cell)) return;
        string sceneName = WorldGridConfig.CellSceneName(cell);

        // 전투 중인 적이 있는 셀은 언로드 보류
        foreach (var enemy in Enemy.All)
            if (enemy != null && enemy.gameObject.scene.name == sceneName) return;

        _pendingUnloadCells.Add(cell);
        var op = SceneManager.UnloadSceneAsync(sceneName);
        if (op == null) { _pendingUnloadCells.Remove(cell); _loadedCells.Remove(cell); LandmarkSilhouette.SetVisible(cell, true); return; }
        op.completed += _ =>
        {
            _pendingUnloadCells.Remove(cell);
            _loadedCells.Remove(cell);
            LandmarkSilhouette.SetVisible(cell, true);
        };
    }

    void OnCellLoaded(Vector2Int cell, string sceneName)
    {
        _pendingLoadCells.Remove(cell);
        _loadedCells.Add(cell);
        LandmarkSilhouette.SetVisible(cell, false);
    }

    void RefreshTerrain(Vector2Int center)
    {
        var worldPos = _player.position;
        foreach (var region in config.terrainRegions)
        {
            bool needed = config.IsInsideTerrainRegion(region, worldPos, margin: config.cellSize);
            bool loaded = _loadedTerrain.Contains(region.sceneName);
            if (needed && !loaded && !_pendingTerrain.Contains(region.sceneName))
            {
                _pendingTerrain.Add(region.sceneName);
                var op = SceneManager.LoadSceneAsync(region.sceneName, LoadSceneMode.Additive);
                if (op == null) { _pendingTerrain.Remove(region.sceneName); continue; }
                string name = region.sceneName;
                op.completed += _ => { _pendingTerrain.Remove(name); _loadedTerrain.Add(name); };
            }
            else if (!needed && loaded && !_pendingTerrain.Contains(region.sceneName))
            {
                _pendingTerrain.Add(region.sceneName);
                var op = SceneManager.UnloadSceneAsync(region.sceneName);
                if (op == null) { _pendingTerrain.Remove(region.sceneName); _loadedTerrain.Remove(region.sceneName); continue; }
                string name = region.sceneName;
                op.completed += _ => { _pendingTerrain.Remove(name); _loadedTerrain.Remove(name); };
            }
        }
    }
}
