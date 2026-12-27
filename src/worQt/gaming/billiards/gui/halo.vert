//  Apache-2.0 license
//  Copyright (c) 2026 Asger Jon Vistisen
//
//  The glow round a pin's rings: hands the fragment shader where each
//  point of its ball is in the room and which way it faces.

VARYING vec3 haloPlace;
VARYING vec3 haloNormal;

void MAIN()
{
    haloPlace = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    haloNormal = NORMAL_MATRIX * NORMAL;
    POSITION = MODELVIEWPROJECTION_MATRIX * vec4(VERTEX, 1.0);
}
