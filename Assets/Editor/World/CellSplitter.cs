using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>메조리아를 Bootstrap + World_Always + Cell_X_Y 씬으로 나눈다 (설계도 27 §3-2).</summary>
public static class CellSplitter
{
    const string WORLD_DIR = "Assets/_Game/Scenes/World";
    const string SOURCE    = WORLD_DIR + "/_BuildSource.unity";
    const string BOOTSTRAP = "Assets/_Game/Scenes/Bootstrap.unity";
    const string CONFIG    = "Assets/_Game/Resources/World/WorldGridConfig.asset";
    const string SIL_MAT   = "Assets/_Game/Materials/Silhouette.mat";

    /// <summary>
    /// 자식 하나가 한 단위인 루트. 나머지 루트는 통째로 한 단위.
    /// HubRoadNetwork는 가로등만 떼고 도로·광장은 루트째 World_Always에 남긴다(설계도 27 §3-1).
    /// </summary>
    static readonly HashSet<string> Containers = new HashSet<string>
        { "HubPaveBase", "HubRoadNetwork", "HubFillerBuildings" };

    const string BACKUP = "Assets/_Game/Scenes/World_backup";

    [MenuItem("MSRPG/World/Build Region")]
    public static void Run()
    {
        if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;

        // 도중에 실패하면 이전 칸 씬을 되돌린다
        AssetDatabase.DeleteAsset(BACKUP);
        bool had = AssetDatabase.IsValidFolder(WORLD_DIR);
        if (had) AssetDatabase.MoveAsset(WORLD_DIR, BACKUP);
        try { Split(); }
        catch
        {
            if (had)
            {
                EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                AssetDatabase.DeleteAsset(WORLD_DIR);
                AssetDatabase.MoveAsset(BACKUP, WORLD_DIR);
            }
            throw;
        }
        AssetDatabase.DeleteAsset(BACKUP);
    }

    static void Split()
    {
        System.IO.Directory.CreateDirectory(WORLD_DIR);
        System.IO.Directory.CreateDirectory("Assets/_Game/Resources/World");
        System.IO.Directory.CreateDirectory("Assets/_Game/Materials");
        AssetDatabase.Refresh();

        _silhouetteRenderers = 0;
        var source = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        // 새 씬(Single)을 열면 그 전에 읽은 에셋은 내려갈 수 있으므로 뒤에 읽는다
        var config = AssetDatabase.LoadAssetAtPath<WorldGridConfig>(CONFIG);
        if (config == null)
        {
            config = ScriptableObject.CreateInstance<WorldGridConfig>();
            AssetDatabase.CreateAsset(config, CONFIG);
        }
        MesoriaHubBuilder.Build();
        MetaUISetup.WireHubButtons();
        EditorSceneManager.SaveScene(source, SOURCE);   // 이름 없는 씬이 있으면 추가 씬을 못 만든다

        int before = CountRenderers(source);
        var units = CollectUnits(source);
        Validate(units);

        var always = new List<GameObject>();
        var cells = new Dictionary<Vector2Int, List<GameObject>>();
        var silMat = SilhouetteMaterial();
        int silhouettes = 0;

        foreach (var unit in units)
        {
            bool hasBounds = TryBounds(unit, out var b);

            foreach (var marker in unit.GetComponentsInChildren<MapMarker>(true))
            {
                always.Add(CopyMarker(marker, source));
                if (hasBounds && marker.kind != MapMarker.IconKind.Portal)
                {
                    always.Add(MakeSilhouette(unit, b, silMat, config.silhouetteDistance, source));
                    silhouettes++;
                }
                Object.DestroyImmediate(marker);
            }

            if (!hasBounds || CellRules.IsAlways(b.size, config.cellSize)) { always.Add(unit); continue; }

            var cell = config.WorldToCell(b.center);
            if (!cells.TryGetValue(cell, out var list)) cells[cell] = list = new List<GameObject>();
            list.Add(unit);
        }

        int after = 0;
        after += SaveAs(config.alwaysScene, always);
        foreach (var kv in cells) after += SaveAs(WorldGridConfig.CellSceneName(kv.Key), kv.Value);

        // 실루엣은 복사본이라 비교에서 뺀다
        after -= _silhouetteRenderers;
        if (after != before) Debug.LogError($"[CellSplitter] 렌더러 수가 다릅니다: 전 {before}, 후 {after}");

        config.existingCells = cells.Keys.OrderBy(c => c.x).ThenBy(c => c.y).ToList();
        config.RebuildLookup();
        EditorUtility.SetDirty(config);
        AssetDatabase.SaveAssets();

        BootstrapSetup.Run();
        AssetDatabase.DeleteAsset(SOURCE);
        RegisterScenes(AssetDatabase.LoadAssetAtPath<WorldGridConfig>(CONFIG));

        Debug.Log($"[CellSplitter] 완료: 칸 {cells.Count}개, 항상 {always.Count}개, 실루엣 {silhouettes}개, 렌더러 {before}개");
    }

    static int _silhouetteRenderers;

    static int CountRenderers(Scene s)
        => s.GetRootGameObjects().Sum(g => g.GetComponentsInChildren<Renderer>(true).Length);

