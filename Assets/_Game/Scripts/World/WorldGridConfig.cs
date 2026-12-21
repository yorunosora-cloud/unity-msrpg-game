using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 월드 그리드 셀 스트리밍 설정 (설계도 01/20). CellSplitter가 빌드 시점에
/// existingCells·terrainRegions를 채우고, WorldStreamer가 런타임에 읽기만 한다.
/// </summary>
[CreateAssetMenu(menuName = "MSRPG/World Grid Config", fileName = "WorldGridConfig")]
public class WorldGridConfig : ScriptableObject
{
    [Header("그리드")]
    public float cellSize     = 100f;
    public int   loadRadius   = 2;   // 플레이어 주변 N셀 반경 로드 (5×5)
    public int   unloadRadius = 3;   // loadRadius + 1 히스테리시스
    public Vector2 worldOrigin = Vector2.zero;

    [Header("존재하는 칸 (CellSplitter가 채움)")]
    public List<Vector2Int> existingCells = new List<Vector2Int>();

    [System.Serializable]
    public struct TerrainRegion
    {
        public string sceneName;
        public Vector2 center;      // XZ
        public Vector2 halfExtent;  // XZ
    }

    [Header("구역 지형 (CellSplitter가 채움)")]
    public List<TerrainRegion> terrainRegions = new List<TerrainRegion>();

    HashSet<Vector2Int> _cellLookup;

    void OnEnable() => RebuildLookup();

    public void RebuildLookup()
    {
        _cellLookup = new HashSet<Vector2Int>(existingCells);
    }

    public Vector2Int WorldToCell(Vector3 worldPos)
    {
        float x = worldPos.x - worldOrigin.x;
        float z = worldPos.z - worldOrigin.y;
        return new Vector2Int(Mathf.FloorToInt(x / cellSize), Mathf.FloorToInt(z / cellSize));
    }

    public static string CellSceneName(Vector2Int cell) => $"Cell_{cell.x}_{cell.y}";

    public bool CellExists(Vector2Int cell)
    {
        if (_cellLookup == null) RebuildLookup();
        return _cellLookup.Contains(cell);
    }

    /// <summary>중심 셀 기준 radius 안의 존재하는 셀들(중심 포함)을 반환한다.</summary>
    public IEnumerable<Vector2Int> CellsInRadius(Vector2Int center, int radius)
    {
        for (int dx = -radius; dx <= radius; dx++)
        for (int dz = -radius; dz <= radius; dz++)
        {
            var cell = new Vector2Int(center.x + dx, center.y + dz);
            if (CellExists(cell)) yield return cell;
        }
    }

    /// <summary>플레이어가 이 지형 구역의 로드 범위(halfExtent + margin) 안에 있는지.</summary>
    public bool IsInsideTerrainRegion(TerrainRegion region, Vector3 worldPos, float margin)
    {
        float dx = Mathf.Abs(worldPos.x - region.center.x);
        float dz = Mathf.Abs(worldPos.z - region.center.y);
        return dx <= region.halfExtent.x + margin && dz <= region.halfExtent.y + margin;
    }
}
