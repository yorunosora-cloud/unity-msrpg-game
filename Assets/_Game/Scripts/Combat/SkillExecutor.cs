using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 스킬 효과 적용 정적 유틸리티.
/// PlayerSkills가 CombatCharacter.CastSkill()로 발동 판정 후 이 클래스로 실제 효과를 적용한다.
/// CombatCharacter(순수 클래스)와 Enemy(MonoBehaviour) 사이의 의존성을 여기서만 처리한다.
/// </summary>
public static class SkillExecutor
{
    /// <summary>스킬 효과를 effectKind에 따라 적용한다.</summary>
    /// <param name="skill">발동할 스킬 정의</param>
    /// <param name="skillIndex">발동자가 보유한 스킬 슬롯 인덱스 (레벨 조회용)</param>
    /// <param name="caster">발동자 CombatCharacter (버프 후 Atk는 이미 반영됨)</param>
    /// <param name="origin">발동자 Transform (위치·전방 방향 기준)</param>
    public static void Execute(SkillDef skill, int skillIndex, CombatCharacter caster, Transform origin)
    {
        var probe = SynergyResolver.Begin(skill, caster);   // 표식 연계: 행동 시작 시점의 표식 상태
        var ctx = new ActionCtx { origin = origin, skillId = skill.id, actionId = CombatCharacter.NewActionId(),
                                  tags = skill.strengthTags };

        // 효과 목록이 있으면 새 경로, 비어 있으면 기존 effectKind 경로(호환)
        if (skill.effects != null && skill.effects.Length > 0)
        {
            ExecuteEffects(skill, skillIndex, caster, origin, ctx);
        }
        else
        {
            var eff = SkillScaling.Compute(skill, caster.SkillLevel(skillIndex));
            var kind = skill.effectKind;
            if (UseAlt(skill, NearestEnemyDistance(origin)))
            {
                // 가까운 적이 있으면 대체 발동(단파): 범위·배율을 바꾸되 레벨 위력 곡선은 유지
                float lvMult = skill.damageMultiplier > 0f ? eff.damageMultiplier / skill.damageMultiplier : 1f;
                eff.range            = skill.altRange;
                eff.halfAngle        = skill.altHalfAngle;
                eff.damageMultiplier = skill.altDamageMultiplier * lvMult;
                eff.extraTargets     = 0;
                kind                 = skill.altEffectKind;
            }
            ctx.range = eff.range;
            switch (kind)
            {
                case SkillEffectKind.Strike:
                    ctx.hitMult = caster.HitMultiplier(false);
                    ExecStrike(eff, caster, origin, ctx);
                    break;
                case SkillEffectKind.Aoe:
                    ctx.hitMult = caster.HitMultiplier(false);
                    ExecAoe(eff, caster, origin, ctx);
                    break;
                case SkillEffectKind.HealBuff: ExecHealBuff(eff, caster, origin); break;
                case SkillEffectKind.Mark:     ExecMark(eff, caster, origin);     break;
            }
        }

        // 공격 행동의 적중을 한 번에 알림 → OnHit 패시브(스택·효과)
        if (ctx.hits.Count > 0) caster.NotifyHits(ctx.hits, false);
        ctx.RunAfterNotify();
        SynergyResolver.Finish(probe, skill, skillIndex, caster, origin, ctx.hits);
    }

    /// <summary>
    /// 기본기(Q)를 효과 목록으로 실행한다(23-C). 기본기 위력 배율·OnBasicAttack 카운터·기본기 패시브 경로를 따른다.
    /// 아군 대상 효과는 적중했을 때만 적용된다. 약점 코어 타격은 포함하지 않는다.
    /// </summary>
    public static void ExecuteBasic(SkillDef skill, int skillIndex, CombatCharacter caster, Transform origin)
    {
        var ctx = new ActionCtx { origin = origin, skillId = skill.id, actionId = CombatCharacter.NewActionId(),
                                  tags = skill.strengthTags, isBasic = true };
        var probe = SynergyResolver.Begin(skill, caster);
        ExecuteEffects(skill, skillIndex, caster, origin, ctx);
        if (ctx.hits.Count > 0) caster.NotifyHits(ctx.hits, true);
        ctx.RunAfterNotify();
        SynergyResolver.Finish(probe, skill, skillIndex, caster, origin, ctx.hits);
    }

