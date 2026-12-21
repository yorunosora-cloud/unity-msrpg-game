using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;

/// <summary>
/// 메조리아 허브를 단일 씬으로 짓는 기존 방식. 그리드 셀 스트리밍(BootstrapSetup +
/// CellSplitter, 설계도 20번) 전환이 검증될 때까지 유지한다.
/// 시스템 리그(조명·Player·Camera·UI 일체)는 BootstrapSetup.BuildRig()를 공유해서 짓는다.
/// </summary>
public static class MesoriaSetup
{
    const string FONT_SDF_PATH = "Assets/_Game/Art/Fonts/malgun SDF.asset";
    const string SCENE_PATH    = "Assets/_Game/Scenes/Mesoria.unity";

    [MenuItem("MSRPG/Setup Mesoria Scene")]
    public static void Run()
    {
        var korFont = AssetDatabase.LoadAssetAtPath<TMPro.TMP_FontAsset>(FONT_SDF_PATH);

        // 새 빈 씬
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        // 시스템 리그(조명·GameBootstrap·Player·Camera·EventSystem·UI Canvas·HUD 일체)
        BootstrapSetup.BuildRig(korFont);

        // 허브 맵 환경 생성 (지면·바다·부두·포탈·건물·광장·탑·조명·경계 벽 일체)
        MesoriaHubBuilder.Build();

        // 씬 저장
        System.IO.Directory.CreateDirectory(Application.dataPath + "/_Game/Scenes");
        EditorSceneManager.SaveScene(scene, SCENE_PATH);
        AssetDatabase.Refresh();

        // Meta UI 자동 추가 (Setup Meta UI 별도 실행 불필요) — HubLab/HubLibrary가 이미
        // 이 씬에 있으므로 BuildingAction 와이어링까지 정상적으로 붙는다.
        MetaUISetup.Run();

        Debug.Log("[MSRPG] ✅ Mesoria 씬 생성 완료! Q=평타, U/I/O/H/J/K=스킬, 1/2/3=파티 교체, E=건물 상호작용(연구소·도서관·길드), C=도감, Tab=인벤토리.");
    }

    // ── 적 스폰 (현재 미사용 — 향후 테스트용으로 보존) ────────────────────────

    static void SpawnEnemies(Transform playerTransform)
    {
        var specs = new (Continent weakness, float radius, float angle)[]
        {
            (Continent.Physics,   7f,   0f),   // 정면 — 크리티컬 확인용
            (Continent.Chemistry, 8f,  60f),
            (Continent.Biology,   9f, 130f),
            (Continent.EarthSci,  7f, 200f),
            (Continent.Math,      8f, 280f),
        };

        foreach (var (weakness, radius, angleDeg) in specs)
        {
            float rad = angleDeg * Mathf.Deg2Rad;
            var pos = playerTransform.position
                    + new Vector3(Mathf.Sin(rad), 0f, Mathf.Cos(rad)) * radius;

            var go = new GameObject($"Enemy_{weakness}");
            go.transform.position = pos;
            var enemy = go.AddComponent<Enemy>();

            var so = new SerializedObject(enemy);
            so.FindProperty("weakness").enumValueIndex = (int)weakness;
            so.ApplyModifiedProperties();
        }
    }
}
