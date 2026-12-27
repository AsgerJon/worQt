//  Apache-2.0 license
//  Copyright (c) 2026 Asger Jon Vistisen
//
//  The glow round a pin's rings: light added to what is behind it, most
//  where one looks through the middle of its ball and none at the edge,
//  so it has no edge to see from any side.

VARYING vec3 haloPlace;
VARYING vec3 haloNormal;

void MAIN()
{
    vec3 towards = normalize(CAMERA_POSITION - haloPlace);
    float deep = abs(dot(normalize(haloNormal), towards));
    FRAGCOLOR = vec4(haloColor * haloStrength * deep * deep * deep, 1.0);
}
