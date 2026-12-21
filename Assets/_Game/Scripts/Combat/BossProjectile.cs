using UnityEngine;

public class BossProjectile : MonoBehaviour
{
    Vector3 _dir;
    float   _speed;
    int     _damage;
    ISkillTarget _attacker;
    HitEffect    _effects;
    HitGroup     _group;
    TrajectoryKind _kind;
    Vector3 _origin;
    float   _range, _bendSign;
    float   _lifetime;
    float   _elapsed;

    public static BossProjectile Spawn(Vector3 pos, Vector3 dir,
                                       float speed, int damage, float lifetime,
                                       ISkillTarget attacker = null, HitEffect effects = HitEffect.None, float radius = 0.35f,
                                       TrajectoryKind kind = TrajectoryKind.Straight, float bendSign = 1f, HitGroup group = null)
    {
        var go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        go.name = "BossProjectile";
        go.transform.position   = pos;
        go.transform.localScale = Vector3.one * (radius * 2f);

        var col = go.GetComponent<SphereCollider>();
        col.isTrigger = true;

        var mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
        mat.color = new Color(1f, 0.85f, 0.1f);
        go.GetComponent<Renderer>().material = mat;

        var p = go.AddComponent<BossProjectile>();
        p._dir      = dir.normalized;
        p._speed    = speed;
        p._damage   = damage;
        p._attacker = attacker;
        p._effects  = effects;
        p._group    = group;
        p._kind     = kind;
        p._origin   = pos;
        p._range    = speed * lifetime;   // 직선 사거리(타원은 lifetime을 2배로 넘기지 않는다)
        p._bendSign = bendSign;
        if (kind == TrajectoryKind.Ellipse) p._lifetime = lifetime * 2f;
        p._lifetime = lifetime;
        return p;
    }

    void Update()
    {
        _elapsed += Time.deltaTime;
        transform.position = _origin + Trajectory.Offset(_kind, _dir, _speed, _range, _elapsed, _bendSign);
        if (_elapsed >= _lifetime)
            Destroy(gameObject);
    }

    void OnTriggerEnter(Collider other)
    {
        if (!other.CompareTag("Player")) return;
        var active = PlayerRuntime.Active;
        if (active != null && !active.IsDowned && (_damage > 0 || _effects != HitEffect.None) && (_group == null || _group.TryHit(Time.time)))
        {
            if (_damage > 0) active.TakeHit(_damage, _attacker);
            HitEffects.Apply(_effects, active, other.transform, transform.position, 0f, _attacker, _damage);
        }
        Destroy(gameObject);
    }
}
