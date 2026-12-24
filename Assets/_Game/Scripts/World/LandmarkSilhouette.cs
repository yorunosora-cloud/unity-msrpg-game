using UnityEngine;

/// <summary>먼 랜드마크 실루엣 (설계도 27 §3-4). 플레이어가 멀 때만 보인다.</summary>
public class LandmarkSilhouette : MonoBehaviour
{
    public Bounds bounds;
    public float showDistance = 200f;

    Renderer[] _renderers;
    Transform _player;
    bool _visible = true;

    public static bool ShouldShow(Bounds b, Vector3 player, float distance)
        => CellRules.HorizontalDistance(b, player) > distance;

    void Start() => _renderers = GetComponentsInChildren<Renderer>(true);

    void Update()
    {
        if (_player == null)
        {
            var go = GameObject.FindGameObjectWithTag("Player");
            if (go == null) return;
            _player = go.transform;
        }
        bool show = ShouldShow(bounds, _player.position, showDistance);
        if (show == _visible) return;
        _visible = show;
        foreach (var r in _renderers) r.enabled = show;
    }
}
