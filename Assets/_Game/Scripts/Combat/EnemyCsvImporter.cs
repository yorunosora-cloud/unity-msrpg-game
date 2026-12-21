using System;
using System.Collections.Generic;

/// <summary>enemy_catalog.csv · enemy_attacks.csv 파서 (설계도 17 §3, 24 §4). 순수 로직.</summary>
public static class EnemyCsvImporter
{
    public const string CatalogSheet = "enemy_catalog.csv";
    public const string AttackSheet  = "enemy_attacks.csv";

    public static List<EnemyDef> ParseCatalog(string text, ImportReport report)
    {
        var list = new List<EnemyDef>();
        var table = CsvTable.Parse(CatalogSheet, text, report);
        if (!table.RequireColumns(report, "id", "nameKo", "continent", "tier", "weakness", "maxHp", "def", "expReward")) return list;

        var seen = new HashSet<string>();
        foreach (var r in table.Rows)
        {
            string id = r.Str("id", required: true);
            r.Context = "id=" + id;
            if (id.Length == 0) continue;
            if (!seen.Add(id)) { r.Warn("id가 중복되어 이 행은 무시합니다"); continue; }

            var d = new EnemyDef
            {
                id = id,
                nameKo = r.Str("nameKo", required: true),
                continent = r.Enum("continent", Continent.Physics, true),
                nation = r.Str("nation"),
                region = r.Str("region"),
                regionKind = r.Enum("regionKind", RegionKind.Landmark),
                tier = r.Enum("tier", EnemyTier.Normal, true),
                family = r.Str("family"),
                grouping = r.Enum("grouping", Grouping.Solo),
                habitat = r.Str("habitat"),
                weakness = r.Enum("weakness", Continent.Physics, true),
                maxHp = r.Int("maxHp"),
                def = r.Int("def"),
                expReward = r.Int("expReward"),
                dropGold = r.Int("dropGold"),
                dropMaterialAmt = r.Int("dropMaterialAmt"),
                dropItems = r.List("dropItems"),
                iconPath = r.Str("iconPath"),
                modelPath = r.Str("modelPath"),
                descKo = r.Str("desc"),
                bossDefId = r.Str("bossDefId"),
            };

            var skills = new List<EnemySkillRef>();
            foreach (var s in r.List("skills"))
            {
                int colon = s.IndexOf(':');
                skills.Add(colon < 0 ? new EnemySkillRef { name = s, type = "" }
                                     : new EnemySkillRef { name = s.Substring(0, colon).Trim(), type = s.Substring(colon + 1).Trim() });
            }
            d.skills = skills.ToArray();
            list.Add(d);
        }
        return list;
    }

    /// <summary>적 id → 공격 목록(order 순).</summary>
    public static Dictionary<string, List<EnemyAttackDef>> ParseAttacks(string text, ImportReport report)
    {
        var map = new Dictionary<string, List<EnemyAttackDef>>();
        var table = CsvTable.Parse(AttackSheet, text, report);
        if (!table.RequireColumns(report, "enemyId", "attackName", "form", "damage", "warnSec", "cooldownSec")) return map;

        foreach (var r in table.Rows)
        {
            string id = r.Str("enemyId", required: true);
            r.Context = "enemyId=" + id;
            if (id.Length == 0) continue;

            var a = new EnemyAttackDef
            {
                AttackName = r.Str("attackName"),
                Grade = r.Str("grade"),
                Form = r.Enum("form", AttackForm.Strike, true),
                Order = r.Int("order", 1),
                Damage = r.Int("damage"),
                DamageType = r.Str("damageType", "Hit"),
                WarnSec = r.Float("warnSec", 0.8f),
                CooldownSec = r.Float("cooldownSec", 3f),
                Radius = r.Float("radius"),
                Width = r.Float("width"),
                Length = r.Float("length"),
                Angle = r.Float("angle"),
                Speed = r.Float("speed"),
                Duration = r.Float("duration"),
                Hits = r.Int("hits", 1),
                EffectCodes = r.Str("effects"),
                Note = r.Str("note"),
                Minion = r.Str("minion"),
                Pattern = r.Str("pattern"),
            };
            if (!map.TryGetValue(id, out var list)) map[id] = list = new List<EnemyAttackDef>();
            list.Add(a);
        }
        foreach (var list in map.Values) list.Sort((x, y) => x.Order.CompareTo(y.Order));
        return map;
    }
}
