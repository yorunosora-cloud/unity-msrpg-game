using System.Collections;
using System.Collections.Generic;
using UnityEngine;

/// <summary>예고 도형의 모양 (설계도 24 §3-7).</summary>
public enum TelegraphShape { Circle, Line, Sector }

/// <summary>적 공격이 맞았을 때 붙는 부가 효과 (설계도 24 §3-8). 조합 가능.</summary>
[System.Flags]
public enum HitEffect { None = 0, Slow = 1, Root = 2, Stun = 4, Reverse = 8, Blind = 16, Pull = 32, Push = 64,
                         SkillLock = 128, StealBuff = 256, Linger = 512, SendAway = 1024 }

/// <summary>예고 도형 1개의 정의. 판정 기하는 순수 계산이라 테스트할 수 있다(XZ 평면).</summary>
public struct TelegraphSpec
{
    public TelegraphShape Shape;
    public Vector3 Origin;          // Circle: 중심 / Line·Sector: 시작점
    public Vector3 Direction;       // Line·Sector: 바라보는 방향
    public float   Radius;          // Circle·Sector 반경
    public float   Length;          // Line 길이
    public float   Width;           // Line 폭(생성자 기본 0.8)
    public float   Angle;           // Sector 전체 각도(도, 생성자 기본 90)
    public float   WarnTime;
    public int     Hits;            // 2 이상이면 Damage를 타수로 나눠 0.15초 간격으로 준다
    public int     Damage;          // 일반: 1회 피해 / 지속 장판: 초당 피해
    public float   ZoneDuration;    // >0이면 판정 후 이 시간 동안 바닥에 남아 0.5초마다 피해
    public HitEffect Effects;
    public float   DisplaceDistance;   // Pull/Push 거리(0이면 3)
    public ISkillTarget Attacker;
    public float   InnerRadius;     // Circle: 이 안쪽은 안전(고리)
    public bool    RequireSecond;   // Circle: Second 원과 겹친 부분만
    public Vector3 Second;
    public bool    Moves;           // 예고 절반에 MoveTo로 자리를 옮긴다
    public Vector3 MoveTo;
    public HitGroup Group;          // 같은 시전의 다른 조각과 피해를 공유
    public bool    Grow;            // 예고 동안 커짐 / 지속 장판은 시간이 지나며 반경 GrowMax배
    public float   OrbitRadius;     // >0이면 지속 장판이 처음 위치 둘레를 돌며 조여든다

    public TelegraphSpec(TelegraphShape shape) : this()
    {
        Shape = shape; Width = 0.8f; Angle = 90f;
    }

    /// <summary>점 p(수평)가 이 도형 안인가. margin은 피격자 몸 크기 보정.</summary>
    public bool Contains(Vector3 p, float margin = 0f)
    {
        Vector3 d = p - Origin; d.y = 0f;
        Vector3 fwd = Direction; fwd.y = 0f;
        switch (Shape)
        {
            case TelegraphShape.Circle:
            {
                if (d.magnitude > Radius + margin) return false;
                if (InnerRadius > 0f && d.magnitude < InnerRadius - margin) return false;
                if (!RequireSecond) return true;
                Vector3 d2 = p - Second; d2.y = 0f;
                return d2.magnitude <= Radius + margin;
            }
            case TelegraphShape.Line:
            {
                if (fwd.sqrMagnitude < 1e-6f) return false;
                fwd.Normalize();
                float along = Vector3.Dot(d, fwd);
                float side  = Mathf.Abs(Vector3.Dot(d, new Vector3(fwd.z, 0f, -fwd.x)));
                return along >= -margin && along <= Length + margin && side <= Width * 0.5f + margin;
            }
            default: // Sector
            {
                float dist = d.magnitude;
                if (dist > Radius + margin) return false;
                if (dist < margin || fwd.sqrMagnitude < 1e-6f) return true;   // 가까우면 각도 무시
                return Vector3.Angle(fwd, d) <= Angle * 0.5f;
            }
        }
    }
}

/// <summary>적 공격의 부가 효과를 플레이어에게 적용한다.</summary>
public static class HitEffects
{
    public const float SkillLockSeconds = 6f, LingerSeconds = 4f, LingerDamageRatio = 0.5f, SendAwayDistance = 6f;

