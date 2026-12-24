using TMPro;
using UnityEngine;
using UnityEngine.UI;

/// <summary>처음 들어올 때와 발밑 칸이 없을 때 화면을 가리고 조작을 멈춘다 (설계도 27 §3-3).</summary>
[RequireComponent(typeof(WorldStreamer))]
public class LoadingScreen : MonoBehaviour
{
    WorldStreamer _streamer;
    GameObject _overlay;
    Transform _player;
    bool _firstDone, _blocking, _ownsLock;

    public bool Blocking => _blocking;

    void Awake()
    {
        _streamer = GetComponent<WorldStreamer>();
        _overlay = new GameObject("LoadingOverlay");
        _overlay.transform.SetParent(transform, false);
        var canvas = _overlay.AddComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = 100;

        var bg = new GameObject("Bg").AddComponent<Image>();
        bg.transform.SetParent(_overlay.transform, false);
        bg.color = Color.black;
        Stretch(bg.rectTransform);

        var label = new GameObject("Label").AddComponent<TextMeshProUGUI>();
        label.transform.SetParent(_overlay.transform, false);
        label.text = "불러오는 중…";
        label.fontSize = 36;
        label.alignment = TextAlignmentOptions.Center;
        Stretch(label.rectTransform);
    }

    static void Stretch(RectTransform rt)
    {
        rt.anchorMin = Vector2.zero; rt.anchorMax = Vector2.one;
        rt.offsetMin = rt.offsetMax = Vector2.zero;
    }

    void Start()
    {
        var go = GameObject.FindGameObjectWithTag("Player");
        if (go != null) _player = go.transform;
        Apply(true);
    }

    void LateUpdate() => Refresh();

    /// <summary>지금 플레이어 위치로 판정한다(순간이동 직후에도 낡은 값을 쓰지 않는다).</summary>
    public void Refresh()
    {
        if (_player == null) return;
        var pos = _player.position;
        if (!_firstDone && _streamer.IsRangeLoaded(pos)) _firstDone = true;
        Apply(!_firstDone || !_streamer.IsAreaReady(pos));
        // 다른 패널이 잠금을 쥔 채 가려졌으면, 풀리는 대로 가져온다
        if (_blocking && !_ownsLock) _ownsLock = UIManager.TryOpen();
    }

    void Apply(bool block)
    {
        if (block == _blocking) return;
        _blocking = block;
        _overlay.SetActive(block);
        if (_player != null)
        {
            var pc = _player.GetComponent<PlayerController>();
            if (pc != null) pc.enabled = !block;
            var fall = _player.GetComponent<FallRecovery>();
            if (fall != null) fall.enabled = !block;
        }
        if (block) _ownsLock = UIManager.TryOpen();
        else if (_ownsLock) { UIManager.Close(); _ownsLock = false; }
    }

    void OnDestroy()
    {
        if (_ownsLock) UIManager.Close();   // 잠금은 static이라 씬을 넘어 남는다
    }
}
