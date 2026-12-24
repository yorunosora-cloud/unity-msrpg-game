using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

/// <summary>
/// 설계도 18-B — Stage D: 저장소에 실제로 들어 있는 CSV(Resources/Data)를 빌더로 돌려
/// 오류가 없고 캐릭터 문서(.md)의 수치와 일치하며 전투에서 실제로 동작하는지 확인한다.
/// 대표 4명: 포르테(힘)·루미에르(빛)·마시오&이네르셔(질량·관성)·크로노(시간).
/// </summary>
public class ShippedCsvTests
{
    static ImportResult _res;

    public static ImportResult Load()
    {
        if (_res != null) return _res;
        string dir = Path.Combine(Application.dataPath, "_Game/Resources/Data");
        var sheets = new Dictionary<string, string>();
        foreach (var name in CharacterCsvBuilder.AllSheets)
        {
            string p = Path.Combine(dir, name);
            if (File.Exists(p)) sheets[name] = File.ReadAllText(p, Encoding.UTF8);
        }
        return _res = CharacterCsvBuilder.Build(sheets);
    }

    static CharacterDef Char(string id) => Load().characters.Single(c => c.id == id);
    static SkillDef Skill(string id) => Load().skills.Single(s => s.id == id);

    static CombatCharacter MakeCombat(string id, params string[] unlock)
    {
        var def = Char(id);
        var c = new CombatCharacter(def, new OwnedCharacter { id = def.id, level = 1 });
        foreach (var s in unlock) c.Unlock(s);
        c.TickStatus(0f, true);
        return c;
    }

    // ════════════════════════════════════════════════════════════════════════
    // 전체
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void ShippedCsv_ImportsWithoutErrorsOrWarnings()
    {
        var r = Load();
        Assert.IsFalse(r.report.HasErrors, string.Join("\n", r.report.Errors));
        Assert.AreEqual(0, r.report.Warnings.Count, string.Join("\n", r.report.Warnings));
    }

    [Test]
    public void ShippedCsv_Counts()
    {
        var r = Load();
        Assert.AreEqual(21, r.characters.Count, "대표 4 + 물리 1묶음 5 + 2묶음 5 + 3묶음 2 + 4묶음 2 + 5묶음 3(세미라·에네르기아·글루온)");
        Assert.AreEqual(5, r.characters.Sum(c => c.conceptQuestions?.Length ?? 0), "개념 문제: 포르테 2 + 대표 나머지 각 1 (이관 캐릭터는 아직 교육 데이터 없음)");
        Assert.AreEqual(123, r.skills.Count, "대표 29 + 1묶음 21 + 2묶음 20 + 3묶음 14 + 4묶음 8 + 세미라 14 + 에네르기아 7 + 글루온 7 + 연계기 4");
        Assert.AreEqual(8, r.tagRules.Length);
    }

    [Test]
    public void EveryShippedCharacter_HasUnlockedBasicSkill_WhenItHasOne()
    {
        foreach (var c in Load().characters)
        {
            var q = c.skills.Where(sk => sk.slot == SkillSlots.Basic && sk.skillType == SkillKind.Active).ToArray();
            if (q.Length == 0) continue;   // 폼별 Q가 없는 캐릭터(루미에르)는 기본 평타를 쓴다
            Assert.IsTrue(q.Any(sk => sk.startUnlocked), c.id + "의 기본기는 처음부터 열려 있어야 한다");
        }
    }

    // ════════════════════════════════════════════════════════════════════════
    // 물리 이관 1묶음: 벡토르·벨로시아·액셀·모멘타·임펄사
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Batch1_Stats_MatchDocuments()
    {
        void Check(string id, int hp, int atk, int def, int spd, int mp, Rarity r, CharacterRole role)
        {
            var c = Char(id);
            Assert.AreEqual((hp, atk, def, spd, mp), (c.baseStats.hp, c.baseStats.atk, c.baseStats.def, c.baseStats.spd, c.baseStats.mp), id);
            Assert.AreEqual(r, c.rarity, id); Assert.AreEqual(role, c.role, id);
            Assert.AreEqual(Continent.Physics, c.continent, id);
        }
        Check("vektor_sr", 2000, 38, 7, 22, 15, Rarity.SR, CharacterRole.Dealer);
        Check("velocia_sr", 2000, 27, 10, 32, 15, Rarity.SR, CharacterRole.Dealer);
        Check("axel_sr", 2000, 42, 10, 20, 15, Rarity.SR, CharacterRole.Dealer);
        Check("momenta_sr", 2000, 20, 20, 20, 20, Rarity.SR, CharacterRole.AllRounder);
        Check("impulsa_sr", 2000, 40, 10, 20, 15, Rarity.SR, CharacterRole.Dealer);
    }

    [Test]
    public void Batch1_Vektor_ZeroVector_TeleportsAndCleansesBelowFortyPercent()
    {
        var s = Skill("vektor_s3");
        Assert.AreEqual(SkillKind.Passive, s.skillType);
        Assert.AreEqual(PassiveTriggerType.HpBelowPercent, s.passive.trigger);
        Assert.AreEqual(0.4f, s.passive.value, 0.0001f);
        Assert.AreEqual(60f, s.passive.internalCooldown);
        CollectionAssert.AreEqual(new[] { SkillEffectType.Teleport, SkillEffectType.Cleanse }, s.passive.effects.Select(e => e.type));
        Assert.AreEqual(1.8f, Skill("vektor_s1").effects[0].value); Assert.AreEqual(2.2f, Skill("vektor_s1").effects[0].milestoneValue);
    }

    [Test]
    public void Batch1_Velocia_UniformMotion_RampsMoveSpeedAndCooldownRate()
    {
        var s = Skill("velocia_s3");
        Assert.AreEqual(PassiveTriggerType.SelfMoving, s.passive.trigger);
        var m = s.passive.modifiers;
        Assert.AreEqual(2, m.Length);
        Assert.IsTrue(m.All(x => x.source == ModifierSource.MovingRamp && x.value == 0.03f && x.cap == 0.3f && x.decayPerSecond == 0.05f));
        CollectionAssert.AreEquivalent(new[] { StatKind.MoveSpeed, StatKind.CooldownRate }, m.Select(x => x.stat));
        Assert.AreEqual(-0.1f, Skill("velocia_s0").milestoneCooldownBonus, 0.0001f);
        Assert.AreEqual(-0.5f, Skill("velocia_s1").milestoneCooldownBonus, 0.0001f);
    }

    [Test]
    public void Batch1_Axel_NewtonSecondLaw_UsesHighMassTag_AndCounterBuffsNextHit()
    {
        CollectionAssert.AreEqual(new[] { "고질량" }, Skill("axel_s1").strengthTags);
        var c = Skill("axel_s3");
        Assert.AreEqual(PassiveTriggerType.OnHitTaken, c.passive.trigger);
        var e = c.passive.effects[0];
        Assert.AreEqual((SkillEffectType.StatBuff, StatKind.HitDamage, 1.6f, 1f), (e.type, e.stat, e.value, e.duration));
        Assert.IsTrue(e.consumeOnHit);
        Assert.AreEqual(0.2f, Skill("axel_s0").milestoneDamageBonus, 0.0001f);
    }