    public static void Apply(HitEffect fx, CombatCharacter target, Transform tf, Vector3 origin, float distance,
                             ISkillTarget attacker = null, int damage = 0)
    {
        if (fx == HitEffect.None || target == null) return;
        if ((fx & HitEffect.SkillLock) != 0) LockRandomSkill(target);
        if ((fx & HitEffect.StealBuff) != 0)
        {
            var stolen = target.Status.TakeBeneficial();
            if (stolen != null && attacker != null) { stolen.IsBeneficial = false; attacker.ApplyStatus(stolen); }   // 적에게서는 실시간으로 흐른다
        }
        if ((fx & HitEffect.Linger) != 0)   // 장판을 벗어나도 남는 지속 피해
            target.Status.Apply(new StatusEffect { Id = "enemy_linger", Kind = StatusKind.Dot, Value = Mathf.Max(1f, damage * LingerDamageRatio), Duration = LingerSeconds }, true);
        if ((fx & HitEffect.SendAway) != 0 && tf != null)
        {
            Vector3 away = tf.position - origin; away.y = 0f;
            Vector3 d = away.sqrMagnitude > 1e-4f ? away.normalized : Vector3.back;
            ForcedMove.Teleport(tf, tf.position + d * SendAwayDistance);
        }
        if ((fx & HitEffect.Slow)    != 0) Give(target, StatusKind.StatMod, StatKind.MoveSpeed, 0.7f, 2f);
        if ((fx & HitEffect.Root)    != 0) Give(target, StatusKind.Root,    StatKind.Atk, 0f, 1f);
        if ((fx & HitEffect.Stun)    != 0) Give(target, StatusKind.Stun,    StatKind.Atk, 0f, 1f);
        if ((fx & HitEffect.Reverse) != 0) Give(target, StatusKind.Reverse, StatKind.Atk, 0f, 2f);
        if ((fx & HitEffect.Blind)   != 0) Give(target, StatusKind.Blind,   StatKind.Atk, 0f, 2f);
        if (tf != null && (fx & (HitEffect.Pull | HitEffect.Push)) != 0)
        {
            Vector3 toOrigin = origin - tf.position; toOrigin.y = 0f;
            float d = toOrigin.magnitude;
            if (d > 0.001f)
            {
                float dist = distance > 0f ? distance : 3f;
                bool pull = (fx & HitEffect.Pull) != 0;
                ForcedMove.Move(tf, (toOrigin / d) * (pull ? Mathf.Min(dist, d) : -dist), 0.15f);
            }
        }
    }

    /// <summary>기본기(0번)를 뺀 해금 스킬 하나를 잠근다.</summary>
    static void LockRandomSkill(CombatCharacter t)
    {
        var open = new List<int>();
        for (int i = 1; t.SkillAt(i) != null; i++) if (t.IsUnlocked(i) && !t.Status.IsSkillLocked(i)) open.Add(i);
        if (open.Count == 0) return;
        int pick = open[Random.Range(0, open.Count)];
        t.Status.Apply(new StatusEffect { Id = "enemy_lock_" + pick, Kind = StatusKind.SkillLock, Value = pick, Duration = SkillLockSeconds }, true);
    }

    static void Give(CombatCharacter t, StatusKind kind, StatKind stat, float value, float duration)
    {
        t.Status.Apply(new StatusEffect
        {
            Id = "enemy_" + kind + (kind == StatusKind.StatMod ? "_" + stat : ""),
            Kind = kind, Stat = stat, Value = value, Duration = duration, IsBeneficial = false,
        }, true);
    }
}

public class Telegraph : MonoBehaviour
{
    public static readonly List<Telegraph> All = new();

    const float PlayerMargin = 0.3f;     // 플레이어 몸 반경 보정
    const float ZoneTickSeconds = 0.5f;

    TelegraphSpec _spec;
    Renderer _rend;
    // 재질이 불투명이라 알파 대신 색으로 구분한다
    static readonly Color BaseColor    = new(0.75f, 0.22f, 0.15f);   // 예고
    static readonly Color FlashColor   = new(1f, 0.75f, 0.1f);       // 곧 터짐
    static readonly Color ZoneColor    = new(0.55f, 0.12f, 0.45f);   // 남아 있는 장판
    static readonly Color PreviewColor = new(0.62f, 0.62f, 0.45f);   // 피해 없는 순서·방향 안내

    bool IsPreview => _spec.Damage <= 0 && _spec.Effects == HitEffect.None;

    void OnEnable()  => All.Add(this);
    void OnDisable() => All.Remove(this);

    // ── 기존 호출 호환 ────────────────────────────────────────────────────
    public static Telegraph SpawnLine(Vector3 origin, Vector3 direction, float length,
                                      float warnTime, int damage, ISkillTarget attacker = null)
        => Spawn(new TelegraphSpec(TelegraphShape.Line)
           { Origin = origin, Direction = direction, Length = length, WarnTime = warnTime, Damage = damage, Attacker = attacker });