    /// <summary>거리 기반 자동 전환 판정: 설정이 있고 가장 가까운 적이 경계 이내(포함)면 대체 발동.</summary>
    public static bool UseAlt(SkillDef skill, float nearestDistance)
        => skill.autoSwitchDistance > 0f && nearestDistance <= skill.autoSwitchDistance;

    /// <summary>시전자(원점)에서 가장 가까운 살아 있는 적·보스까지의 수평 거리. 없으면 무한대.</summary>
    public static float NearestEnemyDistance(Transform origin)
    {
        float best = float.PositiveInfinity;
        void Consider(ISkillTarget t)
        {
            if (!IsAlive(t)) return;
            Vector3 d = t.Transform.position - origin.position; d.y = 0f;
            best = Mathf.Min(best, d.magnitude);
        }
        foreach (var e in Enemy.All.ToArray()) Consider(e);
        if (Boss.Active != null) Consider(Boss.Active);
        return best;
    }

    /// <summary>공격 행동 1회의 공유 상태(위력 배율·행동 id·적중 기록).</summary>
    sealed class ActionCtx
    {
        public Transform      origin;
        public string         skillId;
        public int            actionId;
        public float          hitMult = 1f;
        public float          range;
        public List<HitInfo>  hits = new();
        public string[]       tags;     // 스킬의 강점 태그
        public bool           casterMoved;   // 도르래: 시전자 이동은 1회만
        public bool           isBasic;  // 기본기(Q) 행동 — 기본기 위력 배율·OnBasicAttack 카운터
        public List<System.Action> afterNotify = new();   // 적중 집계(카운터 증가) 뒤에 실행할 작업(카운터 소모)

        public void RunAfterNotify() { foreach (var a in afterNotify) a(); afterNotify.Clear(); }
    }

    // ── 효과 목록 경로 (설계도 22 §4-3) ───────────────────────────────────

