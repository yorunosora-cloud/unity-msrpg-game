Shader "MSRPG/Silhouette"
{
    Properties { _BaseColor ("Color", Color) = (0.55, 0.65, 0.78, 1) }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            // 안개가 짙어지는 만큼 진짜 건물 위에 겹쳐 나타난다. 거리에서 갑자기 바뀌면
            // 안개에 묻힌 진짜 건물은 거의 안 보여서 랜드마크가 사라진 것처럼 튄다.
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Offset -1, -1
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
            CBUFFER_END

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float  depth      : TEXCOORD0;
            };

            Varyings vert (float4 positionOS : POSITION)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(positionOS.xyz);
                o.depth = o.positionCS.w;   // 카메라에서의 깊이(선형 안개와 같은 기준)
                return o;
            }

            half4 frag (Varyings i) : SV_Target
            {
                // unity_FogParams.zw: 선형 안개의 (남은 비율) = depth * z + w
                half fog = 1.0h - saturate(i.depth * unity_FogParams.z + unity_FogParams.w);
                return half4(_BaseColor.rgb, fog);
            }
            ENDHLSL
        }
    }
}
