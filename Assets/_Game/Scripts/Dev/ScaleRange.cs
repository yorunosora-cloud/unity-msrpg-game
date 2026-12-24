using System;
using UnityEngine;
using UnityEngine.InputSystem;

/// <summary>
/// 건물 크기 비교장(개발용). 걸어 다니며 캐릭터와 랜드마크의 비율을 본다.
/// , . 이전/다음 건물 앞으로 · 휠/PageUp·Down 카메라 거리 · Home 가까이.
/// </summary>
public class ScaleRange : MonoBehaviour
{
    [Serializable]
    public struct Spot { public string name; public float height; public Vector3 spawn; }

    public Spot[] spots = Array.Empty<Spot>();

    const float Near = 7f, Far = 260f;
    Transform _player;
    Camera _cam;
    float _distance = Near;
    int _index;

    void Awake()
    {
        var player = new GameObject("Player") { tag = "Player" };
        if (spots.Length > 0) player.transform.position = spots[0].spawn;
        var cc = player.AddComponent<CharacterController>();
        cc.center = new Vector3(0f, 1f, 0f); cc.radius = 0.3f; cc.height = 2f;
        player.AddComponent<PlayerController>();
        player.AddComponent<BoxCharacterBuilder>();
        player.AddComponent<PlayerCombat>();
        player.AddComponent<PlayerSkills>();
        player.AddComponent<PartyController>();
        _player = player.transform;
        _cam = Camera.main;
    }

    void Go(int index)
    {
        if (spots.Length == 0) return;
        _index = (index % spots.Length + spots.Length) % spots.Length;
        var cc = _player.GetComponent<CharacterController>();
        cc.enabled = false;                    // 켜 둔 채로는 순간이동이 되돌려진다
        _player.position = spots[_index].spawn;
        cc.enabled = true;
    }

    void Update()
    {
        var kb = Keyboard.current;
        if (kb != null)
        {
            if (kb.periodKey.wasPressedThisFrame) Go(_index + 1);
            else if (kb.commaKey.wasPressedThisFrame) Go(_index - 1);
            if (kb.homeKey.wasPressedThisFrame) _distance = Near;
            if (kb.pageUpKey.isPressed) _distance *= 1f + Time.deltaTime * 1.5f;
            if (kb.pageDownKey.isPressed) _distance /= 1f + Time.deltaTime * 1.5f;
        }
        var mouse = Mouse.current;
        if (mouse != null)
        {
            float wheel = mouse.scroll.ReadValue().y;
            if (wheel != 0f) _distance *= wheel > 0f ? 0.85f : 1.18f;
        }
        _distance = Mathf.Clamp(_distance, Near, Far);
    }

    void LateUpdate()
    {
        if (_cam == null || _player == null) return;
        // 가까울 때는 어깨 높이에서 올려다보고, 멀어질수록 건물 전체가 보이게 올라간다
        float t = Mathf.InverseLerp(Near, Far, _distance);
        var pos = _player.position + new Vector3(0f, Mathf.Lerp(2.6f, 90f, t), -_distance);
        var look = _player.position + new Vector3(0f, Mathf.Lerp(3.5f, 40f, t), Mathf.Lerp(4f, 60f, t));
        _cam.transform.SetPositionAndRotation(pos, Quaternion.LookRotation(look - pos));
    }

    void OnGUI()
    {
        if (spots.Length == 0) return;
        var s = spots[_index];
        var style = new GUIStyle(GUI.skin.box) { fontSize = 18 };
        style.normal.textColor = Color.white;
        GUI.Box(new Rect(10, 10, 470, 34), $"[{_index + 1}/{spots.Length}] {s.name} · 높이 약 {s.height:0}m · 캐릭터 2m", style);
        GUI.Box(new Rect(10, 48, 470, 30), ",  . 건물 바꾸기    휠/PageUp·Down 거리    Home 가까이", style);
    }
}