    public static Telegraph SpawnCircle(Vector3 center, float radius, float warnTime, int damage,
                                        ISkillTarget attacker = null)
        => Spawn(new TelegraphSpec(TelegraphShape.Circle)
           { Origin = center, Radius = radius, WarnTime = warnTime, Damage = damage, Attacker = attacker });

    public static Telegraph SpawnSector(Vector3 origin, Vector3 direction, float radius, float angle,
                                        float warnTime, int damage, ISkillTarget attacker = null)
        => Spawn(new TelegraphSpec(TelegraphShape.Sector)
           { Origin = origin, Direction = direction, Radius = radius, Angle = angle, WarnTime = warnTime, Damage = damage, Attacker = attacker });

    public static Telegraph Spawn(TelegraphSpec spec)
    {
        GameObject go;
        switch (spec.Shape)
        {
            case TelegraphShape.Line:
                go = GameObject.CreatePrimitive(PrimitiveType.Cube);
                go.transform.position   = spec.Origin + spec.Direction.normalized * (spec.Length * 0.5f);
                go.transform.rotation   = Quaternion.LookRotation(spec.Direction);
                go.transform.localScale = new Vector3(spec.Width, 0.08f, spec.Length);
                break;
            case TelegraphShape.Sector:
                go = new GameObject();
                go.AddComponent<MeshFilter>().sharedMesh = BuildSectorMesh(spec.Radius, spec.Angle);
                go.AddComponent<MeshRenderer>();
                go.transform.position = spec.Origin;
                go.transform.rotation = spec.Direction.sqrMagnitude > 1e-6f
                                      ? Quaternion.LookRotation(new Vector3(spec.Direction.x, 0f, spec.Direction.z)) : Quaternion.identity;
                break;
            case TelegraphShape.Circle when spec.InnerRadius > 0f:
                go = new GameObject();
                go.AddComponent<MeshFilter>().sharedMesh = BuildRingMesh(spec.InnerRadius, spec.Radius);
                go.AddComponent<MeshRenderer>();
                go.transform.position = spec.Origin;
                break;
            default:
                go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                go.transform.position   = spec.Origin;
                go.transform.localScale = new Vector3(spec.Radius * 2f, 0.04f, spec.Radius * 2f);
                break;
        }
        go.name = "Telegraph_" + spec.Shape;
        var col = go.GetComponent<Collider>();
        if (col != null) Object.Destroy(col);

        var t = go.AddComponent<Telegraph>();
        t._spec = spec;
        t.SetupMaterial();
        t.StartCoroutine(t.Run());
        if (spec.RequireSecond)   // 두 번째 원(겉모양만)
            SpawnCircle(spec.Second, spec.Radius, spec.WarnTime, 0);
        return t;
    }

