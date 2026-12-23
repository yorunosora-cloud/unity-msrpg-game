using System.Collections;
using System.IO;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

/// <summary>시험장 화면 캡처(수동 실행 전용). 환경 변수 MSRPG_SHOTS 폴더에 PNG를 저장한다.</summary>
public class EnemyRangeCaptureTests
{
    static void Shoot(Camera cam, string path)
    {
        var rt = new RenderTexture(960, 640, 24);
        cam.targetTexture = rt; cam.Render();
        RenderTexture.active = rt;
        var tex = new Texture2D(960, 640, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, 960, 640), 0, 0); tex.Apply();
        File.WriteAllBytes(path, tex.EncodeToPNG());
        cam.targetTexture = null; RenderTexture.active = null;
        Object.Destroy(tex); rt.Release(); Object.Destroy(rt);
    }

    [UnityTest, Explicit("화면 캡처")] public IEnumerator Capture()
    {
        string dir = System.Environment.GetEnvironmentVariable("MSRPG_SHOTS");
        Assert.IsNotEmpty(dir);
        Directory.CreateDirectory(dir);
        var range = new GameObject("EnemyRange").AddComponent<EnemyRange>();
        yield return null; yield return null;
        var cam = Camera.main;
        for (int i = 0; i < 13; i++)
        {
            if (PlayerRuntime.Party != null) foreach (var m in PlayerRuntime.Party.Members) m.RestoreFull();
            range.Show(i);
            range.Player.position = new Vector3(0, 0.1f, 0);
            // 예고가 보이는 순간을 여러 번 찍는다
            float[] at = { 0.5f, 1.2f, 2.2f };
            float t = 0f;
            for (int k = 0; k < at.Length; k++)
            {
                yield return new WaitForSeconds(at[k] - t); t = at[k];
                Shoot(cam, Path.Combine(dir, $"{i:00}_{k}.png"));
            }
        }
        Object.Destroy(range.gameObject);
    }
}
