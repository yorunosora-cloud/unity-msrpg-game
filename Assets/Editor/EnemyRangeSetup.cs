using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

/// <summary>적 공격 시험장 장면 생성(메뉴 MSRPG/Test/Enemy Range).</summary>
public static class EnemyRangeSetup
{
    const string Path = "Assets/_Game/Scenes/EnemyRange.unity";

    [MenuItem("MSRPG/Test/Enemy Range")]
    public static void Run()
    {
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        new GameObject("EnemyRange").AddComponent<EnemyRange>();
        EditorSceneManager.SaveScene(scene, Path);
        Debug.Log("[EnemyRangeSetup] 저장: " + Path + " — Play 후 , . 로 적을 바꾼다.");
    }
}
