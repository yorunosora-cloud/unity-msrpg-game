using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

/// <summary>모델이 없으면 박스 몸, 있으면 모델을 보여 준다.</summary>
public class CharacterModelViewTests
{
    [UnityTest] public IEnumerator ModelReplacesBox_AndNullRestoresIt()
    {
        var player = new GameObject("Player");
        player.AddComponent<CharacterController>();
        var box = player.AddComponent<BoxCharacterBuilder>();
        var view = player.AddComponent<CharacterModelView>();
        yield return null;
        var torso = box.Root.Find("Torso").GetComponent<Renderer>();

        view.Show("no-such-character-and-no-default-test");
        bool hasDefault = Resources.Load<GameObject>("Models/default") != null;
        Assert.AreEqual(!hasDefault, torso.enabled);

        var source = new GameObject("FakeModel");
        view.Use(source);
        yield return null;
        Assert.IsNotNull(view.Model);
        Assert.IsFalse(torso.enabled);

        view.Use(null);
        yield return null;
        Assert.IsTrue(view.Model == null);
        Assert.IsTrue(torso.enabled);

        Object.Destroy(source);
        Object.Destroy(player);
    }
}
