using System.Collections;
using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 적의 공격 실행기 (설계도 24 §3-7, §3-9): order 순서로 돌아가며 예고→판정→쉬기를 반복한다.
/// 붙어 있으면 Enemy의 기본 접촉 공격은 쓰지 않는다.
/// </summary>
[RequireComponent(typeof(Enemy))]
public class EnemyAttackRunner : MonoBehaviour
{
    public List<EnemyAttackDef> Attacks = new();
    /// <summary>레벨 스케일(21번) 등으로 곱하는 피해 배율. 임포터가 채운다.</summary>
    public float DamageScale = 1f;
    /// <summary>하수인 스케일 기준 레벨.</summary>
    public int BaseLevel = 1;
    /// <summary>자기 자신을 부르는 재귀 소환의 단계(0 = 처음 배치된 적). MaxSummonDepth에서 더는 부르지 않는다.</summary>
    public int SummonDepth;
    public const int MaxSummonDepth = 3;
    /// <summary>분열로 태어난 개체는 다시 분열하지 않는다.</summary>
    public bool NoSplit;
    public const float ExplodeRadius = 2f, HealFraction = 0.2f, StealthSeconds = 3f;
    public const int SummonPerCast = 2;
    public const int SummonMax = 4;

    Enemy _enemy;
    int   _next;
    float _rest;
    bool  _busy;
    readonly List<Enemy> _minions = new();
    readonly Dictionary<EnemyAttackDef, int> _casts = new();
    int _bonusShots;                  // Gather로 모은 탄
    public const int MaxBonusShots = 3;
    public const float LandingGap = 0.9f;
    public const float PartnerRange = 10f, MergeRange = 1.5f, CounterRecoil = 1f;
    HitGroup _group;                  // 협공 중 둘이 공유하는 피해 묶음
    bool _merged;
    /// <summary>협력 패턴(짝이 있어야 하는 것).</summary>
    public static readonly string[] CoopPatterns = { "Merge", "Exchange", "Linked", "Flank" };

    public bool HasAttacks => Attacks != null && Attacks.Count > 0;

    void Awake()
    {
        _enemy = GetComponent<Enemy>();
        _enemy.Died += OnDied;
        _enemy.Damaged += OnDamaged;
    }

    /// <summary>CounterHit: 맞으면 반대로 튕겨 나간 뒤 곧바로 되받아친다.</summary>
    void OnDamaged()
    {
        if (_busy || _rest <= 0f || !Attacks.Exists(a => a.Pattern == "CounterHit")) return;
        var player = GameObject.FindWithTag("Player");
        if (player == null) return;
        Vector3 away = transform.position - player.transform.position; away.y = 0f;
        if (away.sqrMagnitude > 1e-4f) transform.position += away.normalized * CounterRecoil;
        _rest = 0f;
    }

    /// <summary>같은 종류의 가장 가까운 살아 있는 짝(PartnerRange 안).</summary>
    public EnemyAttackRunner FindPartner()
    {
        EnemyAttackRunner best = null; float bd = PartnerRange;
        foreach (var e in Enemy.All)
        {
            if (e == null || e == _enemy || e.CatalogId != _enemy.CatalogId || e.Unit == null || e.Unit.IsDead) continue;
            float d = Vector3.Distance(transform.position, e.transform.position);
            if (d <= bd && e.TryGetComponent(out EnemyAttackRunner r)) { best = r; bd = d; }
        }
        return best;
    }

    /// <summary>합체: 가까운 같은 종류를 흡수(한 번만).</summary>
    void TryMerge()
    {
        if (_merged || !Attacks.Exists(a => a.Pattern == "Merge")) return;
        var partner = FindPartner();
        if (partner == null || partner._merged || Vector3.Distance(transform.position, partner.transform.position) > MergeRange) return;
        _merged = partner._merged = true;
        _enemy.Absorb(partner._enemy);
    }

    /// <summary>짝의 협공 요청: 바쁘지 않으면 같은 공격을 한 번 함께 한다.</summary>
    public bool Assist(EnemyAttackDef a, Transform player, HitGroup group)
    {
        if (_busy || _enemy.Status.IsStunned) return false;
        StartCoroutine(AssistRun(a, player, group));
        return true;
    }

