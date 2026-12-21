using UnityEngine;

/// <summary>
/// 건물이 Bootstrap 영구 씬의 MetaPanelController를 이름으로 찾아 호출하게 한다.
/// 칸 씬 분할 이후 건물과 UI가 서로 다른 씬에 있어 직접 참조를 저장할 수 없기 때문에,
/// 씬 저장 시점의 영구 참조(MetaUISetup.WireBuilding의 옛 방식) 대신 런타임 조회를 쓴다.
/// MetaPanelController(Backend, 기본 어셈블리)를 참조해야 해서 Scripts/(MSRPG.asmdef)가 아닌
/// 이 폴더에 둔다 — Backend는 Scripts를 참조할 수 있지만 역방향은 안 된다.
/// </summary>
[RequireComponent(typeof(Interactable))]
public class BuildingAction : MonoBehaviour
{
    /// <summary>MetaPanelController의 메서드 이름 (예: "OpenLab", "OpenLibrary").</summary>
    public string action;

    void Awake()
    {
        GetComponent<Interactable>().onInteract.AddListener(HandleInteract);
    }

    void HandleInteract()
    {
        if (string.IsNullOrEmpty(action)) return;
        var controller = MetaPanelController.Instance;
        if (controller == null)
        {
            Debug.LogWarning($"[BuildingAction] MetaPanelController.Instance가 없습니다 ({name} → {action}).");
            return;
        }
        controller.SendMessage(action, SendMessageOptions.DontRequireReceiver);
    }
}
