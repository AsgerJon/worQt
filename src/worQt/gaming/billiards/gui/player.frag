//  Apache-2.0 license
//  Copyright (c) 2026 Asger Jon Vistisen
//
//  The opponent, painted with his pictures: 'colourMap', what colour he
//  is, 'reliefMap', which way the folds of his clothes and the lines of
//  his face turn, 'shineMap', how much he shines there. The room is dark
//  but for the lamps over the tables, whose light goes past a standing
//  man: 'fillStrength' is some light from above and from the lit table,
//  for him alone. 'solid' under one lets him dissolve, dot by dot, where he
//  would stand in the player's way.

VARYING vec2 pictureSpot;

//  A colour of a picture as light adds up.
vec3 linearOf(vec3 seen)
{
    return mix(seen / 12.92, pow((seen + 0.055) / 1.055, vec3(2.4)),
               step(0.04045, seen));
}

//  The way out of the surface turned by the relief: the picture's own two
//  ways are found from how place and spot change from pixel to pixel.
vec3 turnedOut(vec3 out_, vec3 relief)
{
    vec3 placeX = dFdx(VAR_WORLD_POSITION);
    vec3 placeY = dFdy(VAR_WORLD_POSITION);
    vec2 spotX = dFdx(pictureSpot);
    vec2 spotY = dFdy(pictureSpot);
    vec3 acrossY = cross(placeY, out_);
    vec3 acrossX = cross(out_, placeX);
    vec3 right = acrossY * spotX.x + acrossX * spotY.x;
    vec3 up = acrossY * spotX.y + acrossX * spotY.y;
    float size = max(dot(right, right), dot(up, up));
    if (size <= 0.0)
        return out_;
    size = inversesqrt(size);
    return normalize(right * size * relief.x + up * size * relief.y
                     + out_ * relief.z);
}

void MAIN()
{
    if (solid < 0.999) {
        ivec2 cell = ivec2(FRAGCOORD.xy) & 3;
        int bits = (cell.x ^ cell.y) * 4 + cell.y;
        float bar = fract(float(bits) * 0.61803 + 0.03);
        if (bar >= solid)
            discard;
    }
    vec3 colour = linearOf(texture(colourMap, pictureSpot).rgb);
    vec3 relief = texture(reliefMap, pictureSpot).rgb * 2.0 - 1.0;
    float shine = texture(shineMap, pictureSpot).r;
    vec3 out_ = turnedOut(normalize(VAR_WORLD_NORMAL), relief);
    NORMAL = out_;
    BASE_COLOR = vec4(colour, 1.0);
    METALNESS = 0.0;
    ROUGHNESS = mix(0.85, 0.4, shine);
    SPECULAR_AMOUNT = mix(0.15, 0.5, shine);
    vec3 lit = vec3(0.0, 250.0, 0.0) - VAR_WORLD_POSITION;
    float above = 0.5 + 0.5 * out_.y;
    float table = 0.5 + 0.5 * dot(out_, normalize(lit));
    EMISSIVE_COLOR = colour * fillStrength
                   * (0.45 * above + 0.6 * table * table);
}
