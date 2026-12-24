using UnityEngine;

/// <summary>먼 랜드마크 실루엣 (설계도 27 §3-4). 플레이어가 멀거나 진짜 건물이 아직 없을 때 보인다.</summary>
public class LandmarkSilhouette : MonoBehaviour
{
    public Bounds bounds;
    public float showDistance = 190f;

    Renderer[] _renderers;
    Transform _player;
    WorldStreamer _streamer;
    bool _visible = true;

    public static bool ShouldShow(Bounds b, Vector3 player, float distance, bool buildingLoaded = true)
        => !buildingLoaded || CellRules.HorizontalDistance(b, player) > distance;

    void Start() => _renderers = GetComponentsInChildren<Renderer>(true);

    void Update()
    {
        if (_player == null)
        {
            var go = GameObject.FindGameObjectWithTag("Player");
            if (go == null) return;
            _player = go.transform;
        }
        if (_streamer == null) _streamer = FindFirstObjectByType<WorldStreamer>();
        bool loaded = _streamer == null || _streamer.IsBuildingLoaded(bounds);
        float distance = _streamer != null ? _streamer.SilhouetteDistance : showDistance;   // 설정만 바꾸면 되게
        bool show = ShouldShow(bounds, _player.position, distance, loaded);
        if (show == _visible) return;
        _visible = show;
        foreach (var r in _renderers) r.enabled = show;
    }
}