    [Test]
    public void Batch1_Momenta_MomentumConservation_IsDamageProportionalStack_CappedAt30Percent()
    {
        var st = Skill("momenta_s4").passive.stack;
        Assert.AreEqual(0.1f, st.damageRatio, 0.0001f);
        Assert.AreEqual(0.3f, st.cap, 0.0001f);
        Assert.AreEqual(StatKind.Atk, st.stat);
        Assert.AreEqual(StackDecay.ResetAfterIdle, st.decay);
        Assert.AreEqual(5f, st.decaySeconds);
        Assert.AreEqual(3, Skill("momenta_s1").effects[0].targetCap, "탄성충돌: 직선상 최대 3명");
        Assert.IsTrue(Skill("momenta_s2").effects.Any(e => e.type == SkillEffectType.Knockback && e.value == 1.5f));
    }

    [Test]
    public void Batch1_Impulsa_Recoil_IsBackwardDash_AndJFtStacksSkillPower()
    {
        var r = Skill("impulsa_s1");
        Assert.AreEqual(-3f, r.dashDistance); Assert.AreEqual(0.2f, r.dashTime, 0.0001f);
        var st = Skill("impulsa_s3").passive.stack;
        Assert.AreEqual((5, 0.08f, 3f, StatKind.SkillPower), (st.maxStacks, st.perStackValue, st.decaySeconds, st.stat));
        Assert.AreEqual(1f, Skill("impulsa_s0").milestoneRangeBonus);
    }

    // ════════════════════════════════════════════════════════════════════════
    // 물리 이관 2묶음: 프레시아·자이라·워르카·스페이시아·마그놀
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Batch2_Stats_AndCountries_MatchDocuments()
    {
        void Check(string id, int hp, int atk, int def, int spd, int mp, Rarity r, CharacterRole role, string country)
        {
            var c = Char(id);
            Assert.AreEqual((hp, atk, def, spd, mp), (c.baseStats.hp, c.baseStats.atk, c.baseStats.def, c.baseStats.spd, c.baseStats.mp), id);
            Assert.AreEqual((r, role, country), (c.rarity, c.role, c.country), id);
        }
        Check("pressia_r", 1700, 30, 9, 17, 13, Rarity.R, CharacterRole.Dealer, "newton-empire");
        Check("gyra_sr", 2000, 35, 10, 20, 15, Rarity.SR, CharacterRole.Dealer, "newton-empire");
        Check("worka_r", 2975, 9, 26, 9, 13, Rarity.R, CharacterRole.Tanker, "newton-empire");
        Check("spasia_sr", 3500, 10, 30, 14, 15, Rarity.SR, CharacterRole.Tanker, "newton-empire");
        Check("magneau_sr", 1700, 13, 16, 17, 26, Rarity.R, CharacterRole.Supporter, "maxwell-duchy");
    }

    [Test]
    public void Batch2_Pressia_WaterPressure_ReducesDamageByLostHp_Max30()
    {
        var m = Skill("pressia_s3").passive.modifiers[0];
        Assert.AreEqual((ModifierSource.LostHpPercent, StatKind.DamageTaken, 0.005f, 0.3f), (m.source, m.stat, m.value, m.cap));
        Assert.AreEqual(1.6f, Skill("pressia_s1").effects[0].value);
        Assert.IsTrue(Skill("pressia_s2").effects.Any(e => e.type == SkillEffectType.Knockback));
    }

    [Test]
    public void Batch2_Gyra_AxisMark_UsesAxisDistanceFormula_WithMilestone()
    {
        var p = Skill("gyra_s1").passive;
        Assert.AreEqual((PassiveTriggerType.OnHit, PassiveFormulaId.AxisDistance, 0.3f, 0.4f), (p.trigger, p.formula, p.value, p.milestoneValue));
        var e = p.effects[0];
        Assert.AreEqual((SkillEffectType.Mark, TargetScope.HitTarget, 8f), (e.type, e.target, e.duration));
        var buff = Skill("gyra_s4").effects[0];
        Assert.AreEqual((StatKind.CooldownRate, 1.2f, 8f), (buff.stat, buff.value, buff.duration));
    }

    [Test]
    public void Batch2_Worka_WorkPrinciple_UsesRangeWork_AndInclineKnocksBack5()
    {
        Assert.AreEqual(PassiveFormulaId.RangeWork, Skill("worka_s3").passive.formula);
        var k = Skill("worka_s1").effects.Single(e => e.type == SkillEffectType.Knockback);
        Assert.AreEqual((5f, 6.5f), (k.value, k.milestoneValue));
        Assert.IsTrue(Skill("worka_s2").effects.Any(e => e.type == SkillEffectType.Pull));
    }

    [Test]
    public void Batch2_Spasia_LengthContraction_IsDamagelessForwardDash_AndPassiveReducesDamage()
    {
        var s = Skill("spasia_s2");
        Assert.AreEqual((8f, 0.1f, 0f), (s.dashDistance, s.dashTime, s.damageMultiplier));
        Assert.AreEqual((StatKind.Evasion, 1.08f), (Skill("spasia_s3").passive.modifiers[0].stat, Skill("spasia_s3").passive.modifiers[0].value), "고유 공간: 회피율 +8%");
        Assert.AreEqual(5f, Skill("spasia_s1").radius);
    }

    [Test]
    public void Batch2_Magneau_PartyAtkBuff_AndBenchShield()
    {
        var mods = Skill("magneau_s2").passive.modifiers;
        var electric = mods.Single(x => x.requireElement == AttackElement.Electric && !x.requireElementInvert);
        var others = mods.Single(x => x.requireElementInvert);
        Assert.AreEqual((ModifierSource.PartyPresence, StatKind.Atk, 1.2f, true), (electric.source, electric.stat, electric.value, electric.partyWide), "전기 속성 아군 +20%");
        Assert.AreEqual(1.07f, others.value, 0.0001f, "그 외 +7%");
        var res = Skill("magneau_s1").effects;
        var metal = res.Single(x => x.elementMask == AttackElement.Metal && !x.elementInvert);
        var rest = res.Single(x => x.elementInvert);
        Assert.AreEqual((SkillEffectType.DamageTakenMult, TargetScope.SelfAndBench, 0.5f, 6f, 8f), (metal.type, metal.target, metal.value, metal.duration, metal.milestoneDuration), "금속 −50%");
        Assert.AreEqual(0.9f, rest.value, 0.0001f, "그 외 −10%");
    }

    // ════════════════════════════════════════════════════════════════════════
    // 물리 이관 3묶음: 테르미아·일렉트라
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Batch3_Thermia_HasHotColdForms_AndHeatEquilibriumAutoRules()
    {
        var c = Char("thermia_r");
        Assert.AreEqual(2, c.forms.Length);
        var hot = c.forms.Single(f => f.formId == "Hot"); var cold = c.forms.Single(f => f.formId == "Cold");
        Assert.IsTrue(hot.isDefault); Assert.AreEqual(CharacterRole.Dealer, hot.role); Assert.AreEqual(33, hot.baseStats.atk);
        Assert.AreEqual(CharacterRole.Supporter, cold.role); Assert.AreEqual(26, cold.baseStats.mp);
        Assert.AreEqual(hot.baseStats.hp, cold.baseStats.hp, "hp는 폼 공통");
        Assert.AreEqual(2, c.autoRules.Length);
        Assert.IsTrue(c.autoRules.All(r => r.cond == FormAutoCond.HitTargetStat && r.statKey == "temp" && r.statThreshold == 50f && r.consecutive == 3));
        Assert.AreEqual("Hot", c.autoRules.Single(r => r.statCompare == FormCompare.AtLeast).toForm);
        Assert.AreEqual("Cold", c.autoRules.Single(r => r.statCompare == FormCompare.Below).toForm);
    }

