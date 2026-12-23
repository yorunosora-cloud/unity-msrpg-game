using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;

/// <summary>
/// 적 공격 시험장(개발용). 빈 장면에 이 컴포넌트 하나만 두면 바닥·카메라·파티·적을 만든다.
/// , . 이전/다음 적 · Backspace 다시 배치(파티 회복) · - = 거리 조절은 없음(직접 이동).
/// </summary>
public class EnemyRange : MonoBehaviour
{
    public static readonly Vector3 CameraOffset = new(0f, 13f, -10f);
    public const float SpawnDistance = 4f;

    /// <summary>먼저 보여 줄 대표 적(이름, 마릿수). 이후에는 도감의 나머지 적이 이어진다.</summary>
    static readonly (string name, int count)[] Featured =
    {
        ("관성 황소", 1), ("만유인력 사과", 1), ("작은 직교날개 새", 1), ("마찰력 정령", 1), ("거대 컴퍼스", 1),
        ("좌표 모눈자", 1), ("칸토르의 용", 1), ("p 오비탈 덩굴", 1), ("떠도는 소형 태양", 1), ("꽃피는 포자 어미", 1),
        ("작은 표면적 인형", 2), ("합성체", 2), ("자물쇠지기", 1),
    };

    public Transform Player { get; private set; }
    public int Index { get; private set; }
    List<(EnemyDef def, int count)> _list;

    public int Count => _list.Count;
    public EnemyDef Current => _list[Index].def;

    void Awake()
    {
        BuildWorld();
        _list = new List<(EnemyDef, int)>();
        foreach (var (name, count) in Featured)
        {
            var d = EnemyCatalog.All.FirstOrDefault(e => e.nameKo == name && e.tier != EnemyTier.Boss);
            if (d != null) _list.Add((d, count));
        }
        foreach (var d in EnemyCatalog.All)
            if ((d.tier == EnemyTier.Normal || d.tier == EnemyTier.MiniBoss) && !_list.Any(x => x.def.id == d.id))
                _list.Add((d, 1));
    }

    void Start() => Show(0);

    void BuildWorld()
    {
        var sun = new GameObject("Sun").AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.transform.rotation = Quaternion.Euler(50f, -30f, 0f);

        var floor = GameObject.CreatePrimitive(PrimitiveType.Plane);
        floor.name = "Floor";
        floor.transform.localScale = new Vector3(8f, 1f, 8f);
        var mat = new Material(Shader.Find("Universal Render Pipeline/Lit")) { color = new Color(0.32f, 0.36f, 0.32f) };
        floor.GetComponent<Renderer>().material = mat;

        var player = new GameObject("Player") { tag = "Player" };
        player.transform.position = new Vector3(0f, 0.1f, 0f);
        var cc = player.AddComponent<CharacterController>();
        cc.center = new Vector3(0f, 1f, 0f); cc.radius = 0.3f; cc.height = 2f;
        player.AddComponent<PlayerController>();
        player.AddComponent<BoxCharacterBuilder>();
        player.AddComponent<PlayerCombat>();
        player.AddComponent<PlayerSkills>();
        player.AddComponent<PartyController>();
        Player = player.transform;

        var cam = Camera.main;
        if (cam == null)
        {
            var go = new GameObject("Main Camera") { tag = "MainCamera" };
            cam = go.AddComponent<Camera>();
            go.AddComponent<AudioListener>();
        }
        var follow = cam.gameObject.GetComponent<FollowCamera>();
        if (follow == null) follow = cam.gameObject.AddComponent<FollowCamera>();
        follow.Configure(Player, CameraOffset);
    }

    /// <summary>index번 적을 플레이어 앞에 배치(기존 적·예고는 지운다).</summary>
    public void Show(int index)
    {
        Index = ((index % Count) + Count) % Count;
        Clear();
        var (def, count) = _list[Index];
        for (int i = 0; i < count; i++)
        {
            var at = Player.position + new Vector3((i - (count - 1) * 0.5f) * 3f, 0f, SpawnDistance);
            at.y = 0f;
            var e = EnemyFactory.Spawn(def.id, at);
            if (e != null) e.NoRespawn = true;
        }
    }

    void Clear()
    {
        foreach (var e in Enemy.All.ToArray()) if (e != null) Destroy(e.gameObject);
        foreach (var t in Telegraph.All.ToArray()) if (t != null) Destroy(t.gameObject);
        foreach (var p in FindObjectsByType<BossProjectile>(FindObjectsSortMode.None)) Destroy(p.gameObject);
    }

    void HealParty()
    {
        if (PlayerRuntime.Party == null) return;
        foreach (var m in PlayerRuntime.Party.Members) m.RestoreFull();
    }

    void Update()
    {
        var kb = Keyboard.current;
        if (kb == null) return;
        if (kb.periodKey.wasPressedThisFrame) Show(Index + 1);
        else if (kb.commaKey.wasPressedThisFrame) Show(Index - 1);
        else if (kb.backspaceKey.wasPressedThisFrame) { HealParty(); Show(Index); }
    }

    void OnGUI()
    {
        if (_list == null || _list.Count == 0) return;
        var d = Current;
        var style = new GUIStyle(GUI.skin.box) { alignment = TextAnchor.UpperLeft, fontSize = 18, wordWrap = true };
        style.normal.textColor = Color.white;
        var lines = EnemyCatalog.AttacksOf(d.id).Select(a =>
            $"· {a.AttackName} ({a.Form}{(a.Pattern.Length > 0 ? " " + a.Pattern : "")}{(a.EffectCodes.Length > 0 ? " " + a.EffectCodes : "")}) {a.Damage}");
        var c = PlayerRuntime.Active;
        string hp = c != null ? $"\n{c.DisplayName}  HP {c.Hp}/{c.MaxHp}" : "";
        GUI.Box(new Rect(10, 10, 430, 150), $"[{Index + 1}/{Count}] {d.nameKo} ({d.tier})\n{string.Join("\n", lines)}{hp}", style);
        GUI.Box(new Rect(10, 165, 430, 30), ",  . 적 바꾸기    Backspace 다시 배치·회복", style);
    }
}