    static void ExecuteEffects(SkillDef skill, int skillIndex, CombatCharacter caster, Transform origin, ActionCtx ctx)
    {
        int level = caster.SkillLevel(skillIndex);
        var eff   = SkillScaling.Compute(skill, level);
        var party = PlayerRuntime.Party;
        ctx.range = eff.range;

        // 적에게 피해를 주는 행동이면 위력 배율을 1회 계산(소모형 보너스 소모)
        foreach (var en in skill.effects)
            if (en.type == SkillEffectType.Damage && en.target == TargetScope.EnemyArea) { ctx.hitMult = caster.HitMultiplier(ctx.isBasic); break; }

        // 적 대상은 형태 판정으로 한 번만 수집(거리순). 마일스톤 범위 보너스 반영.
        List<(ISkillTarget t, float d)> area = null;

        // 카운터는 행동 시작 시점 값으로 읽고(스냅샷), 행동이 끝난 뒤 소모한다.
        Dictionary<string, (int value, bool full)> snap = null;
        foreach (var en in skill.effects)
        {
            if (string.IsNullOrEmpty(en.counterId) || IsTargetCounter(en.counterId)) continue;
            snap ??= new Dictionary<string, (int, bool)>();
            if (snap.ContainsKey(en.counterId)) continue;
            if (en.counterId == "@recent") snap[en.counterId] = (caster.RecentDistinctSkills(en.counterWindow > 0f ? en.counterWindow : 5f), false);
            else { var cn = caster.Counter(en.counterId); snap[en.counterId] = (cn?.Value ?? 0, cn != null && cn.IsFull); }
        }
        bool milestone = skill.milestoneLevel > 0 && level >= skill.milestoneLevel;

        // 확률 분기: 같은 그룹에서 행동마다 branchId 하나만 균등 확률로 고른다(예: 스트레인지 쿼크 1/2)
        Dictionary<string, string> chosenBranch = null;
        foreach (var en in skill.effects)
        {
            if (string.IsNullOrEmpty(en.branchGroup)) continue;
            chosenBranch ??= new Dictionary<string, string>();
            if (chosenBranch.ContainsKey(en.branchGroup)) continue;
            var ids = new List<string>();
            foreach (var x in skill.effects)
                if (x.branchGroup == en.branchGroup && !ids.Contains(x.branchId ?? "")) ids.Add(x.branchId ?? "");
            chosenBranch[en.branchGroup] = ids[Mathf.Clamp(Mathf.FloorToInt(Roll() * ids.Count), 0, ids.Count - 1)];
        }

        foreach (var rawEntry in skill.effects)
        {
            var entry = rawEntry;
            // 마일스톤 교체값(Lv.3~): value·duration을 교체한다. 교체한 값은 마일스톤 레벨부터 레벨 곡선을 다시 시작한다.
            int effLevel = level;
            if (milestone)
            {
                if (entry.milestoneValue > 0f) { entry.value = entry.milestoneValue; effLevel = level - skill.milestoneLevel + 1; }
                if (entry.milestoneDuration > 0f) entry.duration = entry.milestoneDuration;
                if (entry.milestoneChainCount > 0) entry.chainCount = entry.milestoneChainCount;
            }

            // 시전자 이동 효과(순간이동·자기 넉백)는 대상 적용 경로와 별개로 처리한다
            if (entry.type == SkillEffectType.Blink) { DoBlink(origin, entry.value); continue; }
            if (entry.type == SkillEffectType.SelfKnockback)
            {
                area ??= CollectInShape(skill, eff, origin);
                DoSelfKnockback(origin, area, entry.value);
                continue;
            }
            if (!string.IsNullOrEmpty(entry.branchGroup) && chosenBranch[entry.branchGroup] != (entry.branchId ?? "")) continue;
            bool targetCounter = IsTargetCounter(entry.counterId);
            if (!targetCounter && entry.requireCounterFull && (snap == null || !snap.TryGetValue(entry.counterId ?? "", out var fs) || !fs.full)) continue;
            float v = SkillScaling.ScaleEffectValue(entry, Mathf.Max(1, effLevel));
            if (!targetCounter && entry.counterMode != CounterMode.None && snap != null && !string.IsNullOrEmpty(entry.counterId) && snap.TryGetValue(entry.counterId, out var cv))
            {
                float coeff = milestone && entry.milestoneCounterCoeff != 0f ? entry.milestoneCounterCoeff : entry.counterCoeff;
                v = CounterFormula.Scale(entry.counterMode, v, coeff, cv.value);
            }

            if (entry.target == TargetScope.EnemyArea)
            {
                area ??= CollectInShape(skill, eff, origin);
                ApplyToEnemies(entry, v, skill, caster, origin, area, ctx, milestone);
            }
            else
            {
                if (ctx.isBasic && ctx.hits.Count == 0) continue;   // 기본기의 아군 효과는 적중했을 때만
                foreach (var ally in TargetResolver.Resolve(party, caster, entry.target, entry.targetCap))
                {
                    int healed = AllyEffectApplier.Apply(entry, v, skill.id, caster, ally);
                    if (healed > 0 && ally == caster)
                        DamageNumber.SpawnHeal(origin.position + Vector3.up * 2f, healed);
                }
            }
        }

        // 카운터 소모는 적중 집계(증가) 뒤로 미룬다 — 가득 → 소모 → 이번 적중분 +1 이 아니라, 증가 후 소모로 주기가 정확해진다("@recent"는 소모 안 함)
        foreach (var en in skill.effects)
        {
            if (!en.counterConsume || string.IsNullOrEmpty(en.counterId) || en.counterId == "@recent") continue;
            var cid = en.counterId;
            // "가득일 때만" 효과는 조건을 통과했을 때만 소모한다(대상 카운터는 대상별로 이미 판정됨)
            if (en.requireCounterFull && !IsTargetCounter(cid) && (snap == null || !snap.TryGetValue(cid, out var sf) || !sf.full)) continue;
            if (IsTargetCounter(cid))
            {
                var hitArea = area;
                ctx.afterNotify.Add(() => { if (hitArea != null) foreach (var (t, _) in hitArea) if (IsAlive(t)) t.ConsumeStatus(TargetCounterId(cid)); });
            }
            else ctx.afterNotify.Add(() => caster.Counter(cid)?.ConsumeAll());
        }
    }

