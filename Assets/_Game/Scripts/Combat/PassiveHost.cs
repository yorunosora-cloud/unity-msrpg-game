using System;
using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 패시브의 월드 효과 실행기 (설계도 22 §4-7). Player GameObject에 부착(PlayerSkills가 자동 추가).
/// - 파티 전원의 PassiveFired를 받아 광역 피해·반사·넉백·마크·상태 효과·텔레포트를 실행
/// - 전투 활동(적중·피격)을 Party.Anchor에 기록(영벡터의 "전투 시작 위치")
/// - 활성 캐릭터의 적 오라(질량 정지 관성 등)를 반경 내 적에게 매 프레임 갱신
/// 패시브가 일으킨 피해는 OnHit/OnHitTaken을 다시 일으키지 않는다(HitPipeline을 거치지 않으므로 NotifyHits 대상이 아님).
/// </summary>
public class PassiveHost : MonoBehaviour
{
    const float AuraRefreshSeconds = 0.3f;

    Party _party;
    readonly List<(CombatCharacter m, Action<PassiveFire> fire, Action act)> _subs = new();
    readonly List<(CombatCharacter m, Action<int, float> rel)> _storeSubs = new();

    // ── 결합(완전비탄성충돌) ──

    sealed class BindState { public Enemy target; public Vector3 offset; public BindTracker timer = new(); public float pulseMult; public CombatCharacter caster; }
    readonly List<BindState> _binds = new();
    public int ActiveBinds => _binds.Count;

    public void BeginBind(Enemy target, float seconds, float pulseMult, float interval, CombatCharacter caster)
    {
        if (target == null || seconds <= 0f) return;
        _binds.RemoveAll(b => b.target == target);
        var d = target.transform.position - transform.position; d.y = 0f;
        var st = new BindState { target = target, offset = d, pulseMult = pulseMult, caster = caster };
        st.timer.Begin(seconds, interval > 0f ? interval : 0.5f);
        _binds.Add(st);
    }

    /// <summary>결합 진행: 대상이 시전자를 일정 간격으로 따라오고, 펄스마다 피해. Update가 호출한다(테스트는 직접).</summary>
    public void TickBinds(float dt)
    {
        for (int i = _binds.Count - 1; i >= 0; i--)
        {
            var b = _binds[i];
            if (b.target == null || ((IDamageable)b.target).IsDead || b.caster == null || b.caster.IsDowned) { _binds.RemoveAt(i); continue; }

            var p = transform.position + b.offset; p.y = b.target.transform.position.y;
            b.target.transform.position = p;

            int pulses = b.timer.Tick(dt);
            for (int k = 0; k < pulses; k++)
            {
                var hits = new List<HitInfo>();
                HitPipeline.Apply(b.target, Mathf.RoundToInt(b.caster.Atk * b.pulseMult), b.caster, 1f, 0f, transform.position,
                                  "bind", false, CombatCharacter.NewActionId(), hits);
            }
            if (b.timer.Done) _binds.RemoveAt(i);
        }
    }

    void Update()
    {
        TickBinds(Time.deltaTime);
        if (PlayerRuntime.Party != _party) Rebind(PlayerRuntime.Party);

        var active = PlayerRuntime.Active;
        if (active != null && !active.IsDowned) ApplyAuras(active);
    }

    void OnDestroy() => Rebind(null);

    void Rebind(Party party)
    {
        foreach (var s in _subs)
        {
            s.m.PassiveFired    -= s.fire;
            s.m.OnCombatActivity -= s.act;
        }
        _subs.Clear();
        foreach (var s in _storeSubs) s.m.StoredDamageReleased -= s.rel;
        _storeSubs.Clear();

        _party = party;
        if (party == null) return;

        foreach (var member in party.Members)
        {
            var m = member;
            Action<PassiveFire> fire = f => Execute(m, f);
            Action act = () => _party?.Anchor.NotifyCombat(transform.position);
            m.PassiveFired     += fire;
            m.OnCombatActivity += act;
            _subs.Add((m, fire, act));
            Action<int, float> rel = (dmg, radius) => ReleaseStored(dmg, radius);
            m.StoredDamageReleased += rel;
            _storeSubs.Add((m, rel));
        }
    }

    // ── 피해 저장 방출(탄성 퍼텐셜 에너지) ──

    void ReleaseStored(int damage, float radius)
    {
        if (damage <= 0) return;
        foreach (var enemy in Enemy.All.ToArray())
        {
            if (enemy == null || !enemy.gameObject.activeInHierarchy) continue;
            Vector3 d = enemy.transform.position - transform.position; d.y = 0f;
            if (d.magnitude <= radius) ((ISkillTarget)enemy).ReceiveFixedHit(damage);
        }
        var boss = Boss.Active;
        if (boss != null && !boss.IsDead)
        {
            Vector3 d = boss.transform.position - transform.position; d.y = 0f;
            if (d.magnitude <= radius) ((ISkillTarget)boss).ReceiveFixedHit(damage);
        }
    }

