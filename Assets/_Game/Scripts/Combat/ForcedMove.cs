using UnityEngine;

/// <summary>결합 지속·펄스 추적(순수, 구현계획 23-D). interval초마다 펄스, duration초에 끝난다.</summary>
public class BindTracker
{
    float _duration, _interval, _elapsed;
    int   _pulsed;

    public bool Done { get; private set; } = true;

    public void Begin(float duration, float interval)
    {
        _duration = Mathf.Max(0f, duration); _interval = Mathf.Max(0.01f, interval);
        _elapsed = 0f; _pulsed = 0; Done = _duration <= 0f;
    }

    /// <summary>dt초 진행하고 이번에 발생한 펄스 수를 반환한다.</summary>
    public int Tick(float dt)
    {
        if (Done) return 0;
        _elapsed = Mathf.Min(_duration, _elapsed + dt);
        int total = Mathf.FloorToInt(_elapsed / _interval + 1e-4f);
        int fired = Mathf.Max(0, total - _pulsed);
        _pulsed = total;
        if (_elapsed >= _duration - 1e-5f) Done = true;
        return fired;
    }
}

/// <summary>플레이어 강제 이동 헬퍼. PlayerController가 있으면 그 API(CharacterController 안전), 없으면 transform 직접(테스트).</summary>
public static class ForcedMove
{
    /// <summary>수평 offset만큼 이동한다. time>0이면 그 시간에 걸쳐 대시, 0이면 즉시.</summary>
    public static void Move(Transform t, Vector3 offset, float time = 0.15f)
    {
        offset.y = 0f;
        if (t == null || offset.sqrMagnitude < 1e-6f) return;
        var pc = t.GetComponent<PlayerController>();
        if (pc != null && time > 0f) pc.StartDash(offset.normalized, offset.magnitude, time);
        else Teleport(t, t.position + offset);
    }

    public static void Teleport(Transform t, Vector3 position)
    {
        if (t == null) return;
        var pc = t.GetComponent<PlayerController>();
        if (pc != null) pc.TeleportTo(position);
        else t.position = position;
    }

    /// <summary>반경 안 임의 수평 오프셋. roll()을 2번 부른다: 각도 = r1×360°, 거리 = radius×√r2.</summary>
    public static Vector3 RandomOffset(float radius, System.Func<float> roll)
    {
        float ang = roll() * 360f * Mathf.Deg2Rad;
        float dist = radius * Mathf.Sqrt(Mathf.Clamp01(roll()));
        return new Vector3(Mathf.Sin(ang), 0f, Mathf.Cos(ang)) * dist;
    }
}
