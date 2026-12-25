//  Apache-2.0 license
//  Copyright (c) 2026 Asger Jon Vistisen
//
//  A carom ball and the marks that show how it turns (the user: no
//  marks, round ones or rectangles, of any colour, size, shape and
//  number): 'markCount' marks, each 'markLong' by 'markWide' from its
//  middle along the ball's surface, as shares of the radius, its
//  corners rounded by 'markRound'; a circle is as wide as long and all
//  corner. The marks lie as 'BallDesign.placesOf' has them, by the
//  same sums: six where the axes of the ball's own frame meet its
//  surface, as the faces of a cube, their long sides along the axes,
//  each axis the way of two; any other count spread evenly, a spiral
//  from pole to pole, each mark's long side turned 'markTwist' from
//  the one before. Colours come in linear. Polished resin under a
//  clear coat. The lit cloth's blue bounces up into the ball's
//  underside, 'bounceColor' as strong as 'bounceStrength': a light for
//  the balls alone, so it lives here.

VARYING vec3 ballDirection;

//  The way out to the middle of mark 'index' of 'count'.
vec3 markMiddle(int index, int count)
{
    if (count == 6) {
        float way = (index % 2 == 0) ? 1.0 : -1.0;
        int axis = index / 2;
        if (axis == 0)
            return vec3(way, 0.0, 0.0);
        if (axis == 1)
            return vec3(0.0, way, 0.0);
        return vec3(0.0, 0.0, way);
    }
    float height = 1.0 - (2.0 * float(index) + 1.0) / float(count);
    float across = sqrt(max(1.0 - height * height, 0.0));
    float turn = 2.399963229728653 * float(index);
    return vec3(across * cos(turn), height, across * sin(turn));
}

//  The way the long side of mark 'index' of 'count' runs, its middle
//  at 'middle'.
vec3 markAlong(int index, int count, vec3 middle)
{
    if (count == 6) {
        int axis = (index / 2 + 1 + index % 2) % 3;
        if (axis == 0)
            return vec3(1.0, 0.0, 0.0);
        if (axis == 1)
            return vec3(0.0, 1.0, 0.0);
        return vec3(0.0, 0.0, 1.0);
    }
    vec3 other = abs(middle.y) < 0.9 ? vec3(0.0, 1.0, 0.0)
                                     : vec3(1.0, 0.0, 0.0);
    vec3 first = normalize(cross(other, middle));
    vec3 second = cross(middle, first);
    float turn = markTwist * float(index);
    return first * cos(turn) + second * sin(turn);
}

void MAIN()
{
    vec3 point = normalize(ballDirection);
    //  How far outside the nearest mark's edge the point lies, along
    //  the surface in radii; below nought inside a mark.
    float outside = 10.0;
    for (int index = 0; index < 24; ++index) {
        if (index >= markCount)
            break;
        vec3 middle = markMiddle(index, markCount);
        float facing = dot(point, middle);
        if (facing > 0.0) {
            vec3 along = markAlong(index, markCount, middle);
            vec3 beside = cross(middle, along);
            vec2 place = vec2(atan(dot(point, along), facing),
                              atan(dot(point, beside), facing));
            vec2 past = abs(place) - vec2(markLong - markRound,
                                          markWide - markRound);
            float away = length(max(past, vec2(0.0)))
                    + min(max(past.x, past.y), 0.0) - markRound;
            outside = min(outside, away);
        }
    }
    float blur = clamp(fwidth(outside), 1e-5, 0.02);
    float inMark = 1.0 - smoothstep(-blur, blur, outside);
    vec3 colour = mix(bodyColor, dotColor, inMark);
    BASE_COLOR = vec4(colour, 1.0);
    float below = clamp(-normalize(VAR_WORLD_NORMAL).y, 0.0, 1.0);
    EMISSIVE_COLOR = colour * bounceColor * (bounceStrength * below);
    METALNESS = 0.0;
    ROUGHNESS = mix(0.1, 0.45, inMark);
    //  The lamps' and room's light on the clear coat washed the marks
    //  out (the user): the marks reflect little, so they read black.
    SPECULAR_AMOUNT = mix(0.4, 0.05, inMark);
    CLEARCOAT_AMOUNT = mix(0.6, 0.1, inMark);
    CLEARCOAT_ROUGHNESS = 0.03;
}