    internal static List<(ISkillTarget t, float d)> CollectInShape(SkillDef skill, EffectiveSkill eff, Transform origin)
    {
        var list   = new List<(ISkillTarget, float)>();
        float radius = skill.radius + (eff.range - skill.range);   // 마일스톤 범위 보너스를 원형에도 반영

        void Consider(ISkillTarget t)
        {
            if (!IsAlive(t)) return;
            if (SkillShapes.Contains(skill.shape, origin.position, origin.forward, t.Transform.position,
                                     eff.range, eff.halfAngle, skill.lineWidth, radius, out float d))
                list.Add((t, d));
        }

        foreach (var e in Enemy.All.ToArray()) Consider(e);
        if (Boss.Active != null) Consider(Boss.Active);

        list.Sort((a, b) => a.Item2.CompareTo(b.Item2));
        return list;
    }

    static bool IsAlive(ISkillTarget t)
    {
        if (t is UnityEngine.Object o && o == null) return false;
        return !t.IsDead;
    }

    /// <summary>확률 분기·난수 주입(테스트). null이면 UnityEngine.Random.</summary>
    public static System.Func<float> Random01;
    internal static float Roll() => Random01 != null ? Random01() : Random.value;

    /// <summary>Damage 효과의 상황 비례 증분(0 이상). 대상별(SpeedDiff) 또는 시전 시점 공통.</summary>
    static float ScaleBonus(SkillEffectEntry e, ISkillTarget t, CombatCharacter caster, bool milestone)
    {
        if (e.scaleBy == ScaleBy.None) return 0f;
        float cap = milestone && e.milestoneScaleCap > 0f ? e.milestoneScaleCap : e.scaleCap;
        switch (e.scaleBy)
        {
            case ScaleBy.SpeedDiff:
                return Mathf.Min(cap, Mathf.Max(0f, caster.BaseSpd - t.Spd) * e.scaleCoeff);
            case ScaleBy.MoveSpeedRatio:
                return Mathf.Clamp01(PlayerRuntime.Motion.speedRatio) * cap;
            case ScaleBy.Height:
                float max = Mathf.Max(0.01f, PlayerRuntime.MaxJumpHeight);
                return Mathf.Clamp01(PlayerRuntime.Motion.height / max) * cap;
        }
        return 0f;
    }

    /// <summary>첫 대상(가장 가까운 적)에서 시작해, 직전 대상에서 range 안의 가장 가까운 미타격 적으로 이어 count명까지.</summary>
    static List<ISkillTarget> BuildChain(List<(ISkillTarget t, float d)> area, int count, float range)
    {
        var list = new List<ISkillTarget>();
        if (area == null || area.Count == 0 || count <= 0) return list;
        list.Add(area[0].t);
        while (list.Count < count)
        {
            var last = list[list.Count - 1];
            Enemy best = null; float bestD = float.MaxValue;
            foreach (var en in Enemy.All.ToArray())
            {
                if (en == null || list.Contains(en) || !IsAlive(en)) continue;
                Vector3 d = en.transform.position - last.Transform.position; d.y = 0f;
                float m = d.magnitude;
                if (m <= range && m < bestD) { bestD = m; best = en; }
            }
            if (best == null) break;
            list.Add(best);
        }
        return list;
    }