    [Test]
    public void Batch3_Thermia_SharedSkillsSplitByForm_SamePassSlots()
    {
        foreach (var slot in new[] { 1, 2, 3 })
        {
            var pair = Char("thermia_r").skills.Where(s => s.slot == slot).ToArray();
            Assert.AreEqual(2, pair.Length, "슬롯 " + slot);
            CollectionAssert.AreEquivalent(new[] { "Hot", "Cold" }, pair.Select(s => s.formReq));
        }
        Assert.AreEqual("Hot", Skill("thermia_s4").formReq); Assert.AreEqual("Cold", Skill("thermia_s5").formReq);
        Assert.IsTrue(Skill("thermia_s1h").effects.Any(e => e.type == SkillEffectType.Dot && e.value == 0.2f));
        Assert.IsTrue(Skill("thermia_s1c").effects.Any(e => e.type == SkillEffectType.Slow && e.value == 0.75f));
        var sh = Skill("thermia_s5").effects[0];
        Assert.AreEqual((SkillEffectType.Shield, 0.3f, 0.4f), (sh.type, sh.value, sh.milestoneValue));
    }

    [Test]
    public void Batch3_Elektra_Stats_Tags_AndAccumulationPassive()
    {
        var c = Char("elektra_sr");
        Assert.AreEqual((1700, 32, 7, 21, 13), (c.baseStats.hp, c.baseStats.atk, c.baseStats.def, c.baseStats.spd, c.baseStats.mp));
        Assert.AreEqual("maxwell-duchy", c.country);
        Assert.AreEqual(0, Skill("elektra_s1").slot, "방전이 Q(슬롯 재배치 반영)");
        Assert.AreEqual(1, Skill("elektra_s0").slot, "축전은 슬롯 1 패시브");
        CollectionAssert.AreEqual(new[] { "음전하" }, Skill("elektra_s2").strengthTags);
        CollectionAssert.AreEqual(new[] { "양전하" }, Skill("elektra_s3").strengthTags);
        var d = Skill("elektra_s2").effects[0];
        Assert.AreEqual((SkillEffectType.Dot, 0.12f, 5), (d.type, d.value, d.maxStacks));
        Assert.IsTrue(Skill("elektra_s0").passive.modifiers == null || Skill("elektra_s0").passive.modifiers.Length == 0, "축전은 카운터 charge가 대체(이동 램프 근사 제거)");
    }

    // ════════════════════════════════════════════════════════════════════════
    // 물리 이관 4묶음: 콘두카·인술리아 (맥스웰 3자매)
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Batch4_Sisters_StatsAndCountry()
    {
        var con = Char("conduca_r"); var ins = Char("insulia_r");
        Assert.AreEqual((1700, 30, 9, 17, 17, CharacterRole.Dealer, "maxwell-duchy"), (con.baseStats.hp, con.baseStats.atk, con.baseStats.def, con.baseStats.spd, con.baseStats.mp, con.role, con.country));
        Assert.AreEqual((2975, 9, 30, 9, 13, CharacterRole.Tanker, "maxwell-duchy"), (ins.baseStats.hp, ins.baseStats.atk, ins.baseStats.def, ins.baseStats.spd, ins.baseStats.mp, ins.role, ins.country));
    }

    [Test]
    public void Batch4_Conduca_FreeElectron_IsCounterBoostingBasicPower_JouleReadsAndConsumesIt()
    {
        var m = Skill("conduca_s1").passive.modifiers.Single();
        Assert.AreEqual((ModifierSource.Counter, StatKind.BasicPower, 0.06f, 0.08f, "free_electron"), (m.source, m.stat, m.value, m.milestoneValue, m.counterId));
        var j = Skill("conduca_s2").effects[0];
        Assert.AreEqual(("free_electron", CounterMode.Quadratic, 0.1f, 0.12f, true), (j.counterId, j.counterMode, j.counterCoeff, j.milestoneCounterCoeff, j.counterConsume));
        var sc = Skill("conduca_s3").effects.Single(e => e.stat == StatKind.CounterGain);
        Assert.AreEqual((2f, 4f, 5f), (sc.value, sc.duration, sc.milestoneDuration), "초전도: 획득 속도 2배");
    }

    [Test]
    public void Batch4_Insulia_Polarization_IsCounterReducingDamageTaken_BreakdownConsumesAndStunsAtFull()
    {
        var m = Skill("insulia_s1").passive.modifiers.Single();
        Assert.AreEqual((ModifierSource.Counter, StatKind.DamageTaken, -0.03f, -0.04f, "polarization"), (m.source, m.stat, m.value, m.milestoneValue, m.counterId));
        var e = Skill("insulia_s2").effects;
        Assert.AreEqual((CounterMode.Linear, 0.25f, 0.3f, true), (e[0].counterMode, e[0].counterCoeff, e[0].milestoneCounterCoeff, e[0].counterConsume));
        Assert.IsTrue(e[1].type == SkillEffectType.Stun && e[1].requireCounterFull && e[1].duration == 2f, "5스택일 때만 스턴 2초");
        var sh = Skill("insulia_s3").effects[0];
        Assert.AreEqual((SkillEffectType.DamageTakenMult, 0.65f, 4f, 5f), (sh.type, sh.value, sh.duration, sh.milestoneDuration));
    }

    // ════════════════════════════════════════════════════════════════════════
    // 기본기(Q) 효과 목록(23-C)
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void BasicEffects_ShippedQSkills_UseEffectLists()
    {
        var sp = Skill("spasia_s0").effects;
        Assert.AreEqual((SkillEffectType.Damage, 0.8f), (sp[0].type, sp[0].value));
        Assert.AreEqual((SkillEffectType.Dot, 0.15f, 3f, 5f), (sp[1].type, sp[1].value, sp[1].duration, sp[1].milestoneDuration), "출혈 3초, Lv.3 5초");

        var el = Skill("elektra_s1").effects[0];
        Assert.AreEqual(("charge", CounterMode.Linear, 0.06f, true), (el.counterId, el.counterMode, el.counterCoeff, el.counterConsume));
        var ch = Char("elektra_sr").counters.Single(c => c.id == "charge");
        Assert.AreEqual((10, 12, "elektra_s1", CounterTrigger.MovingSecond), (ch.maxStacks, ch.milestoneMaxStacks, ch.milestoneSkillId, ch.gainOn));

        var gl = Skill("gluon_s0").effects;
        Assert.IsTrue(gl[1].requireCounterFull && gl[1].counterConsume && gl[1].counterId == "up", "가득이면 추가 피해(크리티컬) 후 소모");
        var up = Char("gluon_ur").counters.Single();
        Assert.AreEqual((2, 1, "gluon_s0"), (up.maxStacks, up.milestoneMaxStacks, up.milestoneSkillId), "Lv.3: 3타→2타");

        var dr = Skill("semira_s0p").effects;
        Assert.AreEqual((SkillEffectType.RestoreMp, TargetScope.SelfAndBench), (dr[1].type, dr[1].target));
    }