    IEnumerator AssistRun(EnemyAttackDef a, Transform player, HitGroup group)
    {
        _busy = true; _group = group;
        yield return RunOnce(a, player, 0, 1f, 1f);
        _group = null; _busy = false; _rest = a.CooldownSec;
    }

    /// <summary>협력 공격의 준비: 자리 바꾸기·협공 위치 잡기·짝 부르기.</summary>
    void Cooperate(EnemyAttackDef a, Transform player)
    {
        if (a.Pattern != "Exchange" && a.Pattern != "Linked" && a.Pattern != "Flank") return;
        var partner = FindPartner();
        if (partner == null) return;                       // 짝이 없으면 혼자 공격
        if (a.Pattern == "Exchange")
        {
            var mine = transform.position;
            transform.position = partner.transform.position;
            partner.transform.position = mine;
        }
        else if (a.Pattern == "Flank")                     // 짝은 플레이어 건너편으로
        {
            Vector3 opposite = player.position * 2f - transform.position;
            partner.transform.position = new Vector3(opposite.x, partner.transform.position.y, opposite.z);
        }
        var shared = new HitGroup();
        if (partner.Assist(a, player, shared)) _group = shared;
    }

    /// <summary>사망 시 효과: Split(절반 체력 2마리) / Explode(자리에서 원형 폭발).</summary>
    void OnDied()
    {
        foreach (var a in Attacks)
        {
            if (a.Has("Explode"))
            {
                Vector3 at = transform.position; at.y = 0f;
                Telegraph.Spawn(new TelegraphSpec(TelegraphShape.Circle) { Origin = at, Radius = ExplodeRadius, WarnTime = 1f,
                    Damage = Mathf.Max(1, Mathf.RoundToInt(a.Damage * DamageScale)), Effects = a.Effects });
                break;
            }
        }
        if (NoSplit || EnemyCatalog.Get(_enemy.CatalogId) == null || !Attacks.Exists(a => a.Has("Split"))) return;
        for (int i = -1; i <= 1; i += 2)
        {
            var child = EnemyFactory.Spawn(_enemy.CatalogId, transform.position + Vector3.right * i, BaseLevel, 0.5f);
            child.NoRespawn = true;
            var r = child.GetComponent<EnemyAttackRunner>();
            if (r != null) r.NoSplit = true;
        }
    }

    void Start()
    {
        if (!HasAttacks) return;
        Attacks.Sort((a, b) => a.Order.CompareTo(b.Order));
        float pref = float.MaxValue;
        foreach (var a in Attacks) if (a.Form != AttackForm.Summon && a.Form != AttackForm.SelfBuff) pref = Mathf.Min(pref, a.PreferredRange);
        if (pref < float.MaxValue) _enemy.SetAttackRange(pref);
    }

    void Update()
    {
        if (!HasAttacks || _enemy == null || _enemy.Unit == null || _enemy.Unit.IsDead) return;
        TryMerge();
        if (_busy) return;
        if (_enemy.Status.IsStunned) return;
        if (_rest > 0f) { _rest -= Time.deltaTime; return; }
        var player = GameObject.FindWithTag("Player");
        if (player == null) return;
        var def = Attacks[_next % Attacks.Count];
        float dist = Vector3.Distance(transform.position, player.transform.position);
        if (dist > def.TriggerRange) return;
        StartCoroutine(Run(def, player.transform));
    }

    int Scaled(float damage) => Mathf.Max(1, Mathf.RoundToInt(damage * DamageScale * _enemy.Status.Mult(StatKind.SkillPower)));

    IEnumerator Run(EnemyAttackDef a, Transform player)
    {
        _busy = true;
        _casts.TryGetValue(a, out int cast);
        _casts[a] = cast + 1;
        var p = (a.Pattern ?? "").Split(':');
        float num1 = p.Length > 1 && float.TryParse(p[1], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float n1) ? n1 : 0f;

        int times = 1;
        if (p[0] == "Repeat" || p[0] == "Halving") times = Mathf.Max(2, (int)num1);
        else if (p[0] == "Echo" && num1 > 0f && (cast + 1) % (int)num1 == 0) times = 2;   // n번째마다 한 번 더
        if (p[0] == "Gather") _bonusShots = Mathf.Min(MaxBonusShots, _bonusShots + 1);

        Cooperate(a, player);
        float warnScale = 1f;
        float lengthen = p[0] == "Lengthen" ? Mathf.Min(3f, 1f + 0.5f * cast) : 1f;   // 쓸 때마다 길어짐(최대 3배)
        for (int i = 0; i < times; i++)
        {
            yield return RunOnce(a, player, cast, warnScale, lengthen);
            if (player == null) break;
            if (p[0] == "Halving") warnScale *= 0.5f;
        }

        _group = null;
        _next++;
        _rest = a.CooldownSec;
        _busy = false;
    }

