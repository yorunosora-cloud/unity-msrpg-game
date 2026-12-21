using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 랜드마크 원경 실루엣. World_Silhouettes.unity(항상 로드)에 배치된다.
/// 자신이 속한 진짜 칸(cellId)이 로드되면 숨고, 언로드되면 다시 보인다 — WorldStreamer가 토글한다.
/// </summary>
public class LandmarkSilhouette : MonoBehaviour
{
    public Vector2Int cellId;

    static readonly Dictionary<Vector2Int, List<LandmarkSilhouette>> ByCell =
        new Dictionary<Vector2Int, List<LandmarkSilhouette>>();

    void OnEnable()
    {
        if (!ByCell.TryGetValue(cellId, out var list))
            ByCell[cellId] = list = new List<LandmarkSilhouette>();
        list.Add(this);
    }

    void OnDisable()
    {
        if (ByCell.TryGetValue(cellId, out var list))
            list.Remove(this);
    }

    /// <summary>해당 칸의 실루엣들을 표시/숨김. 진짜 칸이 로드되면 false(숨김)로 호출된다.</summary>
    public static void SetVisible(Vector2Int cellId, bool visible)
    {
        if (!ByCell.TryGetValue(cellId, out var list)) return;
        foreach (var s in list)
            if (s != null) s.gameObject.SetActive(visible);
    }
}