    // ════════════════════════════════════════════════════════════════════════
    // 회피·어그로 데이터(23-E)
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void EvasionAggro_ShippedSkills()
    {
        Assert.IsTrue(Skill("vektor_s1").effects[0].ignoreEvasion, "직선거리: 회피 무시");
        var uncertain = Skill("gluon_s6").effects.Single();
        Assert.AreEqual((SkillEffectType.StatBuff, StatKind.Evasion, 2f, 2f), (uncertain.type, uncertain.stat, uncertain.value, uncertain.duration), "불확정성 원리: 2초 100% 회피");
        var nexus = Skill("spasia_s1").effects.Single();
        Assert.AreEqual((SkillEffectType.Taunt, TargetScope.EnemyArea, 4f, 6f), (nexus.type, nexus.target, nexus.duration, nexus.milestoneDuration), "넥서스: 도발");
    }

    [Test]
    public void Evasion_ShippedUncertaintyPrinciple_MakesTheCharacterUntouchable_ForTwoSeconds()
    {
        var def = Char("gluon_ur");
        var c = new CombatCharacter(def, new OwnedCharacter { id = def.id, level = 1 });
        for (int i = 0; i < def.skills.Length; i++) c.Unlock(i);
        c.TickStatus(0f, true);
        int idx = System.Array.FindIndex(def.skills, sk => sk.id == "gluon_s6");
        var origin = new GameObject("O");
        SkillExecutor.Execute(def.skills[idx], idx, c, origin.transform);
        SkillExecutor.Random01 = () => 0.999f;
        try
        {
            int hp = c.Hp; c.TakeHit(999); Assert.AreEqual(hp, c.Hp, "100% 회피");
            c.TickStatus(2.1f, true);
            c.TakeHit(10); Assert.Less(c.Hp, hp, "지속시간이 지나면 피격");
        }
        finally { SkillExecutor.Random01 = null; Object.DestroyImmediate(origin); }
    }

    // ════════════════════════════════════════════════════════════════════════
    // 상태·속성 데이터(23-F)
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Element_ElectricAllies_AreTheFiveElectromagnetismCharacters()
    {
        foreach (var id in new[] { "elektra_sr", "conduca_r", "semira_sr", "insulia_r", "magneau_sr" })
            Assert.AreEqual(AttackElement.Electric, Char(id).attackElement, id);
        foreach (var id in new[] { "forte_r", "lumiere_ssr", "gluon_ur", "vektor_sr" })
            Assert.AreEqual(AttackElement.None, Char(id).attackElement, id);
    }

    [Test]
    public void StatusEffects_ShippedSkills_ReverseDispelAndElectricImmunity()
    {
        var rev = Skill("gyra_s2").effects.Single(e => e.type == SkillEffectType.ReverseMove);
        Assert.AreEqual((2f, 3f), (rev.duration, rev.milestoneDuration), "우력: 이동방향 반전 2초(Lv.3 3초)");
        Assert.IsTrue(Skill("gluon_s4").effects.Any(e => e.type == SkillEffectType.Dispel), "탑쿼크: 대상 버프 해제");
        var imm = Skill("insulia_s3").effects.Single(e => e.elementMask == AttackElement.Electric);
        Assert.AreEqual((SkillEffectType.DamageTakenMult, 0f, 4f, 5f), (imm.type, imm.value, imm.duration, imm.milestoneDuration), "정전기 차폐: 전기 속성 면역");
    }

    [UnityTest]
    public IEnumerator Element_ShippedMagneticShield_E2E_MetalHalved_OthersTenPercent()
    {
        var def = Char("magneau_sr");
        var c = new CombatCharacter(def, new OwnedCharacter { id = def.id, level = 1 });
        for (int i = 0; i < def.skills.Length; i++) c.Unlock(i);
        c.TickStatus(0f, true);
        var go = new GameObject("E"); var metal = go.AddComponent<Enemy>(); metal.SetAttackElement(AttackElement.Metal);
        var go2 = new GameObject("E2"); var elec = go2.AddComponent<Enemy>(); elec.SetAttackElement(AttackElement.Electric);
        var origin = new GameObject("O");
        yield return null;
        int idx = System.Array.FindIndex(def.skills, sk => sk.id == "magneau_s1");
        SkillExecutor.Execute(def.skills[idx], idx, c, origin.transform);
        int hp = c.Hp; c.TakeHit(100, metal); Assert.AreEqual((int)System.Math.Round(100 * c.DefenseFactor() * 0.5f), hp - c.Hp);
        hp = c.Hp; c.TakeHit(100, elec); Assert.AreEqual((int)System.Math.Round(100 * c.DefenseFactor() * 0.9f), hp - c.Hp);
        Object.DestroyImmediate(go); Object.DestroyImmediate(go2); Object.DestroyImmediate(origin);
    }

    // ════════════════════════════════════════════════════════════════════════
    // 생존 데이터(23-H)
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Survival_BottomQuark_IsOnLethalRevive_AndElasticPotentialStoresDamage()
    {
        var b = Skill("gluon_s5").passive;
        Assert.AreEqual((PassiveTriggerType.OnLethal, 0.3f), (b.trigger, b.value));
        var inv = b.effects.Single();
        Assert.AreEqual((SkillEffectType.DamageTakenMult, 0f, 3f), (inv.type, inv.value, inv.duration), "부활 직후 무적 3초");

        var e = Skill("energia_s2p").effects.Single();
        Assert.AreEqual((SkillEffectType.StoreDamage, 1.5f, 1.8f, 3f, 3f), (e.type, e.value, e.milestoneValue, e.duration, e.areaRadius));
    }

    [Test]
    public void Survival_Gluon_RevivesFromALethalHit_WithShippedData()
    {
        var def = Char("gluon_ur");
        var c = new CombatCharacter(def, new OwnedCharacter { id = def.id, level = 1 });
        for (int i = 0; i < def.skills.Length; i++) c.Unlock(i);
        c.TickStatus(0f, true);
        c.TakeHit(999999);
        Assert.IsFalse(c.IsDowned, "바텀쿼크 해금 시 치명 피해에서 부활");
        Assert.AreEqual(Mathf.RoundToInt(c.MaxHp * 0.3f), c.Hp);
        c.TakeHit(999999);
        Assert.AreEqual(Mathf.RoundToInt(c.MaxHp * 0.3f), c.Hp, "무적 3초");
    }