    /// <summary>전방 순간이동. 장애물(콜라이더)이 있으면 그 앞 0.5m에서 멈춘다.</summary>
    static void DoBlink(Transform origin, float maxDistance)
    {
        Vector3 fwd = origin.forward; fwd.y = 0f;
        if (fwd.sqrMagnitude < 1e-6f) fwd = Vector3.forward;
        fwd.Normalize();
        float dist = maxDistance;
        if (Physics.Raycast(origin.position + Vector3.up * 0.5f, fwd, out var hit, maxDistance))
            dist = Mathf.Max(0f, hit.distance - 0.5f);
        ForcedMove.Teleport(origin, origin.position + fwd * dist);
    }

    /// <summary>가장 가까운 적의 반대 방향으로 자신이 밀려난다(적이 없으면 후방).</summary>
    static void DoSelfKnockback(Transform origin, List<(ISkillTarget t, float d)> area, float distance)
    {
        Vector3 away = -origin.forward;
        if (area != null && area.Count > 0)
        {
            Vector3 d = origin.position - area[0].t.Transform.position; d.y = 0f;
            if (d.sqrMagnitude > 1e-6f) away = d.normalized;
        }
        away.y = 0f;
        ForcedMove.Move(origin, away.normalized * distance, 0.1f);
    }

    /// <summary>급소: 대상이 조준(정면) 방향 ±halfAngle 안인가.</summary>
    static bool IsCrit(Transform origin, ISkillTarget t, float halfAngle)
    {
        Vector3 to = t.Transform.position - origin.position; to.y = 0f;
        if (to.sqrMagnitude < 1e-6f) return true;
        return Vector3.Angle(origin.forward, to) <= halfAngle;
    }

    /// <summary>"target:statusId" 형태 — 적 대상의 상태 스택을 카운터로 읽는다.</summary>
    static bool IsTargetCounter(string id) => !string.IsNullOrEmpty(id) && id.StartsWith("target:");
    static string TargetCounterId(string id) => id.Substring("target:".Length);

