using UnityEngine;

/// <summary>
/// 박스 몸 대신 사람형 3D 모델(VRM 등)을 보여 준다.
/// Resources/Models/&lt;캐릭터 id&gt; 를 먼저 찾고, 없으면 Models/default, 그것도 없으면 박스 몸 그대로.
/// 동작은 BoxCharacterBuilder의 걷기·점프·스킬 자세를 모델 뼈에 옮겨 쓴다.
/// </summary>
[DefaultExecutionOrder(100)]   // BoxCharacterBuilder가 자세를 정한 뒤에 따라 한다
[RequireComponent(typeof(BoxCharacterBuilder))]
public class CharacterModelView : MonoBehaviour
{
    public const string Folder = "Models/";
    public const string DefaultName = "default";
    /// <summary>T자 자세의 팔을 몸 옆으로 내리는 각도(90이면 완전히 수직).</summary>
    public const float ArmDownDeg = 80f;

    static readonly HumanBodyBones[] Bones =
    {
        HumanBodyBones.LeftUpperLeg, HumanBodyBones.LeftLowerLeg, HumanBodyBones.RightUpperLeg, HumanBodyBones.RightLowerLeg,
        HumanBodyBones.LeftUpperArm, HumanBodyBones.LeftLowerArm, HumanBodyBones.RightUpperArm, HumanBodyBones.RightLowerArm,
    };

    BoxCharacterBuilder _box;
    GameObject _model, _source;
    Transform[] _bones;
    Quaternion[] _rest;   // 모델 루트 기준 처음(T자) 회전

    public GameObject Model => _model;

    void Awake() => _box = GetComponent<BoxCharacterBuilder>();

    /// <summary>캐릭터 id에 맞는 모델로 바꾼다. 모델이 없으면 박스 몸을 보인다.</summary>
    public void Show(string characterId)
    {
        var source = Resources.Load<GameObject>(Folder + characterId) ?? Resources.Load<GameObject>(Folder + DefaultName);
        Use(source);
    }

    /// <summary>지정한 원본을 복제해 쓴다(null이면 박스 몸).</summary>
    public void Use(GameObject source)
    {
        if (_box == null) _box = GetComponent<BoxCharacterBuilder>();
        if (source == _source && (_model != null || source == null)) return;
        if (_model != null) Destroy(_model);
        _model = null; _source = source; _bones = null;

        if (source != null)
        {
            _model = Instantiate(source, _box.Root);
            _model.transform.localPosition = Vector3.zero;
            _model.transform.localRotation = Quaternion.identity;

            var animator = _model.GetComponent<Animator>();
            if (animator != null && animator.isHuman)
            {
                _bones = new Transform[Bones.Length];
                _rest = new Quaternion[Bones.Length];
                var inverse = Quaternion.Inverse(_model.transform.rotation);
                for (int i = 0; i < Bones.Length; i++)
                {
                    _bones[i] = animator.GetBoneTransform(Bones[i]);
                    if (_bones[i] != null) _rest[i] = inverse * _bones[i].rotation;
                }
            }
            else Debug.LogWarning($"[CharacterModelView] '{source.name}'은 사람형(Humanoid) 모델이 아니라 동작 없이 표시합니다.");
        }
        _box.SetBoxVisible(_model == null);
    }

    void LateUpdate()
    {
        if (_model == null || _bones == null) return;
        _box.ReadPose(out var hipL, out var kneeL, out var hipR, out var kneeR,
                      out var shoulderL, out var elbowL, out var shoulderR, out var elbowR);
        // 왼팔은 -X, 오른팔은 +X 방향으로 뻗어 있다
        var downL = Quaternion.Euler(0f, 0f, ArmDownDeg);
        var downR = Quaternion.Euler(0f, 0f, -ArmDownDeg);
        var root = _model.transform.rotation;
        // 부모 뼈부터 차례로(Bones 순서가 부모→자식)
        Set(0, root * hipL); Set(1, root * kneeL); Set(2, root * hipR); Set(3, root * kneeR);
        Set(4, root * shoulderL * downL); Set(5, root * elbowL * downL);
        Set(6, root * shoulderR * downR); Set(7, root * elbowR * downR);
    }

    void Set(int i, Quaternion turn)
    {
        if (_bones[i] != null) _bones[i].rotation = turn * _rest[i];
    }
}
