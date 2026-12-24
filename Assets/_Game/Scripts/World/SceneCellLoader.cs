using System;
using UnityEngine.SceneManagement;

/// <summary>PC용: 빌드에 포함된 씬을 애디티브로 불러온다.</summary>
public class SceneCellLoader : ICellLoader
{
    public bool Load(string sceneName, Action done)
    {
        if (SceneManager.GetSceneByName(sceneName).isLoaded) { done(); return true; }
        var op = SceneManager.LoadSceneAsync(sceneName, LoadSceneMode.Additive);
        if (op == null) return false;
        op.completed += _ => done();
        return true;
    }

    public bool Unload(string sceneName, Action done)
    {
        if (!SceneManager.GetSceneByName(sceneName).isLoaded) { done(); return true; }   // 안 그러면 예외
        var op = SceneManager.UnloadSceneAsync(sceneName);
        if (op == null) return false;
        op.completed += _ => done();
        return true;
    }
}
