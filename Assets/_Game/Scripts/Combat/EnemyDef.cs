/// <summary>적 급. Hidden = 히든 보스(설계도 25번).</summary>
public enum EnemyTier  { Normal, MiniBoss, Boss, Hidden }
public enum RegionKind { Landmark, MidZone }
public enum Grouping   { Swarm, Solo }

[System.Serializable]
public struct EnemySkillRef { public string name; public string type; }

/// <summary>enemy_catalog.csv 1행 (설계도 17 §3-3). 수치는 모두 Lv1 기준.</summary>
[System.Serializable]
public class EnemyDef
{
    public string     id;
    public string     nameKo;
    public Continent  continent;
    public string     nation;
    public string     region;
    public RegionKind regionKind;
    public EnemyTier  tier;
    public string     family;
    public Grouping   grouping;
    public string     habitat;

    public Continent  weakness;
    public int        maxHp;
    public int        def;
    public int        expReward;
    public EnemySkillRef[] skills = new EnemySkillRef[0];

    public int        dropGold;
    public int        dropMaterialAmt;
    public string[]   dropItems = new string[0];

    public string     iconPath;
    public string     modelPath;
    public string     descKo;
    public string     bossDefId;
}
