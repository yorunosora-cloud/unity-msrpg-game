using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

/// <summary>
/// 에디터 빌더들이 색상별로 재질을 공유해서 쓰게 하는 캐시.
/// new Material()을 씬마다 새로 만들면 칸 씬이 수천 개의 중복 재질을 떠안게 된다.
/// </summary>
public static class MaterialCache
{
    const string DIR = "Assets/_Game/Materials/Generated";

    static readonly Dictionary<string, Material> Cache = new Dictionary<string, Material>();

    public static Material Get(Color c)
    {
        string key = "Lit_" + ColorUtility.ToHtmlStringRGBA(c);
        return GetOrCreate(key, () =>
        {
            var m = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            m.color = c;
            return m;
        });
    }

    public static Material GetEmissive(Color col, Color emit)
    {
        string key = "Lit_" + ColorUtility.ToHtmlStringRGBA(col) + "_E_" + ColorUtility.ToHtmlStringRGBA(emit);
        return GetOrCreate(key, () =>
        {
            var m = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            m.color = col;
            m.SetColor("_EmissionColor", emit);
            m.EnableKeyword("_EMISSION");
            return m;
        });
    }

    static Material GetOrCreate(string key, System.Func<Material> factory)
    {
        if (Cache.TryGetValue(key, out var cached) && cached != null)
            return cached;

        string path = DIR + "/" + key + ".mat";
        var existing = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (existing != null)
        {
            Cache[key] = existing;
            return existing;
        }

        if (!Directory.Exists(DIR))
            Directory.CreateDirectory(DIR);

        var mat = factory();
        AssetDatabase.CreateAsset(mat, path);
        Cache[key] = mat;
        return mat;
    }
}