    IEnumerator RunPattern(EnemyAttackDef a, PatternContext ctx, ISkillTarget attacker)
    {
        var steps = AttackPattern.Build(a.Pattern, ctx);
        steps.Sort((x, y) => x.Delay.CompareTo(y.Delay));
        bool shots = steps.Exists(s => s.IsShot);
        if (shots) Telegraph.SpawnLine(ctx.Origin, ctx.Dir, 1.5f, ctx.Warn, 0, attacker);   // 발사 방향 예고
        var group = new HitGroup();
        float speed = a.Speed > 0f ? a.Speed : 7f, range = a.Length > 0f ? a.Length : 10f;
        float time = 0f, end = 0f;
        foreach (var s in steps)
        {
            if (s.Delay > time) { yield return new WaitForSeconds(s.Delay - time); time = s.Delay; }
            if (s.IsShot)
                BossProjectile.Spawn(s.From + Vector3.up, s.Dir, speed, s.Harmless ? 0 : ctx.Damage, range * s.RangeScale / speed, attacker,
                                     s.Harmless ? HitEffect.None : a.Effects, (a.Radius > 0f ? a.Radius : 0.35f) * s.SizeScale,
                                     a.Trajectory, Random.value < 0.5f ? -1f : 1f, group);
            else
            {
                var spec = s.Spec; spec.Attacker = attacker;
                Telegraph.Spawn(spec);
                end = Mathf.Max(end, s.Delay + spec.WarnTime);
            }
        }
        if (end > time) yield return new WaitForSeconds(end - time + 0.05f);
    }