    static List<GameObject> CollectUnits(Scene source)
    {
        var units = new List<GameObject>();
        foreach (var root in source.GetRootGameObjects())
        {
            if (!Containers.Contains(root.name)) { units.Add(root); continue; }
            bool roads = root.name == "HubRoadNetwork";
            var children = root.transform.Cast<Transform>()
                .Where(t => !roads || t.name.StartsWith("Lamp")).ToList();
            foreach (var child in children)
            {
                child.SetParent(null, true);
                units.Add(child.gameObject);
            }
            if (roads) units.Add(root);
            else Object.DestroyImmediate(root);
        }
        return units;
    }

    /// <summary>씬에 묻힌 재질과, 다른 단위를 가리키는 참조를 찾는다.</summary>
    static void Validate(List<GameObject> units)
    {
        foreach (var unit in units)
        {
            foreach (var r in unit.GetComponentsInChildren<Renderer>(true))
                if (r.sharedMaterials.Any(m => m != null && !EditorUtility.IsPersistent(m)))
                    Debug.LogError($"[CellSplitter] 저장되지 않은 재질: {unit.name}/{r.name}");

            foreach (var comp in unit.GetComponentsInChildren<MonoBehaviour>(true))
            {
                if (comp == null) continue;
                var p = new SerializedObject(comp).GetIterator();
                while (p.NextVisible(true))
                {
                    if (p.propertyType != SerializedPropertyType.ObjectReference) continue;
                    var t = p.objectReferenceValue is Component c ? c.transform
                          : p.objectReferenceValue is GameObject g ? g.transform : null;
                    if (t != null && !EditorUtility.IsPersistent(t) && !t.IsChildOf(unit.transform))
                        Debug.LogError($"[CellSplitter] 다른 단위 참조: {unit.name} → {t.name} ({p.propertyPath})");
                }
            }
        }
    }

    static bool TryBounds(GameObject go, out Bounds bounds)
    {
        var rs = go.GetComponentsInChildren<Renderer>(true);
        bounds = rs.Length > 0 ? rs[0].bounds : default;
        foreach (var r in rs) bounds.Encapsulate(r.bounds);
        return rs.Length > 0;
    }

    static GameObject CopyMarker(MapMarker src, Scene scene)
    {
        var go = new GameObject($"Marker_{src.displayName}");
        SceneManager.MoveGameObjectToScene(go, scene);
        go.transform.SetPositionAndRotation(src.transform.position, src.transform.rotation);
        EditorUtility.CopySerialized(src, go.AddComponent<MapMarker>());
        return go;
    }

    static GameObject MakeSilhouette(GameObject unit, Bounds b, Material mat, float distance, Scene scene)
    {
        var root = new GameObject($"Silhouette_{unit.name}");
        SceneManager.MoveGameObjectToScene(root, scene);
        var sil = root.AddComponent<LandmarkSilhouette>();
        sil.bounds = b;
        sil.showDistance = distance;

        foreach (var mf in unit.GetComponentsInChildren<MeshFilter>(true))
        {
            var r = mf.GetComponent<MeshRenderer>();
            if (r == null || mf.sharedMesh == null) continue;
            var s = r.bounds.size;
            if (Mathf.Max(s.x, s.y, s.z) < 8f) continue;   // 큰 덩어리만

            var part = new GameObject(mf.name);
            SceneManager.MoveGameObjectToScene(part, scene);
            part.transform.SetPositionAndRotation(mf.transform.position, mf.transform.rotation);
            part.transform.localScale = mf.transform.lossyScale;
            part.transform.SetParent(root.transform, true);
            part.AddComponent<MeshFilter>().sharedMesh = mf.sharedMesh;
            var pr = part.AddComponent<MeshRenderer>();
            pr.sharedMaterial = mat;
            pr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            pr.receiveShadows = false;
            _silhouetteRenderers++;
        }
        return root;
    }

    static Material SilhouetteMaterial()
    {
        var mat = AssetDatabase.LoadAssetAtPath<Material>(SIL_MAT);
        if (mat != null) return mat;
        mat = new Material(Shader.Find("MSRPG/Silhouette"));
        AssetDatabase.CreateAsset(mat, SIL_MAT);
        return mat;
    }

    /// <summary>객체들을 새 씬으로 옮겨 저장하고 렌더러 수를 돌려준다.</summary>
    static int SaveAs(string sceneName, List<GameObject> objects)
    {
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
        foreach (var go in objects) SceneManager.MoveGameObjectToScene(go, scene);
        int count = CountRenderers(scene);
        EditorSceneManager.SaveScene(scene, $"{WORLD_DIR}/{sceneName}.unity");
        EditorSceneManager.CloseScene(scene, true);
        return count;
    }

    static void RegisterScenes(WorldGridConfig config)
    {
        var paths = new List<string> { "Assets/_Game/Scenes/Login.unity", BOOTSTRAP,
                                       $"{WORLD_DIR}/{config.alwaysScene}.unity" };
        paths.AddRange(config.existingCells.Select(c => $"{WORLD_DIR}/{WorldGridConfig.CellSceneName(c)}.unity"));
        paths.Add("Assets/_Game/Scenes/Atlantis.unity");
        paths.Add("Assets/_Game/Scenes/Mesoria.unity");   // 검증이 끝나면 뺀다
        EditorBuildSettings.scenes = paths.Select(p => new EditorBuildSettingsScene(p, true)).ToArray();
    }
}