    // ════════════════════════════════════════════════════════════════════════
    // 계산 경로 데이터(23-G)
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void ComputationPaths_ShippedSkills_UseTheOriginalRules()
    {
        var rel = Skill("velocia_s2").effects[0];
        Assert.AreEqual((ScaleBy.SpeedDiff, 0.01f, 1f, 1.3f), (rel.scaleBy, rel.scaleCoeff, rel.scaleCap, rel.milestoneScaleCap), "상대속도: +1%/속도차, 최대 +100%(Lv.3 +130%)");

        var kin = Skill("energia_s0k").effects[0];
        Assert.AreEqual((ScaleBy.MoveSpeedRatio, 0.5f, 0.7f), (kin.scaleBy, kin.scaleCap, kin.milestoneScaleCap), "운동에너지: +50%(Lv.3 +70%)");
        var pot = Skill("energia_s0p").effects[0];
        Assert.AreEqual((ScaleBy.Height, 1f, 1.3f), (pot.scaleBy, pot.scaleCap, pot.milestoneScaleCap), "중력 퍼텐셜: +100%(Lv.3 +130%)");

        var down = Skill("gluon_s1").effects[0];
        Assert.AreEqual(DamageBasis.TargetAtk, down.damageBasis);
        Assert.AreEqual(1f / 3f, down.value, 0.001f, "다운쿼크: 상대 공격력의 1/3");

        var charm = Skill("gluon_s3").effects[0];
        Assert.AreEqual((true, 1.5f, 2.5f, 10f), (charm.ignoreDefense, charm.value, charm.critMult, charm.critHalfAngle), "참쿼크: 방어 무시 ×1.5, 급소 ×2.5");
    }

    [Test]
    public void StrangeQuark_HasTwoExclusiveBranches_DirectHitVersusDotAndSlow()
    {
        var e = Skill("gluon_s2").effects;
        Assert.IsTrue(e.All(x => x.branchGroup == "strange"));
        CollectionAssert.AreEquivalent(new[] { "a", "b" }, e.Select(x => x.branchId).Distinct());
        CollectionAssert.AreEquivalent(new[] { SkillEffectType.Damage, SkillEffectType.RandomizeElement }, e.Where(x => x.branchId == "a").Select(x => x.type), "① 직접 피해 + 속성 무작위 변경");
        CollectionAssert.AreEquivalent(new[] { SkillEffectType.Dot, SkillEffectType.Slow }, e.Where(x => x.branchId == "b").Select(x => x.type));
    }

    // ════════════════════════════════════════════════════════════════════════
    // 스킬 카운터 데이터(skill_counters.csv, 23-A)
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Counters_ShippedDefinitions_AreWiredToTheirSkills()
    {
        var con = Char("conduca_r").counters.Single();
        Assert.AreEqual(("free_electron", 5, CounterDecay.DecayOneEvery, 2f, CounterTrigger.MovingSecond), (con.id, con.maxStacks, con.decay, con.decaySeconds, con.gainOn));
        var heat = Char("semira_sr").counters.Single();
        Assert.AreEqual((5, 7, "semira_s1", CounterTrigger.OnHitTaken | CounterTrigger.OnSkillCast), (heat.maxStacks, heat.milestoneMaxStacks, heat.milestoneSkillId, heat.gainOn));
        Assert.AreEqual((CounterDecay.ResetAfterIdle, 5f), (heat.decay, heat.decaySeconds));
        var run = Char("axel_sr").counters.Single();
        Assert.AreEqual(("axel_s2", "axel_s2", CounterTrigger.OnHitTaken), (run.gainSkillId, run.milestoneSkillId, run.resetOn));
        var accel = Skill("axel_s2").effects[0];
        Assert.AreEqual(("accel_run", CounterMode.Linear, 0.06f), (accel.counterId, accel.counterMode, accel.counterCoeff));
        var m = Skill("semira_s1").passive.modifiers.Single();
        Assert.AreEqual((ModifierSource.Counter, StatKind.SkillPower, 0.04f, "heat"), (m.source, m.stat, m.value, m.counterId));
    }

    [Test]
    public void Counters_Gyra_NetTorque_ReadsRecentDistinctSkills_AndElektraDirectCurrentReadsAcStacks()
    {
        var g = Skill("gyra_s3").effects[0];
        Assert.AreEqual(("@recent", CounterMode.Linear, 0.15f, 0.2f, 5f), (g.counterId, g.counterMode, g.counterCoeff, g.milestoneCounterCoeff, g.counterWindow));
        var dc = Skill("elektra_s3").effects;
        Assert.AreEqual("target:elektra_s2:Dot:Atk", dc[0].counterId);
        Assert.IsTrue(dc[0].counterConsume);
        Assert.IsTrue(dc[1].requireCounterFull && dc[1].value == 0.8f, "최대 스택 폭발(공격력×0.8)");
        Assert.AreEqual(5, Skill("elektra_s2").effects[0].maxStacks);
    }

    // ════════════════════════════════════════════════════════════════════════
    // 물리 이관 5묶음(마지막): 세미라·에네르기아·글루온
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Batch5_Semira_DopingToggle_FormsAndStoryUnlockedBandSkill()
    {
        var c = Char("semira_sr");
        CollectionAssert.AreEqual(new[] { "N", "P" }, c.forms.Select(f => f.formId));
        Assert.AreEqual((CharacterRole.Dealer, CharacterRole.Supporter), (c.forms[0].role, c.forms[1].role));
        Assert.AreEqual((15, 30), (c.forms[0].baseStats.mp, c.forms[1].baseStats.mp));
        var z = Skill("semira_s_z");
        Assert.AreEqual(SkillKind.FormChange, z.skillType);
        CollectionAssert.AreEqual(new[] { "N", "P" }, z.formChange.sequence);
        Assert.AreEqual("StoryFlag:maxwell_sisters_secret_revealed", Skill("semira_s6").unlockCond);
        Assert.AreEqual(7, c.skills.Select(sk => sk.slot).Distinct().Count(), "슬롯 0~6");
        Assert.AreEqual(SkillEffectType.DamageTakenMult, Skill("semira_s2p").effects[1].type);
        Assert.AreEqual(TargetScope.SelfAndBench, Skill("semira_s5p").effects[0].target);
    }

    [Test]
    public void Batch5_Energia_HasFourAutoRules_MechanicalEnergy()
    {
        var c = Char("energia_sr");
        Assert.AreEqual(2750, c.baseStats.hp);
        Assert.AreEqual(4, c.autoRules.Length);
        Assert.AreEqual(0.7f, c.autoRules.Single(r => r.cond == FormAutoCond.SpeedRatioAtLeast).param);
        Assert.AreEqual(0.4f, c.autoRules.Single(r => r.cond == FormAutoCond.SpeedRatioBelow).param);
        Assert.AreEqual("Potential", c.autoRules.Single(r => r.cond == FormAutoCond.JumpApex).toForm);
        Assert.AreEqual("Kinetic", c.autoRules.Single(r => r.cond == FormAutoCond.JumpFalling).toForm);
        Assert.IsTrue(c.autoRules.Where(r => r.cond == FormAutoCond.JumpApex || r.cond == FormAutoCond.JumpFalling).All(r => r.priority > 1), "점프 덮어쓰기가 속도 규칙보다 우선");
        var pas = Skill("energia_s1").passive;
        Assert.AreEqual(PassiveTriggerType.OnFormChange, pas.trigger);
        CollectionAssert.AreEquivalent(new[] { "Kinetic", "Potential" }, pas.effects.Select(e => e.whenForm));
    }

