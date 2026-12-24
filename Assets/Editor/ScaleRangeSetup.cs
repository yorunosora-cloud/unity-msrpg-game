using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

/// <summary>
/// Blender 랜드마크를 한 줄로 세운 크기 비교 장면을 만든다(메뉴 MSRPG/Setup Scale Compare Scene).
/// 환경 변수 MSRPG_SHOTS에 폴더를 주면 캐릭터 크기 막대와 함께 미리보기도 찍는다.
/// </summary>
public static class ScaleRangeSetup
{
    const string ScenePath = "Assets/_Game/Scenes/ScaleRange.unity";
    const string Models = "Assets/_Game/Art/Models/";

    // (파일, 이름, 앞쪽에 설 거리)
    static readonly (string file, string name, float front)[] List =
    {
        ("Bios/BiosPavilion", "바이오스 누각", 0f),
        ("Alchemia/ElementCathedral", "원소 주기율표 대성당", 74f),
        ("Alchemia/BenzeneTemple", "벤젠의 육각 신전", 118f),
        ("Bios/HelixPalace", "이중나선 황궁", 68f),
        ("EarthSci/PangaeaRuins", "판게아 유적", 148f),
        ("Cybernesia/TuringTower", "튜링 테스트 탑", 130f),
    };

    static readonly string[] Glowing = { "Neon", "LitCell", "BlueGlass", "PinkGlass", "Magma", "HelixLight", "PiLight" };

    [MenuItem("MSRPG/Setup Scale Compare Scene")]
    public static void Run()
    {
        var scene = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);
        var cam = Camera.main;
        cam.farClipPlane = 3000f;
        cam.fieldOfView = 55f;

        var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
        ground.name = "Ground";
        ground.transform.localScale = new Vector3(260f, 1f, 90f);
        ground.transform.position = new Vector3(800f, -0.05f, 0f);
        ground.GetComponent<Renderer>().sharedMaterial =
            new Material(Shader.Find("Universal Render Pipeline/Lit")) { color = new Color(0.36f, 0.42f, 0.3f) };

        var spots = new List<ScaleRange.Spot>();
        var cache = new Dictionary<Material, Material>();
        float edge = 0f;
        foreach (var (file, label, front) in List)
        {
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>($"{Models}{file}.fbx");
            if (asset == null) { Debug.LogError($"[ScaleRange] 모델 없음: {file}"); continue; }
            var go = (GameObject)PrefabUtility.InstantiatePrefab(asset);
            go.name = label;
            // Blender 앞면(-Y)은 Unity에서 +Z(모델의 정면)로 들어온다. 장면에서는 -Z 쪽에서 다가가므로 돌려 세운다
            go.transform.rotation = Quaternion.Euler(0f, 180f, 0f) * go.transform.rotation;
            var b = Bounds(go);
            var shift = new Vector3(edge - b.min.x, 0f, 0f);
            go.transform.position += shift;
            edge += b.size.x + 30f;
            b = Bounds(go);

            foreach (var mf in go.GetComponentsInChildren<MeshFilter>())
                mf.gameObject.AddComponent<MeshCollider>().sharedMesh = mf.sharedMesh;
            foreach (var r in go.GetComponentsInChildren<Renderer>())
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++) mats[i] = Glow(mats[i], cache);
                r.sharedMaterials = mats;
            }

            var origin = go.transform.position;
            float z = front > 0f ? origin.z - front : b.min.z - 8f;
            spots.Add(new ScaleRange.Spot { name = label, height = b.max.y, spawn = new Vector3(origin.x, 0.2f, z) });
            Debug.Log($"[ScaleRange] {label} size={b.size} min={b.min} max={b.max}");
        }

        new GameObject("ScaleRange").AddComponent<ScaleRange>().spots = spots.ToArray();
        EditorSceneManager.SaveScene(scene, ScenePath);

        var dir = Environment.GetEnvironmentVariable("MSRPG_SHOTS");
        if (!string.IsNullOrEmpty(dir)) Capture(cam, spots, dir);
    }

    static Bounds Bounds(GameObject go)
    {
        var rs = go.GetComponentsInChildren<Renderer>();
        var b = rs[0].bounds;
        foreach (var r in rs) b.Encapsulate(r.bounds);
        return b;
    }

    static Material Glow(Material source, Dictionary<Material, Material> cache)
    {
        if (source == null || !Array.Exists(Glowing, g => source.name.StartsWith(g))) return source;
        if (cache.TryGetValue(source, out var made)) return made;
        made = new Material(source);
        made.EnableKeyword("_EMISSION");
        made.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
        made.SetColor("_EmissionColor", source.color.linear * 2f);
        return cache[source] = made;
    }

    static void Capture(Camera cam, List<ScaleRange.Spot> spots, string dir)
    {
        Directory.CreateDirectory(dir);
        var body = new Material(Shader.Find("Universal Render Pipeline/Lit")) { color = new Color(0.9f, 0.15f, 0.1f) };
        var rt = new RenderTexture(960, 600, 24) { antiAliasing = 4 };
        cam.targetTexture = rt;
        for (int i = 0; i < spots.Count; i++)
        {
            var at = spots[i].spawn;
            var man = GameObject.CreatePrimitive(PrimitiveType.Capsule);   // 캐릭터와 같은 2m
            man.transform.position = at + Vector3.up;
            man.transform.localScale = new Vector3(0.6f, 1f, 0.6f);
            man.GetComponent<Renderer>().sharedMaterial = body;
            var pos = at + new Vector3(2f, 2.6f, -9f);
            cam.transform.SetPositionAndRotation(pos, Quaternion.LookRotation(at + new Vector3(0f, 7f, 14f) - pos));
            cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            File.WriteAllBytes(Path.Combine(dir, $"{i}.png"), tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
            UnityEngine.Object.DestroyImmediate(man);
        }
        RenderTexture.active = null;
        cam.targetTexture = null;
    }
}