    static void ApplyToEnemies(SkillEffectEntry e, float v, SkillDef skill, CombatCharacter caster,
                               Transform origin, List<(ISkillTarget t, float d)> area, ActionCtx ctx, bool milestone = false)
    {
        int n = e.targetCap > 0 ? Mathf.Min(e.targetCap, area.Count) : area.Count;
        float baseV = v;

        // 대상 목록: 일반은 형태 안(거리순) 앞에서 n명, 연쇄 피해는 가장 가까운 적에서 이어 붙인다
        var targets = new List<ISkillTarget>();
        if (e.type == SkillEffectType.Damage && e.chainCount > 0)
            targets = BuildChain(area, e.chainCount, e.chainRange > 0f ? e.chainRange : 3f);
        else
            for (int k = 0; k < n; k++) targets.Add(area[k].t);

        for (int i = 0; i < targets.Count; i++)
        {
            var t = targets[i];
            if (!IsAlive(t)) continue;

            v = baseV;
            float v0 = baseV;
            if (IsTargetCounter(e.counterId))
            {
                string sid = TargetCounterId(e.counterId);
                int stacks = t.StatusStacks(sid);
                if (e.requireCounterFull && (stacks <= 0 || stacks < t.StatusMaxStacks(sid))) continue;
                if (e.counterMode != CounterMode.None)
                {
                    float coeff = milestone && e.milestoneCounterCoeff != 0f ? e.milestoneCounterCoeff : e.counterCoeff;
                    v = CounterFormula.Scale(e.counterMode, v0, coeff, stacks);
                }
            }

            switch (e.type)
            {
                case SkillEffectType.Damage:
                {
                    float dv = v * (1f + ScaleBonus(e, t, caster, milestone));
                    if (e.critMult > 0f && IsCrit(origin, t, e.critHalfAngle)) dv *= e.critMult;
                    int baseAtk = e.damageBasis == DamageBasis.TargetAtk ? Mathf.Max(1, t.AttackPower) : caster.Atk;
                    HitPipeline.Apply(t, Mathf.RoundToInt(baseAtk * dv), caster, ctx.hitMult, ctx.range,
                                      ctx.origin.position, ctx.skillId, ctx.isBasic, ctx.actionId, ctx.hits, ctx.tags, e.ignoreDefense, e.ignoreEvasion);
                    break;
                }
                case SkillEffectType.Dot:
                    t.ApplyStatus(Harmful(skill, e, StatusKind.Dot, StatKind.Atk, caster.Atk * v));
                    break;
                case SkillEffectType.Slow:
                    t.ApplyStatus(Harmful(skill, e, StatusKind.StatMod, StatKind.MoveSpeed, v));
                    break;
                case SkillEffectType.Stun:
                    t.ApplyStatus(Harmful(skill, e, StatusKind.Stun, StatKind.Atk, 0f));
                    break;
                case SkillEffectType.StatDebuff:
                    t.ApplyStatus(Harmful(skill, e, StatusKind.StatMod, e.stat, v));
                    break;
                case SkillEffectType.Launch:
                    t.ApplyStatus(Harmful(skill, e, StatusKind.Stun, StatKind.Atk, 0f));
                    t.Launch(e.value, e.duration);
                    break;
                case SkillEffectType.DamageTakenMult:
                    t.ApplyStatus(Harmful(skill, e, StatusKind.StatMod, StatKind.DamageTaken, v));
                    break;
                case SkillEffectType.ReverseMove:
                    t.ApplyStatus(Harmful(skill, e, StatusKind.Reverse, StatKind.Atk, 0f));
                    break;
                case SkillEffectType.Converge:
                {
                    Vector3 to = t.Transform.position - origin.position; to.y = 0f;
                    float dist = to.magnitude;
                    if (dist < 0.01f) break;
                    t.Displace(origin.position, dist * 0.5f, pull: true);
                    if (!ctx.casterMoved) { ctx.casterMoved = true; ForcedMove.Move(origin, to / dist * (dist * 0.5f), 0.15f); }
                    break;
                }
                case SkillEffectType.Bind:
                {
                    if (t is Enemy be && !be.IsCcImmune)
                    {
                        var host = origin.GetComponent<PassiveHost>() ?? origin.gameObject.AddComponent<PassiveHost>();
                        t.ApplyStatus(Harmful(skill, e, StatusKind.Stun, StatKind.Atk, 0f));
                        host.BeginBind(be, e.duration, e.value, e.interval, caster);
                    }
                    break;
                }
                case SkillEffectType.Taunt:
                    t.Taunt(e.duration);
                    break;
                case SkillEffectType.Dispel:
                    t.Dispel();
                    break;
                case SkillEffectType.RandomizeElement:
                    t.RandomizeAttackElement(Roll);
                    break;
                case SkillEffectType.Mark:
                    t.SetMark(caster.Element);
                    if (!string.IsNullOrEmpty(e.markId))
                    {
                        float md = milestone && e.milestoneDuration > 0f ? e.milestoneDuration : (e.duration > 0f ? e.duration : 8f);
                        t.AddMark(e.markId, md * SynergyTuning.MarkDurationMult);
                    }
                    break;
                case SkillEffectType.Knockback:
                    t.Displace(origin.position, v, pull: false);
                    break;
                case SkillEffectType.Pull:
                    t.Displace(origin.position, v, pull: true);
                    break;
            }
        }
    }

    static StatusEffect Harmful(SkillDef skill, SkillEffectEntry e, StatusKind kind, StatKind stat, float value)
        => new StatusEffect
        {
            Id = $"{skill.id}:{e.type}:{stat}", Kind = kind, Stat = stat, Value = value,
            Duration = e.duration, IsBeneficial = false, MaxStacks = Mathf.Max(1, e.maxStacks),
        };

