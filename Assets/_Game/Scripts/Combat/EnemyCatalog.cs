using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

/// <summary>몬스터 도감 + 공격 데이터 (설계도 17 §3-4). 최초 접근 시 Resources/Data의 CSV를 읽어 캐시한다.</summary>
public static class EnemyCatalog
{
    static List<EnemyDef> _all;
    static Dictionary<string, EnemyDef> _byId;
    static Dictionary<string, List<EnemyAttackDef>> _attacks;

    public static IReadOnlyList<EnemyDef> All { get { Load(); return _all; } }

    public static EnemyDef Get(string id)
    {
        Load();
        return id != null && _byId.TryGetValue(id, out var d) ? d : null;
    }

    /// <summary>이 적의 공격 목록(없으면 빈 목록).</summary>
    public static IReadOnlyList<EnemyAttackDef> AttacksOf(string id)
    {
        Load();
        return id != null && _attacks.TryGetValue(id, out var list) ? list : (IReadOnlyList<EnemyAttackDef>)Array.Empty<EnemyAttackDef>();
    }

    public static IEnumerable<EnemyDef> ByContinent(Continent c) => All.Where(e => e.continent == c);
    public static IEnumerable<EnemyDef> ByNation(Continent c, string nation) => All.Where(e => e.continent == c && e.nation == nation);
    public static IEnumerable<EnemyDef> ByRegion(string region) => All.Where(e => e.region == region);
    public static IEnumerable<EnemyDef> ByTier(EnemyTier tier) => All.Where(e => e.tier == tier);

    static void Load()
    {
        if (_all != null) return;
        var report = new ImportReport();
        var catalog = Resources.Load<TextAsset>("Data/enemy_catalog");
        var attacks = Resources.Load<TextAsset>("Data/enemy_attacks");
        _all = EnemyCsvImporter.ParseCatalog(catalog != null ? catalog.text : "", report);
        _attacks = EnemyCsvImporter.ParseAttacks(attacks != null ? attacks.text : "", report);
        _byId = _all.ToDictionary(e => e.id);
        foreach (var e in report.Errors) Debug.LogError("[EnemyCatalog] " + e);
    }
}