    [Test]
    public void Batch5_Gluon_UR_SevenSlots_StoryAcquire_AndStunCleanse()
    {
        var c = Char("gluon_ur");
        Assert.AreEqual((Rarity.UR, CharacterRole.AllRounder, "quantum-revolution-army"), (c.rarity, c.role, c.country));
        Assert.AreEqual((2700, 27, 26, 32, 27), (c.baseStats.hp, c.baseStats.atk, c.baseStats.def, c.baseStats.spd, c.baseStats.mp));
        Assert.AreEqual("StoryFlag:newtonia_quantum_revolution_appeared", c.acquireCondition);
        CollectionAssert.AreEqual(new[] { 0, 1, 2, 3, 4, 5, 6 }, c.skills.Select(sk => sk.slot).OrderBy(x => x));
        Assert.AreEqual(2f, Skill("gluon_s6").buffDuration);
        Assert.IsTrue(Skill("gluon_s4").effects.Any(e => e.type == SkillEffectType.Stun && e.duration == 2f && e.milestoneDuration == 2.5f));
        Assert.IsTrue(Skill("gluon_s4").effects.Any(e => e.type == SkillEffectType.Cleanse && e.target == TargetScope.Self));
        Assert.AreEqual(-5f, Skill("gluon_s3").milestoneHalfAngleBonus);
    }

    // ════════════════════════════════════════════════════════════════════════
    // 교육 레이어 (character_codex.csv, 18-C)
    // ════════════════════════════════════════════════════════════════════════

    static readonly string[] Representative = { "forte_r", "lumiere_ssr", "massio_inersha_r", "chrono_sr" };
    static IEnumerable<CharacterDef> RepresentativeChars() => Load().characters.Where(c => Representative.Contains(c.id));

    [Test]
    public void Codex_AllRepresentativeCharactersHaveEducationContent()
    {
        foreach (var c in RepresentativeChars())
        {
            Assert.IsFalse(string.IsNullOrEmpty(c.basicExplanation), c.id + " basicExplanation");
            Assert.IsFalse(string.IsNullOrEmpty(c.advancedExplanation), c.id + " advancedExplanation");
            Assert.IsFalse(string.IsNullOrEmpty(c.realPrinciple), c.id + " realPrinciple");
            Assert.IsFalse(string.IsNullOrEmpty(c.sourceRef), c.id + " sourceRef");
            Assert.GreaterOrEqual(c.conceptQuestions.Length, 1, c.id + " 개념 문제");
            foreach (var q in c.conceptQuestions)
            {
                Assert.GreaterOrEqual(q.choices.Length, 2);
                Assert.That(q.answerIndex, Is.InRange(0, q.choices.Length - 1));
            }
            Assert.AreEqual(1, c.affinityQuestions.Length, c.id + " 호감도 질문");
            Assert.AreEqual(2, c.affinityQuestions[0].choices.Length, "호감도 질문은 2지선다");
        }
    }

    [Test]
    public void Codex_ForteHasTwoQuestions_AndAnswersPointAtTheRightChoices()
    {
        var forte = Char("forte_r");
        Assert.AreEqual(2, forte.conceptQuestions.Length);
        StringAssert.Contains("서로 다른 물체", forte.conceptQuestions[0].choices[forte.conceptQuestions[0].answerIndex]);
        Assert.AreEqual("마찰력", forte.conceptQuestions[1].choices[forte.conceptQuestions[1].answerIndex]);

        var lum = Char("lumiere_ssr");
        StringAssert.Contains("진동수", lum.conceptQuestions[0].choices[lum.conceptQuestions[0].answerIndex]);
        var mas = Char("massio_inersha_r");
        StringAssert.Contains("관성", mas.conceptQuestions[0].choices[mas.conceptQuestions[0].answerIndex]);
        var chr = Char("chrono_sr");
        StringAssert.Contains("더 느리게", chr.conceptQuestions[0].choices[chr.conceptQuestions[0].answerIndex]);
    }

    [Test]
    public void Codex_ShippedContentWorksEndToEnd_ThroughCodexConcept()
    {
        var def = Char("massio_inersha_r");
        var owned = new OwnedCharacter { id = def.id };
        Assert.IsFalse(CodexConcept.IsAdvancedOpen(def, owned));
        Assert.IsFalse(CodexConcept.TryAnswer(def, owned, 0, 0), "오답(승객에게 앞쪽 힘)");
        Assert.IsTrue(CodexConcept.TryAnswer(def, owned, 0, def.conceptQuestions[0].answerIndex));
        Assert.IsTrue(owned.advancedCodexUnlocked);
    }

    [Test]
    public void Codex_AffinityPick_IsExactlyOneOfTheTwoChoices()
    {
        foreach (var c in RepresentativeChars())
            Assert.IsTrue(c.affinityQuestions[0].IsConceptPick(0) ^ c.affinityQuestions[0].IsConceptPick(1), c.id);
        Assert.AreEqual(0, Char("lumiere_ssr").affinityQuestions[0].conceptPick, "둘 다 맞다 = 첫 번째 선택지");
    }

    // ════════════════════════════════════════════════════════════════════════
    // 포르테(힘) — 문서 대조
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Forte_CatalogAndSkillsMatchDoc()
    {
        var c = Char("forte_r");
        Assert.AreEqual("포르테", c.nameKo);
        Assert.AreEqual(Rarity.R, c.rarity);
        Assert.AreEqual(CharacterRole.Tanker, c.role);
        Assert.AreEqual(Gender.Male, c.gender);
        Assert.AreEqual("newton-empire", c.country);
        Assert.AreEqual(2975, c.baseStats.hp);
        Assert.AreEqual(14, c.baseStats.atk);
        Assert.AreEqual(26, c.baseStats.def);
        Assert.AreEqual(9, c.baseStats.spd);
        Assert.AreEqual(13, c.baseStats.mp);
        CollectionAssert.AreEqual(new[] { 0, 1, 2, 3, 4, 5, 6 }, c.skills.Select(s => s.slot).ToArray());
    }

    [Test]
    public void Forte_Friction_DamagePlusSlow_WithMilestone()
    {
        var s = Skill("forte_s1");
        Assert.AreEqual(5, s.mpCost);
        Assert.AreEqual(7f, s.cooldown);
        Assert.AreEqual(3f, s.range);
        Assert.AreEqual(45f, s.halfAngle);
        var fx = s.effects;
        Assert.AreEqual(SkillEffectType.Damage, fx[0].type);
        Assert.AreEqual(0.8f, fx[0].value, 0.0001f);
        Assert.AreEqual(SkillEffectType.Slow, fx[1].type);
        Assert.AreEqual(0.7f, fx[1].value, 0.0001f, "이동속도 −30%");
        Assert.AreEqual(4f, fx[1].duration);
        Assert.AreEqual(6f, fx[1].milestoneDuration, "Lv.3 지속시간 4→6초");
    }

