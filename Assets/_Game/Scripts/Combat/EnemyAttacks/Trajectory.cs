using UnityEngine;

/// <summary>탄·돌진의 궤적 (설계도 24 §3-8).</summary>
public enum TrajectoryKind { Straight, Accel, Curve, SCurve, Spiral, Ellipse, Bend90 }

/// <summary>궤적 계산 — 순수 함수. t초 뒤 발사점 기준 변위(수평).</summary>
public static class Trajectory
{
    const float CurveDegPerSec = 40f, SpiralDegPerSec = 180f, SCurveAmplitude = 1.2f;

    /// <summary>탄이 사라지기까지의 시간.</summary>
    public static float Lifetime(TrajectoryKind k, float speed, float range)
    {
        float baseT = range / Mathf.Max(0.01f, speed);
        return k == TrajectoryKind.Ellipse ? baseT * 2f : baseT;   // 타원은 갔다가 돌아온다
    }

    /// <param name="fwd">수평 단위 방향</param>
    /// <param name="bendSign">Bend90에서 꺾는 쪽: +1 오른쪽, −1 왼쪽</param>
    public static Vector3 Offset(TrajectoryKind k, Vector3 fwd, float speed, float range, float t, float bendSign = 1f)
    {
        Vector3 right = new Vector3(fwd.z, 0f, -fwd.x);
        float T = range / Mathf.Max(0.01f, speed);
        switch (k)
        {
            case TrajectoryKind.Accel:   // 절반 속도로 출발해 점점 빨라짐, T초에 사거리 도달
                return fwd * (speed * (0.5f * t + 0.5f * t * t / T));
            case TrajectoryKind.Curve:   // 오른쪽으로 일정하게 휨(전향력)
            {
                float w = CurveDegPerSec * Mathf.Deg2Rad;
                return (fwd * Mathf.Sin(w * t) + right * (1f - Mathf.Cos(w * t))) * (speed / w);
            }
            case TrajectoryKind.SCurve:
                return fwd * (speed * t) + right * (SCurveAmplitude * Mathf.Sin(2f * Mathf.PI * t / T));
            case TrajectoryKind.Spiral:  // 돌면서 바깥으로
                return Quaternion.Euler(0f, SpiralDegPerSec * t, 0f) * fwd * (speed * t * 0.6f);
            case TrajectoryKind.Ellipse:
            {
                float th = Mathf.PI * t / T;   // Lifetime(2T)에 한 바퀴
                return fwd * (range * 0.5f * (1f - Mathf.Cos(th))) + right * (range * 0.25f * Mathf.Sin(th));
            }
            case TrajectoryKind.Bend90:
            {
                float half = T * 0.5f;
                return t <= half ? fwd * (speed * t) : fwd * (speed * half) + right * (bendSign * speed * (t - half));
            }
            default:
                return fwd * (speed * t);
        }
    }
}
