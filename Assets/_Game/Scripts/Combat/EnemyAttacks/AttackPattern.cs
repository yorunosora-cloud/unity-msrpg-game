using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

/// <summary>
/// 한 시전의 여러 타격이 겹쳐도 한 번만 맞게 하는 묶음. interval 초 안에는 다시 맞지 않는다
/// (즉발형은 무한대 = 시전당 1회, 지속 장판은 틱 간격).
/// </summary>
public class HitGroup
{
    readonly float _interval;
    float _last = float.NegativeInfinity;
    public HitGroup(float interval = float.PositiveInfinity) { _interval = interval; }
    public bool TryHit(float now)
    {
        if (now - _last < _interval) return false;
        _last = now;
        return true;
    }
}

/// <summary>패턴의 한 조각: delay초 뒤 도형 하나(Spec) 또는 탄 하나(IsShot).</summary>
public struct PatternStep
{
    public float Delay;
    public bool IsShot;
    public TelegraphSpec Spec;
    public Vector3 From, Dir;
    public float SizeScale, RangeScale;
    public bool Harmless;
}

public struct PatternContext
{
    public Vector3 Origin, Target, Dir;   // 시전자, 목표 지점, 시전 방향(수평 단위)
    public EnemyAttackDef Attack;
    public int Damage;
    public float Warn;
    public int Cast;                      // 이 공격을 몇 번째 쓰는가(0부터)
    public int BonusShots;
    public Func<float> Roll;              // 0~1
}

/// <summary>enemy_attacks.csv의 pattern 열 해석 (설계도 24 P7). 순수 계산.</summary>
public static class AttackPattern
{
    public const float SequenceInterval = 0.4f;
    public const float PreviewSeconds = 1.5f;   // 연속 발동은 첫 타 전에 전체 순서를 보여 준다(24번)

    /// <summary>실행기가 직접 처리하는 패턴(도형 목록을 만들지 않는다).</summary>
    public static readonly string[] RunnerPatterns = { "Repeat", "Halving", "Echo", "Gather", "Lengthen" };

    public static readonly string[] ShapePatterns =
    {
        "Parallel", "Lanes", "Cross", "LShape", "Return", "Half", "Narrow", "Variable", "Ring", "Lobes", "Chain", "Waves",
        "InOut", "Pair", "Mirror", "Swap", "Grid", "Intersect", "Layers", "Rungs",
    };
    public static readonly string[] ShotPatterns = { "Fan", "Counts", "Fork", "Sides", "Nested", "Feathers", "Timed" };

    public static string NameOf(string pattern) => string.IsNullOrEmpty(pattern) ? "" : pattern.Split(':')[0];

    static float Num(string[] p, int i, float def)
        => p.Length > i && float.TryParse(p[i], NumberStyles.Float, CultureInfo.InvariantCulture, out float v) ? v : def;

    static Vector3 Right(Vector3 f) => new Vector3(f.z, 0f, -f.x);
    static Vector3 Turn(Vector3 f, float deg) => Quaternion.Euler(0f, deg, 0f) * f;

