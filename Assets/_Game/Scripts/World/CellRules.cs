using UnityEngine;

/// <summary>칸 분할·실루엣이 쓰는 순수 판정 (설계도 27).</summary>
public static class CellRules
{
    /// <summary>한 변이 칸보다 긴 물체는 쪼갤 수 없으므로 항상 불러 둔다.</summary>
    public static bool IsAlways(Vector3 boundsSize, float cellSize)
        => boundsSize.x > cellSize || boundsSize.z > cellSize;

    /// <summary>높이를 무시한, 경계 상자의 가장 가까운 지점까지 거리.</summary>
    public static float HorizontalDistance(Bounds b, Vector3 p)
    {
        float dx = Mathf.Max(0f, Mathf.Abs(p.x - b.center.x) - b.extents.x);
        float dz = Mathf.Max(0f, Mathf.Abs(p.z - b.center.z) - b.extents.z);
        return Mathf.Sqrt(dx * dx + dz * dz);
    }
}
