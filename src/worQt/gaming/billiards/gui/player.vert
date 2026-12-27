//  Apache-2.0 license
//  Copyright (c) 2026 Asger Jon Vistisen
//
//  The opponent: hands the fragment shader where on its piece of him each
//  point lies, which piece it is, and its colour.

VARYING vec2 bodySpot;
VARYING vec2 bodyPiece;
VARYING vec4 bodyColour;

void MAIN()
{
    bodySpot = UV0;
    bodyPiece = UV1;
    bodyColour = COLOR;
    POSITION = MODELVIEWPROJECTION_MATRIX * vec4(VERTEX, 1.0);
}