    // ── 오라 ──────────────────────────────────────────────────────────────

    void ApplyAuras(CombatCharacter active)
    {
        foreach (var (radius, stat, value) in active.EnemyAuras())
        {
            foreach (var enemy in Enemy.All.ToArray())
            {
                if (enemy == null || !enemy.gameObject.activeInHierarchy) continue;
                Vector3 d = enemy.transform.position - transform.position; d.y = 0f;
                if (d.magnitude > radius) continue;
                enemy.ApplyStatus(new StatusEffect
                {
                    Id = "aura:" + stat, Kind = StatusKind.StatMod, Stat = stat, Value = value,
                    Duration = AuraRefreshSeconds, IsBeneficial = false,
                });
            }
        }
    }

    // ── 효과 실행 ─────────────────────────────────────────────────────────

    void Execute(CombatCharacter owner, PassiveFire fire)
    {
        var e = fire.effect;
        var target = e.target == TargetScope.Attacker ? fire.hit.attacker : fire.hit.target;

        switch (e.type)
        {
            case SkillEffectType.RandomBlink:
                ForcedMove.Teleport(transform, transform.position + ForcedMove.RandomOffset(e.value > 0f ? e.value : 3f, SkillExecutor.Roll));
                break;

            case SkillEffectType.Teleport:
                if (_party != null && _party.Anchor.HasAnchor) TeleportTo(_party.Anchor.StartPosition);
                break;

            case SkillEffectType.Reflect:
                if (Alive(target))
                    target.ReceiveHit(owner.Element, Mathf.Max(1, Mathf.RoundToInt(fire.hit.damage * fire.value)));
                break;

            case SkillEffectType.Damage:
                ExecDamage(owner, fire, target);
                break;

            case SkillEffectType.Knockback:
                if (Alive(target)) target.Displace(transform.position, fire.value, pull: false);
                break;
            case SkillEffectType.Pull:
                if (Alive(target)) target.Displace(transform.position, fire.value, pull: true);
                break;

            case SkillEffectType.Mark:
                if (Alive(target)) target.AddMark(fire.skillId, e.duration);
                break;

            case SkillEffectType.Dot:
                Status(target, fire, StatusKind.Dot, StatKind.Atk, owner.Atk * fire.value);
                break;
            case SkillEffectType.Slow:
                Status(target, fire, StatusKind.StatMod, StatKind.MoveSpeed, fire.value);
                break;
            case SkillEffectType.Stun:
                Status(target, fire, StatusKind.Stun, StatKind.Atk, 0f);
                break;
            case SkillEffectType.StatDebuff:
                Status(target, fire, StatusKind.StatMod, e.stat, fire.value);
                break;
            case SkillEffectType.DamageTakenMult:
                Status(target, fire, StatusKind.StatMod, StatKind.DamageTaken, fire.value);
                break;
        }
    }

    /// <summary>패시브 피해. areaRadius>0이면 적중 지점 중심 반경 안의 다른 적들(적중 대상 제외)에게.</summary>
    void ExecDamage(CombatCharacter owner, PassiveFire fire, ISkillTarget target)
    {
        int atk = Mathf.Max(1, Mathf.RoundToInt(owner.Atk * fire.value));

        if (fire.effect.areaRadius > 0f)
        {
            Vector3 center = fire.hit.hitPoint;
            foreach (var enemy in Enemy.All.ToArray())
            {
                if (enemy == null || !enemy.gameObject.activeInHierarchy || enemy.Unit == null || enemy.Unit.IsDead) continue;
                if ((object)enemy == (object)fire.hit.target) continue;
                Vector3 d = enemy.transform.position - center; d.y = 0f;
                if (d.magnitude <= fire.effect.areaRadius) enemy.ReceiveHit(owner.Element, atk);
            }
        }
        else if (Alive(target))
        {
            target.ReceiveHit(owner.Element, atk);
        }
    }

    static void Status(ISkillTarget target, PassiveFire fire, StatusKind kind, StatKind stat, float value)
    {
        if (!Alive(target)) return;
        var e = fire.effect;
        target.ApplyStatus(new StatusEffect
        {
            Id = $"{fire.skillId}:{e.type}:{stat}", Kind = kind, Stat = stat, Value = value,
            Duration = e.duration, IsBeneficial = false, MaxStacks = Mathf.Max(1, e.maxStacks),
        });
    }

    static bool Alive(ISkillTarget t)
    {
        if (t == null) return false;
        if (t is UnityEngine.Object o && o == null) return false;
        return !t.IsDead;
    }

    /// <summary>CharacterController를 잠시 끄고 위치를 옮긴다(CC가 켜져 있으면 위치 대입이 무시될 수 있다).</summary>
    void TeleportTo(Vector3 pos)
    {
        var cc = GetComponent<CharacterController>();
        if (cc != null) cc.enabled = false;
        transform.position = pos;
        if (cc != null) cc.enabled = true;
    }
}