    IEnumerator RunOnce(EnemyAttackDef a, Transform player, int cast, float warnScale, float lengthen)
    {
        Vector3 pos = transform.position; pos.y = 0f;
        Vector3 dir = player.position - transform.position; dir.y = 0f;
        dir = dir.sqrMagnitude > 1e-6f ? dir.normalized : transform.forward;
        bool perSecond = a.DamageType == "PerSecond";
        int dmg = a.Damage > 0 ? Scaled(a.Damage) : 0;
        int hits = Mathf.Max(1, a.Hits);
        var fx = a.Effects;
        float warn = Mathf.Max(0.1f, (Mathf.Max(0.1f, a.WarnSec) + (a.Has("Delayed") ? EnemyAttackDef.DelayedExtraWarn : 0f)) * warnScale);
        bool grow = a.Has("Grow"), randomPos = a.Has("RandomPos");
        var path = a.Trajectory;

        if (a.Has("Teleport"))   // 플레이어 뒤로 순간이동한 뒤 공격
        {
            Vector3 behind = player.position + dir * 1.5f;
            transform.position = new Vector3(behind.x, transform.position.y, behind.z);
            pos = behind; pos.y = 0f; dir = -dir;
        }
        // 지정 위치형 공격의 목표(RandomPos면 플레이어 주변 무작위)
        Vector3 aimPoint = player.position; aimPoint.y = 0f;
        if (randomPos) aimPoint += ForcedMove.RandomOffset(4f, () => Random.value);

        string name = AttackPattern.NameOf(a.Pattern);
        if (System.Array.IndexOf(AttackPattern.ShapePatterns, name) >= 0 || System.Array.IndexOf(AttackPattern.ShotPatterns, name) >= 0)
        {
            var ctx = new PatternContext { Origin = pos, Target = aimPoint, Dir = dir, Attack = a, Damage = dmg, Warn = warn,
                                           Cast = cast, BonusShots = _bonusShots, Roll = () => Random.value };
            if (System.Array.IndexOf(AttackPattern.ShotPatterns, name) >= 0) _bonusShots = 0;
            yield return RunPattern(a, ctx, _enemy);
            yield break;
        }
        if (a.Form == AttackForm.Projectile) { hits += _bonusShots; _bonusShots = 0; }

        switch (a.Form)
        {
            case AttackForm.Strike:
                Telegraph.Spawn(new TelegraphSpec(TelegraphShape.Sector) { Origin = pos, Direction = dir, Radius = a.TriggerRange * lengthen, Angle = a.Angle > 0f ? a.Angle : 90f,
                    WarnTime = warn, Damage = dmg, Hits = hits, Effects = fx, Grow = grow, Group = _group, Attacker = _enemy });
                yield return new WaitForSeconds(warn + 0.05f);
                break;

            case AttackForm.Charge:
            {
                float len = a.TriggerRange;
                Telegraph.Spawn(new TelegraphSpec(TelegraphShape.Line) { Origin = pos, Direction = dir, Length = len, Width = a.Width > 0f ? a.Width : 1.2f,
                    WarnTime = warn, Damage = dmg, Hits = hits, Effects = fx, Grow = grow, Group = _group, Attacker = _enemy });
                yield return new WaitForSeconds(warn);
                Vector3 from = transform.position, to = from + dir * len;
                bool accel = path == TrajectoryKind.Accel;
                for (float t = 0f; t < 0.25f; t += Time.deltaTime)
                {
                    float k = t / 0.25f;
                    transform.position = Vector3.Lerp(from, to, accel ? k * k : k);
                    yield return null;
                }
                transform.position = to;
                break;
            }

            case AttackForm.Leap:
            {
                Vector3 target = aimPoint;
                Telegraph.Spawn(new TelegraphSpec(TelegraphShape.Circle) { Origin = target, Radius = a.Radius > 0f ? a.Radius : 1.2f,
                    WarnTime = warn, Damage = dmg, Hits = hits, Effects = fx, DisplaceDistance = 3f, Grow = grow, Attacker = _enemy });
                yield return new WaitForSeconds(warn);
                // 착지: 플레이어 위에 겹치지 않게 살짝 앞에 내려앉는다
                Vector3 landing = target;
                if (player != null)
                {
                    Vector3 gap = target - player.position; gap.y = 0f;
                    if (gap.magnitude < LandingGap) landing = new Vector3(player.position.x, 0f, player.position.z) - dir * LandingGap;
                }
                transform.position = new Vector3(landing.x, transform.position.y, landing.z);
                break;
            }

            case AttackForm.Projectile:
            {
                Telegraph.SpawnLine(pos, dir, 1.5f, warn, 0, _enemy);   // 발사 방향 예고(피해 없음)
                yield return new WaitForSeconds(warn);
                int each = Mathf.Max(1, dmg / hits);
                for (int i = 0; i < hits; i++)
                {
                    Vector3 muzzle = transform.position + Vector3.up;
                    if (randomPos) muzzle = new Vector3(player.position.x, muzzle.y, player.position.z) + ForcedMove.RandomOffset(5f, () => Random.value);
                    Vector3 aim = player.position - muzzle; aim.y = 0f;
                    aim = aim.sqrMagnitude > 1e-6f ? aim.normalized : dir;
                    float spd = a.Speed > 0f ? a.Speed : 7f, range = a.Length > 0f ? a.Length : 10f;
                    BossProjectile.Spawn(muzzle, aim, spd, each, range / spd, _enemy, fx, a.Radius > 0f ? a.Radius : 0.35f,
                                         path, Random.value < 0.5f ? -1f : 1f);
                    yield return new WaitForSeconds(0.2f);
                }
                break;
            }

            case AttackForm.Line:
                Telegraph.Spawn(new TelegraphSpec(TelegraphShape.Line) { Origin = pos, Direction = dir, Length = a.TriggerRange, Width = a.Width > 0f ? a.Width : 0.8f,
                    WarnTime = warn, Damage = dmg, Hits = hits, Effects = fx, Grow = grow, Attacker = _enemy });
                yield return new WaitForSeconds(warn + 0.05f);
                break;

            case AttackForm.Burst:
                Telegraph.Spawn(new TelegraphSpec(TelegraphShape.Circle) { Origin = randomPos ? aimPoint : pos, Radius = a.Radius > 0f ? a.Radius : 1.2f,
                    WarnTime = warn, Damage = dmg, Hits = hits, Effects = fx, DisplaceDistance = 3f, Grow = grow, Attacker = _enemy });
                yield return new WaitForSeconds(warn + 0.05f);
                break;

            case AttackForm.Zone:
            {
                bool orbit = path == TrajectoryKind.Spiral;
                Telegraph.Spawn(new TelegraphSpec(TelegraphShape.Circle) { Origin = aimPoint, Radius = a.Radius > 0f ? a.Radius : 1.2f,
                    Grow = grow, OrbitRadius = orbit ? 3f : 0f,
                    WarnTime = warn, Damage = dmg, ZoneDuration = a.Duration > 0f ? a.Duration : EnemyAttackDef.ZoneDefaultDuration,
                    Effects = fx, DisplaceDistance = 1f, Attacker = _enemy });
                yield return new WaitForSeconds(warn + 0.05f);   // 장판은 남지만 시전자는 다음 행동 가능
                break;
            }

            case AttackForm.Summon:
                yield return new WaitForSeconds(warn);
                Summon(a);
                break;

            case AttackForm.SelfBuff:
                yield return new WaitForSeconds(warn);
                SelfBuff(a);
                break;
        }
    }