    public static List<PatternStep> Build(string pattern, PatternContext c)
    {
        var steps = new List<PatternStep>();
        var p = (pattern ?? "").Split(':');
        var a = c.Attack;
        var dir = c.Dir.sqrMagnitude > 1e-6f ? c.Dir.normalized : Vector3.forward;
        var right = Right(dir);
        float r = a.Radius > 0f ? a.Radius : 1.2f;
        float len = a.Length > 0f ? a.Length : 8f;
        float wid = a.Width > 0f ? a.Width : 0.8f;
        var roll = c.Roll ?? (() => 0.5f);

        TelegraphSpec Circle(Vector3 at, float radius) => new TelegraphSpec(TelegraphShape.Circle) { Origin = at, Radius = radius };
        TelegraphSpec Line(Vector3 from, Vector3 d, float length, float width)
            => new TelegraphSpec(TelegraphShape.Line) { Origin = from, Direction = d, Length = length, Width = width };
        void Add(TelegraphSpec s, float delay = 0f) => steps.Add(new PatternStep { Spec = s, Delay = delay, SizeScale = 1f, RangeScale = 1f });
        void Shot(Vector3 from, Vector3 d, float delay = 0f, float size = 1f, bool harmless = false, float range = 1f)
            => steps.Add(new PatternStep { IsShot = true, From = from, Dir = d, Delay = delay, SizeScale = size, Harmless = harmless, RangeScale = range });
        void Fan(int n, float angle)
        {
            // 짝수 개면 반 칸 돌려 한 발은 항상 목표를 향하게 한다(가만히 서 있으면 맞는다)
            float step = n > 1 ? angle / (n - 1) : 0f, shift = n % 2 == 0 ? step * 0.5f : 0f;
            for (int i = 0; i < n; i++) Shot(c.Origin, n == 1 ? dir : Turn(dir, -angle * 0.5f + step * i + shift));
        }

        switch (p[0])
        {
            // ── 탄 ──
            case "Fan":
                Fan(Mathf.Max(1, (int)Num(p, 1, 3) + c.BonusShots), Num(p, 2, 60f));
                break;
            case "Counts":   // Counts:1/2/3 — 시전마다 개수가 순서대로
            {
                var list = p.Length > 1 ? p[1].Split('/') : new[] { "1", "2", "3" };
                int n = Mathf.Max(1, (int)Num(list, c.Cast % list.Length, 1)) + c.BonusShots;
                Fan(n, Mathf.Min(90f, 20f * (n - 1)));
                break;
            }
            case "Fork":     // 절반 지점에서 둘로 갈라짐
            {
                float speed = a.Speed > 0f ? a.Speed : 7f, range = a.Length > 0f ? a.Length : 10f;
                Shot(c.Origin, dir, range: 0.5f);
                var mid = c.Origin + dir * (range * 0.5f);
                Shot(mid, Turn(dir, -30f), range * 0.5f / speed, 0.8f, range: 0.5f);
                Shot(mid, Turn(dir, 30f), range * 0.5f / speed, 0.8f, range: 0.5f);
                break;
            }
            case "Sides":    // 목표 좌우에서 같은 거리로 두 번
                for (int k = 0; k < 2; k++)
                {
                    Shot(c.Target + right * 5f, -right, k * 0.6f);
                    Shot(c.Target - right * 5f, right, k * 0.6f);
                }
                break;
            case "Nested":   // 큰 탄 뒤에 작은 탄
                Shot(c.Origin, dir, 0f, 2f);
                Shot(c.Origin, dir, 0.3f, 0.7f);
                break;
            case "Feathers": // 번갈아 해로운/무해한 깃
            {
                int n = Mathf.Max(2, (int)Num(p, 1, 5));
                for (int i = 0; i < n; i++) Shot(c.Origin, Turn(dir, -40f + 80f * i / (n - 1)), 0f, 1f, i % 2 == 1);
                break;
            }
            case "Timed":    // Timed:0.2/0.3/0.5/0.7 — 지정 간격으로 차례로
            {
                var list = p.Length > 1 ? p[1].Split('/') : new[] { "0.2", "0.3", "0.5", "0.7" };
                float t = 0f;
                for (int i = 0; i < list.Length; i++) { Shot(c.Origin, dir, t); t += Num(list, i, 0.3f); }
                break;
            }

            // ── 선 ──
            case "Parallel":
            {
                int n = Mathf.Max(2, (int)Num(p, 1, 2)); float gap = Num(p, 2, 2f);
                for (int i = 0; i < n; i++) Add(Line(c.Origin + right * ((i - (n - 1) * 0.5f) * gap), dir, len, wid));
                break;
            }
            case "Lanes":    // 옆으로 늘어선 줄이 차례로. Lanes:n:gap:safeIndex(1부터, 0=없음)
            {
                int n = Mathf.Max(2, (int)Num(p, 1, 3)); float gap = Num(p, 2, 1.6f); int safe = (int)Num(p, 3, 0);
                int order = 0;
                for (int i = 0; i < n; i++)
                    if (i + 1 != safe) Add(Line(c.Origin + right * ((i - (n - 1) * 0.5f) * gap), dir, len, wid), order++ * SequenceInterval);
                break;
            }
            case "Cross":
                Add(Line(c.Target - Vector3.forward * (len * 0.5f), Vector3.forward, len, wid));
                Add(Line(c.Target - Vector3.right * (len * 0.5f), Vector3.right, len, wid));
                break;
            case "LShape":
            {
                float arm = len * 0.5f;
                Add(Line(c.Origin, dir, arm, wid));
                Add(Line(c.Origin + dir * arm, right * (roll() < 0.5f ? -1f : 1f), arm, wid));
                break;
            }
            case "Return":   // 나갔다가 돌아옴
                Add(Line(c.Origin, dir, len, wid));
                Add(Line(c.Origin + dir * len, -dir, len, wid), 0.8f);
                break;
            case "Half":     // 왼쪽/오른쪽 중 한쪽만
                Add(Line(c.Origin + right * (roll() < 0.5f ? -2f : 2f), dir, len, 4f));
                break;
            case "Narrow":   // 폭을 반씩 좁혀 가며
            {
                int n = Mathf.Max(2, (int)Num(p, 1, 3)); float w = 4f;
                for (int i = 0; i < n; i++, w *= 0.5f) Add(Line(c.Origin, dir, len, w), i * SequenceInterval * 2f);
                break;
            }
            case "Variable": // 무작위 길이(예고에 그대로 보임)
                Add(Line(c.Origin, dir, len * (0.5f + 0.5f * Mathf.Floor(roll() * 3f)), wid));
                break;
            case "Rungs":    // 진행 방향에 가로놓인 선들
            {
                int n = Mathf.Max(2, (int)Num(p, 1, 4));
                for (int i = 0; i < n; i++) Add(Line(c.Origin + dir * (1.2f * (i + 1)) - right * 1.5f, right, 3f, 0.6f));
                break;
            }

            // ── 원 ──
            case "Ring":     // 안쪽이 안전한 고리. Ring:안쪽비율
            {
                var s = Circle(c.Origin, r); s.InnerRadius = r * Mathf.Clamp01(Num(p, 1, 0.5f));
                Add(s);
                break;
            }
            case "Lobes":    // 가운데를 비우고 둘레에 n개
            {
                int n = Mathf.Max(2, (int)Num(p, 1, 2));
                for (int i = 0; i < n; i++) Add(Circle(c.Target + Turn(right, 360f * i / n) * (r * 1.3f), r));
                break;
            }
            case "Chain":    // 시전자에서 목표 쪽으로 차례로. Chain:n:끊긴칸(1부터)
            {
                int n = Mathf.Max(2, (int)Num(p, 1, 5)), gap = (int)Num(p, 2, 0);
                for (int i = 0; i < n; i++)
                    if (i + 1 != gap) Add(Circle(c.Origin + dir * (r * 1.6f * (i + 1)), r), i * SequenceInterval);
                break;
            }
            case "Waves":    // 같은 자리에서 반경이 factor배씩. Waves:n:factor
            {
                int n = Mathf.Max(2, (int)Num(p, 1, 3)); float f = Num(p, 2, 1.5f), cur = r;
                for (int i = 0; i < n; i++, cur *= f) Add(Circle(c.Origin, cur), i * SequenceInterval * 2f);
                break;
            }
            case "InOut":    // 안쪽 → 바깥 고리
            {
                Add(Circle(c.Target, r));
                var ring = Circle(c.Target, r * 2f); ring.InnerRadius = r;
                Add(ring, 1f);
                break;
            }
            case "Layers":   // 안에서 바깥으로 층별
            {
                int n = Mathf.Max(2, (int)Num(p, 1, 3));
                for (int i = 0; i < n; i++)
                {
                    var s = Circle(c.Target, r * (i + 1) / n * 1.5f); s.InnerRadius = r * i / n * 1.5f;
                    Add(s, i * SequenceInterval);
                }
                break;
            }
            case "Pair":
                Add(Circle(c.Target - right * r, r));
                Add(Circle(c.Target + right * r, r));
                break;
            case "Mirror":   // 시전자를 중심으로 대칭인 두 곳
                Add(Circle(c.Target, r));
                Add(Circle(c.Origin * 2f - c.Target, r));
                break;
            case "Swap":     // 예고 중간에 위치가 바뀜
            {
                var s = Circle(c.Target + right * (r * 2f), r); s.MoveTo = c.Target; s.Moves = true;
                Add(s);
                break;
            }
            case "Intersect": // 두 원이 겹친 부분만
            {
                var s = Circle(c.Target - right * (r * 0.5f), r); s.RequireSecond = true; s.Second = c.Target + right * (r * 0.5f);
                Add(s);
                break;
            }
            case "Grid":     // 3×3 칸(번호 1~9). Grid:Diag|Seq|SafeLast|Primes|Even|Geom|OneSafe
            {
                const float cell = 2f;
                TelegraphSpec Cell(int n)
                {
                    int i = n - 1;
                    var center = c.Target + new Vector3((i % 3 - 1) * cell, 0f, (1 - i / 3) * cell);
                    return Line(center - Vector3.forward * (cell * 0.5f), Vector3.forward, cell, cell * 0.95f);
                }
                void Group(float delay, params int[] cells) { foreach (var n in cells) Add(Cell(n), delay); }
                switch (p.Length > 1 ? p[1] : "Seq")
                {
                    case "Diag":     Group(0f, 1); Group(0.4f, 5); Group(0.8f, 9); Group(1.2f, 3); Group(1.6f, 7); break;
                    case "SafeLast": Group(0f, 1, 2, 3, 4, 5, 6, 7, 8); break;
                    case "Primes":   Group(0f, 4, 6, 8); Group(0.8f, 9); break;          // 2의 배수 → 3의 배수, 소수·1은 안전
                    case "Even":     Group(0f, 2, 4, 6, 8); break;                      // 홀수 칸 안전
                    case "Geom":     Group(0f, 1); Group(0.4f, 2, 3); Group(0.8f, 4, 5, 6, 7); break;   // 1·2·4
                    case "OneSafe":
                    {
                        int safe = 1 + Mathf.Min(8, (int)(roll() * 9f));
                        for (int n = 1; n <= 9; n++) if (n != safe) Add(Cell(n));
                        break;
                    }
                    default:         for (int n = 1; n <= 9; n++) Add(Cell(n), (n - 1) * 0.25f); break;
                }
                break;
            }
        }

        // 공통 값 채우기
        var group = new HitGroup(a.Form == AttackForm.Zone ? 0.45f : float.PositiveInfinity);
        float previewShift = 0f;
        var distinct = new HashSet<float>();
        foreach (var s in steps) if (!s.IsShot) distinct.Add(s.Delay);
        if (distinct.Count >= 3) previewShift = PreviewSeconds;

        for (int i = 0; i < steps.Count; i++)
        {
            var s = steps[i];
            if (s.IsShot) { s.Delay += c.Warn; }
            else
            {
                var spec = s.Spec;
                spec.WarnTime = c.Warn;
                spec.Damage = c.Damage;
                spec.Effects = a.Effects;
                spec.DisplaceDistance = 3f;
                spec.Group = group;
                if (a.Form == AttackForm.Zone) spec.ZoneDuration = a.Duration > 0f ? a.Duration : EnemyAttackDef.ZoneDefaultDuration;
                s.Spec = spec;
                s.Delay += previewShift;
            }
            steps[i] = s;
        }

        if (previewShift > 0f)
        {
            int n = steps.Count;
            for (int i = 0; i < n; i++)
            {
                if (steps[i].IsShot) continue;
                var ghost = steps[i].Spec;
                ghost.Damage = 0; ghost.Effects = HitEffect.None; ghost.ZoneDuration = 0f; ghost.WarnTime = PreviewSeconds; ghost.Group = null;
                steps.Add(new PatternStep { Spec = ghost, Delay = 0f, SizeScale = 1f, RangeScale = 1f });
            }
        }
        return steps;
    }
}