    // ── Strike — 부채꼴 내 가장 가까운 적 1체(+추가 타겟) 고위력 공격 ────────

    static void ExecStrike(EffectiveSkill eff, CombatCharacter caster, Transform origin, ActionCtx ctx)
    {
        // 범위 내 적을 거리 순으로 정렬
        var targets = new List<(Enemy enemy, float dist)>();
        foreach (var enemy in Enemy.All.ToArray())
        {
            if (!IsValidTarget(enemy, origin, eff.range, eff.halfAngle, out float d))
                continue;
            targets.Add((enemy, d));
        }
        targets.Sort((a, b) => a.dist.CompareTo(b.dist));

        int hitCount = 1 + eff.extraTargets;  // 기본 1 + 마일스톤 추가
        int atk = Mathf.RoundToInt(caster.Atk * eff.damageMultiplier);

        for (int i = 0; i < hitCount && i < targets.Count; i++)
            HitPipeline.Apply(targets[i].enemy, atk, caster, ctx.hitMult, ctx.range, origin.position,
                              ctx.skillId, false, ctx.actionId, ctx.hits, ctx.tags);
    }

    // ── Aoe — 부채꼴 내 모든 적 범위 공격 ─────────────────────────────────

    static void ExecAoe(EffectiveSkill eff, CombatCharacter caster, Transform origin, ActionCtx ctx)
    {
        int atk = Mathf.RoundToInt(caster.Atk * eff.damageMultiplier);

        foreach (var enemy in Enemy.All.ToArray())
        {
            if (!IsValidTarget(enemy, origin, eff.range, eff.halfAngle, out _))
                continue;
            HitPipeline.Apply(enemy, atk, caster, ctx.hitMult, ctx.range, origin.position,
                              ctx.skillId, false, ctx.actionId, ctx.hits, ctx.tags);
        }
    }

    // ── HealBuff — 자가 회복 + 공격력 버프 ────────────────────────────────

    static void ExecHealBuff(EffectiveSkill eff, CombatCharacter caster, Transform origin)
    {
        // 회복
        int healAmt = Mathf.Max(1, Mathf.RoundToInt(caster.MaxHp * eff.healPercent));
        caster.Heal(healAmt);
        DamageNumber.SpawnHeal(origin.position + Vector3.up * 2f, healAmt);

        // 공격력 버프 (중복 적용 시 ApplyAtkBuff 내부에서 더 긴 쪽으로 갱신)
        caster.ApplyAtkBuff(eff.buffAtkMultiplier, eff.buffDuration);
    }

    // ── Mark — 부채꼴 내 적에게 속성 표식 부여 ────────────────────────────

    static void ExecMark(EffectiveSkill eff, CombatCharacter caster, Transform origin)
    {
        foreach (var enemy in Enemy.All.ToArray())
        {
            if (!IsValidTarget(enemy, origin, eff.range, eff.halfAngle, out _))
                continue;
            enemy.SetMark(caster.Element);
        }
    }

    // ── 공통 유틸 ─────────────────────────────────────────────────────────

    /// <summary>
    /// 대상 Enemy가 부채꼴 범위(range, halfAngle) 안에 있는지 확인한다.
    /// 수직 차이는 무시 (PlayerCombat.DoAttack과 동일 방식).
    /// </summary>
    static bool IsValidTarget(Enemy enemy, Transform origin,
                               float range, float halfAngle, out float dist)
    {
        dist = 0f;
        if (enemy == null || !enemy.gameObject.activeInHierarchy) return false;

        Vector3 toEnemy = enemy.transform.position - origin.position;
        toEnemy.y = 0f;
        dist = toEnemy.magnitude;

        if (dist > range)                                     return false;
        if (Vector3.Angle(origin.forward, toEnemy) > halfAngle) return false;
        return true;
    }
}
