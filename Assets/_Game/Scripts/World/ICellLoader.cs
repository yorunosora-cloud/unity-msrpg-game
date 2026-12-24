using System;

/// <summary>칸 씬을 불러오고 내리는 방법. 웹 버전은 이 구현만 바꾼다 (설계도 27).</summary>
public interface ICellLoader
{
    /// <summary>시작하지 못하면 false. 끝나면 done을 부른다.</summary>
    bool Load(string sceneName, Action done);
    bool Unload(string sceneName, Action done);
}
