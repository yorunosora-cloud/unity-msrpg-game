using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 월드 그리드 셀 스트리밍 설정 (설계도 01/20). CellSplitter가 빌드 시점에
/// existingCells를 채우고, WorldStreamer가 런타임에 읽기만 한다.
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

    [Header("항상 불러 두는 씬 (CellSplitter가 채움)")]
    public string alwaysScene = "World_Always";

    [Header("먼 풍경")]
    public float fogStart = 120f;
    public float fogEnd = 200f;               // loadRadius × cellSize 이하
    public float silhouetteDistance = 100f;         // 안개 시작보다 가깝게. 농도는 셰이더가 안개에 맞춘다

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
}