    [Test]
    public void Forte_ElasticLine_And_GravitationPull()
    {
        var line = Skill("forte_s4");
        Assert.AreEqual(SkillShape.Line, line.shape);
        Assert.AreEqual(5f, line.range);
        Assert.AreEqual(0.6f, line.lineWidth, 0.0001f);
        Assert.AreEqual(2f, line.effects[0].value);
        Assert.AreEqual(2.5f, line.effects[0].milestoneValue, "Lv.3 위력 2.0→2.5");

        var grav = Skill("forte_s5");
        Assert.AreEqual(SkillShape.Circle, grav.shape);
        Assert.AreEqual(4f, grav.radius);
        Assert.IsTrue(grav.effects.Any(e => e.type == SkillEffectType.Pull));
        Assert.AreEqual(1f, grav.milestoneRangeBonus, "Lv.3 반경 4→5");

        var buoy = Skill("forte_s6");
        Assert.AreEqual(SkillEffectType.Launch, buoy.effects[0].type, "부력 = 띄우기(스턴 + 연출)");
        Assert.AreEqual(1.5f, buoy.effects[0].value, "띄우는 높이 1.5m");
        Assert.AreEqual(2f, buoy.effects[0].duration);
        Assert.AreEqual(2.5f, buoy.effects[0].milestoneDuration);

        Assert.AreEqual(3f, line.dashDistance, "탄성력 돌진 3m");
        Assert.AreEqual(0.15f, line.dashTime, 0.0001f);
        Assert.AreEqual(0f, grav.dashDistance, "다른 스킬은 돌진 없음");
    }

    // ════════════════════════════════════════════════════════════════════════
    // 스키마 갭 해소 데이터 (설계도 18 §8-5 #3·4·6·7)
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Gap_Lumiere_Radiation_AutoSwitchesToShortWaveWithin3m()
    {
        var rad = Skill("lumiere_s2w");
        Assert.AreEqual(3f, rad.autoSwitchDistance);
        Assert.AreEqual(SkillEffectKind.Strike, rad.altEffectKind, "단파는 단일 대상");
        Assert.AreEqual(3f, rad.altRange);
        Assert.AreEqual(40f, rad.altHalfAngle);
        Assert.AreEqual(1.6f, rad.altDamageMultiplier, 0.0001f);
        Assert.AreEqual(SkillEffectKind.Aoe, rad.effectKind, "장파는 기본 광역");
    }

    [Test]
    public void Gap_Lumiere_Refraction_UsesAccuracyNotAttack()
    {
        var e = Skill("lumiere_s1w").effects[0];
        Assert.AreEqual(SkillEffectType.StatDebuff, e.type);
        Assert.AreEqual(StatKind.Accuracy, e.stat);
        Assert.AreEqual(0.8f, e.value, 0.0001f);
    }

    [Test]
    public void Gap_Lumiere_LightSpeedInvariance_IsSlowImmune()
    {
        var m = Skill("lumiere_s5p").passive.modifiers;
        Assert.AreEqual(1, m.Length);
        Assert.IsTrue(m[0].immuneToSlow);
        Assert.AreEqual(1.1f, m[0].value, 0.0001f, "이동속도 +10% 유지");
    }

    [Test]
    public void Gap_Massio_GreatBladeStrike_CooldownDropsAtLevel3()
    {
        var s = Skill("massio_inersha_s3");
        Assert.AreEqual(0.6f, SkillScaling.EffectiveCooldown(s, 1), 0.0001f);
        Assert.AreEqual(0.4f, SkillScaling.EffectiveCooldown(s, 3), 0.0001f);
    }

    [Test]
    public void Forte_ActionReaction_FiresKnockbackOnAttacker()
    {
        var c = MakeCombat("forte_r", "forte_s3");
        var fires = new List<PassiveFire>();
        c.PassiveFired += f => fires.Add(f);
        c.TakeHit(10);
        Assert.AreEqual(1, fires.Count);
        Assert.AreEqual(SkillEffectType.Knockback, fires[0].effect.type);
        Assert.AreEqual(TargetScope.Attacker, fires[0].effect.target);
        Assert.AreEqual(2f, fires[0].value);
    }

    [Test]
    public void Forte_OnlyBasicAttackIsUnlockedAtStart()
    {
        var c = MakeCombat("forte_r");
        Assert.IsTrue(c.IsUnlocked(0));
        for (int i = 1; i < c.SkillCount; i++) Assert.IsFalse(c.IsUnlocked(i), $"slot {c.SlotOf(i)}");
    }

    // ════════════════════════════════════════════════════════════════════════
    // 루미에르 — 수동 토글 폼
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Lumiere_FormsAndStatsMatchDoc()
    {
        var c = Char("lumiere_ssr");
        Assert.AreEqual(2, c.forms.Length);
        var p = c.forms.Single(f => f.formId == "Particle");
        var w = c.forms.Single(f => f.formId == "Wave");
        Assert.IsTrue(p.isDefault);
        Assert.AreEqual(CharacterRole.Dealer, p.role);
        Assert.AreEqual(Gender.Male, p.gender);
        Assert.AreEqual(35, p.baseStats.atk);
        Assert.AreEqual(CharacterRole.Supporter, w.role);
        Assert.AreEqual(Gender.Female, w.gender);
        Assert.AreEqual(30, w.baseStats.mp);
        Assert.AreEqual(2000, p.baseStats.hp);
        Assert.AreEqual(2000, w.baseStats.hp, "hp는 폼 공통");
    }

    [Test]
    public void Lumiere_ZKeyTogglesForm_AndSlotResolutionFollowsForm()
    {
        var c = MakeCombat("lumiere_ssr");
        Assert.AreEqual("Particle", c.CurrentFormId);
        Assert.AreEqual("lumiere_s1p", c.SkillAt(c.IndexForSlot(1)).id, "입자성의 R = 광전효과");
        Assert.AreEqual("lumiere_s2p", c.SkillAt(c.IndexForSlot(2)).id);

        Assert.GreaterOrEqual(c.TryFormChange(0, false), 0, "Z = 이중성");
        Assert.AreEqual("Wave", c.CurrentFormId);
        Assert.AreEqual("lumiere_s1w", c.SkillAt(c.IndexForSlot(1)).id, "파동성의 R = 굴절");
        Assert.AreEqual("lumiere_s2w", c.SkillAt(c.IndexForSlot(2)).id);
        Assert.AreEqual(CharacterRole.Supporter, c.CurrentRole);
    }

    [Test]
    public void Lumiere_PhotoelectricEffect_LineDamagePlusOneSecondStun()
    {
        var s = Skill("lumiere_s1p");
        Assert.AreEqual(SkillShape.Line, s.shape);
        Assert.AreEqual(5f, s.range);
        Assert.AreEqual(0.5f, s.lineWidth, 0.0001f);
        Assert.AreEqual("Particle", s.formReq);
        Assert.AreEqual(1.5f, s.effects[0].value);
        Assert.AreEqual(SkillEffectType.Stun, s.effects[1].type);
        Assert.AreEqual(1f, s.effects[1].duration);
        Assert.AreEqual(1.5f, s.effects[1].milestoneDuration, "마비시간 +0.5초");
    }

    [Test]
    public void Lumiere_Interference_HalvesDamageTaken_DoublesDamageDealt_OnlyInWaveForm()
    {
        var c = MakeCombat("lumiere_ssr", "lumiere_s4w", "lumiere_s0");
        Assert.AreEqual(1f, c.StatMult(StatKind.DamageTaken), 0.0001f, "입자성에서는 간섭 없음");
        c.TryFormChange(0, false);
        Assert.AreEqual(0.5f, c.StatMult(StatKind.DamageTaken), 0.0001f);
        Assert.AreEqual(2f, c.HitMultiplier(false), 0.0001f);
    }