    public static Mesh BuildRingMesh(float inner, float outer, int segments = 32)
    {
        var verts = new Vector3[(segments + 1) * 2];
        var tris  = new int[segments * 6];
        for (int i = 0; i <= segments; i++)
        {
            float a = 2f * Mathf.PI * i / segments;
            var u = new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a));
            verts[i * 2] = u * inner; verts[i * 2 + 1] = u * outer;
        }
        for (int i = 0; i < segments; i++)
        {
            int v = i * 2, k = i * 6;
            tris[k] = v; tris[k + 1] = v + 1; tris[k + 2] = v + 3;
            tris[k + 3] = v; tris[k + 4] = v + 3; tris[k + 5] = v + 2;
        }
        var m = new Mesh { name = "TelegraphRing" };
        m.vertices = verts; m.triangles = tris;
        m.RecalculateNormals(); m.RecalculateBounds();
        return m;
    }

    /// <summary>부채꼴 메쉬(위에서 볼 때 앞면). 정면 = +Z, 각도는 정면 기준 좌우로 angle/2.</summary>
    public static Mesh BuildSectorMesh(float radius, float angle, int segments = 24)
    {
        var verts = new Vector3[segments + 2];
        var tris  = new int[segments * 3];
        verts[0] = Vector3.zero;
        float half = angle * 0.5f * Mathf.Deg2Rad;
        for (int i = 0; i <= segments; i++)
        {
            float a = -half + (2f * half) * i / segments;
            verts[i + 1] = new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)) * radius;
        }
        for (int i = 0; i < segments; i++)
        {
            tris[i * 3] = 0; tris[i * 3 + 1] = i + 1; tris[i * 3 + 2] = i + 2;   // 시계 방향 = 위쪽 앞면
        }
        var m = new Mesh { name = "TelegraphSector" };
        m.vertices = verts; m.triangles = tris;
        m.RecalculateNormals(); m.RecalculateBounds();
        return m;
    }

    void SetupMaterial()
    {
        _rend = GetComponent<Renderer>();
        var mat = new Material(Shader.Find("Universal Render Pipeline/Lit")) { color = IsPreview ? PreviewColor : BaseColor };
        _rend.material = mat;
        // 안내는 실제 예고보다 살짝 아래에 깔아 겹쳐도 실제 색이 보이게 한다
        transform.position = new Vector3(transform.position.x, IsPreview ? 0.03f : 0.05f, transform.position.z);
    }

    public const float GrowMax = 1.8f;

    IEnumerator Run()
    {
        if (_spec.Moves)
        {
            yield return new WaitForSeconds(_spec.WarnTime * 0.5f);
            _spec.Origin = _spec.MoveTo;
            transform.position = new Vector3(_spec.MoveTo.x, 0.05f, _spec.MoveTo.z);
            yield return new WaitForSeconds(_spec.WarnTime * 0.3f);
        }
        else if (_spec.Grow && _spec.ZoneDuration <= 0f)
        {
            // 작게 시작해 예고 끝에 실제 크기가 된다(판정은 실제 크기)
            Vector3 full = transform.localScale;
            for (float t = 0f; t < _spec.WarnTime * 0.8f; t += Time.deltaTime)
            {
                transform.localScale = full * Mathf.Lerp(0.3f, 1f, t / (_spec.WarnTime * 0.8f));
                yield return null;
            }
            transform.localScale = full;
        }
        else yield return new WaitForSeconds(_spec.WarnTime * 0.8f);
        if (!IsPreview) _rend.material.color = FlashColor;
        yield return new WaitForSeconds(_spec.WarnTime * 0.2f);

        if (_spec.ZoneDuration <= 0f)
        {
            int n = Mathf.Max(1, _spec.Hits);
            for (int i = 0; i < n; i++)
            {
                Hit(Mathf.Max(0, _spec.Damage / n) + (i == n - 1 ? _spec.Damage % n : 0));
                if (i < n - 1) yield return new WaitForSeconds(0.15f);
            }
            Destroy(gameObject);
            yield break;
        }

        // 지속 장판: 바닥에 남아 0.5초마다 초당 피해의 절반을 준다
        _rend.material.color = ZoneColor;
        int tick = Mathf.Max(1, Mathf.RoundToInt(_spec.Damage * ZoneTickSeconds));
        float radius0 = _spec.Radius;
        Vector3 center0 = _spec.Origin, scale0 = transform.localScale;
        float elapsed = 0f, nextTick = ZoneTickSeconds;
        while (nextTick <= _spec.ZoneDuration + 1e-3f)
        {
            yield return null;
            elapsed += Time.deltaTime;
            float k = Mathf.Clamp01(elapsed / _spec.ZoneDuration);
            if (_spec.Grow)
            {
                float m = Mathf.Lerp(1f, GrowMax, k);
                _spec.Radius = radius0 * m;
                transform.localScale = new Vector3(scale0.x * m, scale0.y, scale0.z * m);
            }
            if (_spec.OrbitRadius > 0f)
            {
                float ang = elapsed * 2f;   // rad/s
                _spec.Origin = center0 + new Vector3(Mathf.Sin(ang), 0f, Mathf.Cos(ang)) * (_spec.OrbitRadius * (1f - k));
                transform.position = new Vector3(_spec.Origin.x, 0.05f, _spec.Origin.z);
            }
            while (elapsed >= nextTick && nextTick <= _spec.ZoneDuration + 1e-3f) { Hit(tick); nextTick += ZoneTickSeconds; }
        }
        Destroy(gameObject);
    }

    void Hit(int damage)
    {
        if (damage <= 0 && _spec.Effects == HitEffect.None) return;   // 피해도 효과도 없는 순수 예고
        var active = PlayerRuntime.Active;
        if (active == null || active.IsDowned) return;
        var player = GameObject.FindWithTag("Player");
        if (player == null || !_spec.Contains(player.transform.position, PlayerMargin)) return;
        if (_spec.Group != null && !_spec.Group.TryHit(Time.time)) return;

        if (damage > 0) active.TakeHit(damage, _spec.Attacker);
        HitEffects.Apply(_spec.Effects, active, player.transform, _spec.Origin, _spec.DisplaceDistance, _spec.Attacker, damage);
    }
}