    void Summon(EnemyAttackDef a)
    {
        bool recursive = !string.IsNullOrEmpty(a.Minion) && a.Minion == _enemy.CatalogId;
        if (recursive && SummonDepth >= MaxSummonDepth) return;
        _minions.RemoveAll(m => m == null || m.Unit != null && m.Unit.IsDead);
        int room = (recursive ? 1 : SummonMax) - _minions.Count;   // 재귀 소환은 1마리씩(기하급수 방지)
        for (int i = 0; i < Mathf.Min(recursive ? 1 : SummonPerCast, room); i++)
        {
            float ang = (i + 1) * 120f * Mathf.Deg2Rad;
            var at = transform.position + new Vector3(Mathf.Sin(ang), 0f, Mathf.Cos(ang)) * 1.5f;
            Enemy m;
            if (!string.IsNullOrEmpty(a.Minion) && EnemyCatalog.Get(a.Minion) != null)
            {
                m = EnemyFactory.Spawn(a.Minion, at, BaseLevel);
                var mr = m.GetComponent<EnemyAttackRunner>();
                if (mr != null && recursive) mr.SummonDepth = SummonDepth + 1;
            }
            else
            {
                var go = new GameObject("Minion");
                go.transform.position = at;
                m = go.AddComponent<Enemy>();
                m.SetWeakness(_enemy.Weakness);
                var r = go.AddComponent<EnemyAttackRunner>();
                r.Attacks.Add(EnemyAttackDef.MinionStrike());
                r.DamageScale = DamageScale;
            }
            m.NoRespawn = true;   // Start 전에 표시: 리스폰 템플릿에 남지 않는다
            _minions.Add(m);
        }
    }

    IEnumerator Stealth(float seconds)
    {
        var renderers = GetComponentsInChildren<Renderer>();
        foreach (var r in renderers) if (r != null) r.enabled = false;
        yield return new WaitForSeconds(seconds);
        foreach (var r in renderers) if (r != null) r.enabled = true;
    }

    void SelfBuff(EnemyAttackDef a)
    {
        float dur = a.Duration > 0f ? a.Duration : EnemyAttackDef.BuffDefaultDuration;
        bool def = a.Has("DefUp"), spd = a.Has("SpeedUp");
        bool heal = a.Has("Heal"), stealth = a.Has("Stealth");
        if (heal) _enemy.Heal(Mathf.RoundToInt(_enemy.Unit.MaxHp * HealFraction));
        if (stealth) StartCoroutine(Stealth(a.Duration > 0f ? a.Duration : StealthSeconds));
        if (!def && !spd && !heal && !stealth) def = spd = true;   // 종류 미지정이면 둘 다(방어·속도 +30%)
        if (def) _enemy.ApplyStatus(new StatusEffect { Id = "self_defup", Kind = StatusKind.StatMod, Stat = StatKind.Def, Value = 1.3f, Duration = dur });
        if (spd) _enemy.ApplyStatus(new StatusEffect { Id = "self_speedup", Kind = StatusKind.StatMod, Stat = StatKind.MoveSpeed, Value = 1.3f, Duration = dur });
    }
}