    [Test]
    public void Lumiere_Quantization_NeedsStoryFlagCondition_AndConsumesAtFourStacks()
    {
        var s = Skill("lumiere_s4p");
        Assert.AreEqual("StoryFlag:newtonia_quantum_revolution_appeared", s.unlockCond);
        Assert.AreEqual(SkillUnlockConditionType.StoryFlag, SkillUnlockCondition.Parse(s.unlockCond).type);

        var c = MakeCombat("lumiere_ssr", "lumiere_s4p");
        for (int a = 1; a <= 4; a++) c.NotifyHits(new List<HitInfo> { new HitInfo { actionId = a, damage = 5 } }, false);
        Assert.AreEqual(2.5f, c.HitMultiplier(false), 0.0001f, "4스택 → 다음 타격 ×2.5");
    }

    [Test]
    public void Lumiere_Compton_AndDoppler_AreWiredCorrectly()
    {
        var c = MakeCombat("lumiere_ssr", "lumiere_s3p");
        var fires = new List<PassiveFire>();
        c.PassiveFired += f => fires.Add(f);
        c.NotifyHits(new List<HitInfo> { new HitInfo { actionId = 1, damage = 5 }, new HitInfo { actionId = 1, damage = 5 } }, false);
        Assert.AreEqual(2, fires.Count, "적중한 대상마다");
        Assert.AreEqual(1f, fires[0].effect.areaRadius);
        Assert.AreEqual(0.5f, fires[0].value, 0.0001f);

        var d = Skill("lumiere_s5w").passive;
        Assert.AreEqual(PassiveFormulaId.Doppler, d.formula);
        Assert.AreEqual(2000f, d.value);
        Assert.AreEqual(PassiveTriggerType.TargetMoving, d.trigger);
    }

    // ════════════════════════════════════════════════════════════════════════
    // 마시오 & 이네르셔 — 자동 폼
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Massio_FormsAutoRulesAndSlotsMatchDoc()
    {
        var c = Char("massio_inersha_r");
        Assert.AreEqual(3300, c.forms.Single(f => f.formId == "Mass").baseStats.hp);
        Assert.AreEqual(1700, c.forms.Single(f => f.formId == "Inertia").baseStats.hp, "hp는 폼별 독립");
        Assert.IsTrue(c.forms.Single(f => f.formId == "Mass").isDefault);
        Assert.AreEqual(2, c.autoRules.Length);
        Assert.AreEqual(FormAutoCond.IdleFor, c.autoRules[0].cond);
        Assert.AreEqual(2f, c.autoRules[0].param);
        Assert.AreEqual("Mass", c.autoRules[0].toForm);
        Assert.AreEqual(FormAutoCond.MovingFor, c.autoRules[1].cond);
        Assert.AreEqual("Inertia", c.autoRules[1].toForm);
    }

    [Test]
    public void Massio_AutoSwitchesAfterTwoSeconds_CarriesHpPercent_AndBasicAttackFollowsForm()
    {
        var c = MakeCombat("massio_inersha_r");
        Assert.AreEqual("Mass", c.CurrentFormId);
        Assert.AreEqual("massio_inersha_s0", c.SkillAt(c.IndexForSlot(0)).id, "마시오의 Q = 대검 베기");
        c.Damage(2975 - 40);                                          // 40 / 2975

        c.TickForm(1f, new CombatMotionState { isMoving = true });
        Assert.AreEqual("Mass", c.CurrentFormId, "이동 1초는 아직");
        c.TickForm(1.1f, new CombatMotionState { isMoving = true });
        Assert.AreEqual("Inertia", c.CurrentFormId, "이동 2초 → 이네르셔");
        Assert.AreEqual(23, c.Hp, "문서 예시: 40/2975 → 약 23");
        Assert.AreEqual("massio_inersha_s3", c.SkillAt(c.IndexForSlot(0)).id, "이네르셔의 Q = 대도 강타");

        var spec = BasicAttack.Resolve(c, 2.2f, 60f, 0.5f);
        Assert.AreEqual(1.8f, spec.range, 0.0001f);
        Assert.AreEqual(40f, spec.halfAngle, 0.0001f);
        Assert.AreEqual(0.6f, spec.cooldown, 0.0001f);
    }

    [Test]
    public void Massio_StaticInertia_GivesMassFormDefenseAndEnemyAura()
    {
        var c = MakeCombat("massio_inersha_r", "massio_inersha_s1");
        Assert.AreEqual(31, c.Def, "def 26 × 1.2");
        Assert.AreEqual(0.9f, c.MoveSpeedMultiplier, 0.0001f);
        var auras = c.EnemyAuras().ToList();
        Assert.AreEqual(1, auras.Count);
        Assert.AreEqual(6f, auras[0].radius);
        Assert.AreEqual(0.85f, auras[0].value, 0.0001f);
    }

    [Test]
    public void Massio_MassConservation_HalvesDamageTakenForFiveSeconds()
    {
        var s = Skill("massio_inersha_s2");
        Assert.AreEqual(SkillEffectType.DamageTakenMult, s.effects[0].type);
        Assert.AreEqual(0.5f, s.effects[0].value);
        Assert.AreEqual(5f, s.effects[0].duration);
        Assert.AreEqual(7f, s.effects[0].milestoneDuration);
    }

    [Test]
    public void Massio_InertiaForce_UsesHighSpeedTag()
    {
        var s = Skill("massio_inersha_s5");
        CollectionAssert.AreEqual(new[] { "고속" }, s.strengthTags);
        Assert.AreEqual("Inertia", s.formReq);
        Assert.IsNotNull(TagRuleTable.Current.Find("고속"));
    }

    // ════════════════════════════════════════════════════════════════════════
    // 크로노 — 타격 공식·파티 존재
    // ════════════════════════════════════════════════════════════════════════

    [Test]
    public void Chrono_BasicSkillsMatchDoc()
    {
        var c = Char("chrono_sr");
        Assert.AreEqual(CharacterRole.Supporter, c.role);
        Assert.AreEqual(2000, c.baseStats.hp);
        var q = Skill("chrono_s0");
        Assert.IsTrue(q.startUnlocked);
        Assert.AreEqual(0.8f, q.damageMultiplier);
        Assert.AreEqual(1, q.milestoneExtraTargets);
        Assert.AreEqual(2f, Skill("chrono_s2").damageMultiplier);
        Assert.AreEqual(15f, Skill("chrono_s2").milestoneHalfAngleBonus);
    }

    [Test]
    public void Chrono_TimeDilation_UsesLorentzWithC2000()
    {
        var p = Skill("chrono_s3").passive;
        Assert.AreEqual(PassiveTriggerType.TargetMoving, p.trigger);
        Assert.AreEqual(PassiveFormulaId.Lorentz, p.formula);
        Assert.AreEqual(2000f, p.value);
    }

    [Test]
    public void Chrono_ProperTime_SpeedsUpCooldownsForTheWholeParty_IncludingBench()
    {
        var chrono = MakeCombat("chrono_sr", "chrono_s4");
        var other  = MakeCombat("forte_r");
        var party  = new Party(new[] { other, chrono });             // 크로노는 대기
        other.StartCooldown(0, 10f);
        party.Tick(2f);
        Assert.AreEqual(10f - 2f * 1.1765f, other.CooldownRemaining(0), 0.01f, "쿨타임 −15%(진행 배율 1/0.85)");
    }
}
