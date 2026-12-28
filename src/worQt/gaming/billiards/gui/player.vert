//  Apache-2.0 license
//  Copyright (c) 2026 Asger Jon Vistisen
//
//  The opponent: hands the fragment shader where on his picture each point
//  of him lies.

VARYING vec2 pictureSpot;

void MAIN()
{
    pictureSpot = UV0;
    POSITION = MODELVIEWPROJECTION_MATRIX * vec4(VERTEX, 1.0);
}
