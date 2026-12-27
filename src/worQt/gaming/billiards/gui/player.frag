//  Apache-2.0 license
//  Copyright (c) 2026 Asger Jon Vistisen
//
//  The opponent, in what players wear. The larger pieces are shapes,
//  'Costume'; what is flat on them is drawn here, sharp from any
//  distance: the waistcoat's opening with the shirt in it, its edge and
//  buttons, the cuffs, the shoes' soles, the eyes, brows and lips.
//  'bodySpot' is where on its piece a point is, in mm. Colours come in
//  linear. The room is dark but for the lamps over the tables, whose
//  light goes past a standing man: 'fillStrength' is some light from
//  above and from the lit table, for him alone. 'solid' under one lets him
//  dissolve, dot by dot, where he would stand in the player's way.

VARYING vec2 bodySpot;
VARYING vec2 bodyPiece;
VARYING vec4 bodyColour;

//  One inside an edge 'away' mm off, below nought inside, nought past it.
float within(float away)
{
    float blur = clamp(fwidth(away), 0.01, 6.0);
    return 1.0 - smoothstep(-0.5 * blur, 0.5 * blur, away);
}

float oval(vec2 at, vec2 middle, vec2 size)
{
    vec2 off = (at - middle) / size;
    return (length(off) - 1.0) * min(size.x, size.y);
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
    int piece = int(bodyPiece.x + 0.5);
    vec3 colour = bodyColour.rgb;
    float rough = bodyColour.a;
    vec2 at = bodySpot;
    if (piece == 1 || piece == 2) {
        //  Trunk and shoulders: the opening from the neck down to a
        //  point, the shirt in it, its edge a shade darker.
        float low = -232.0;
        float opened = abs(at.x) - min(0.33 * (at.y - low), 57.0);
        float shirt = within(opened);
        float rim = within(opened - 5.0) - shirt;
        vec3 linen = vec3(0.83, 0.81, 0.75);
        linen *= 1.0 - 0.16 * within(abs(abs(at.x) - 11.0) - 0.7);
        colour = mix(colour, linen, shirt);
        colour *= 1.0 - 0.45 * rim;
        rough = mix(rough, 0.8, shirt);
        for (int k = 0; k < 4 && piece == 1; ++k) {
            float away = oval(at, vec2(0.0, -254.0 - 46.0 * float(k)),
                              vec2(6.0));
            colour = mix(colour, vec3(0.02, 0.014, 0.012), within(away));
        }
        //  The pockets.
        float pocket = max(abs(abs(at.x) - 72.0) - 32.0,
                           abs(at.y + 372.0 - 0.10 * abs(at.x)) - 5.0);
        colour *= piece == 1 ? 1.0 - 0.35 * within(pocket) : 1.0;
        //  Where its two halves meet.
        float seam = max(abs(at.x + 9.0) - 0.8,
                         abs(at.y + 340.0) - 104.0);
        colour *= piece == 1 ? 1.0 - 0.4 * within(seam) : 1.0;
    } else if (piece == 3 && bodyPiece.y > 0.0) {
        //  The face, seen from before.
        vec2 eye = vec2(abs(at.x), at.y);
        float lid = oval(eye, vec2(31.0, 10.0), vec2(14.5, 6.8));
        float ball = within(lid);
        vec3 white = vec3(0.72, 0.70, 0.66);
        vec3 seen = mix(white, vec3(0.07, 0.045, 0.03),
                        within(oval(eye, vec2(31.0, 10.5), vec2(6.2))));
        colour = mix(colour, seen, ball);
        float lash = within(abs(lid) - 0.9) * step(9.0, eye.y);
        colour = mix(colour, vec3(0.035, 0.022, 0.016), lash);
        float brow = max(abs(eye.x - 31.0) - 19.0,
                         abs(eye.y - 29.0 + 0.010 * (eye.x - 30.0)
                             * (eye.x - 30.0)) - 3.4);
        colour = mix(colour, vec3(0.045, 0.026, 0.016),
                     0.9 * within(brow));
        float lips = oval(at, vec2(0.0, -51.0), vec2(25.0, 7.0));
        colour = mix(colour, vec3(0.40, 0.15, 0.115), 0.75 * within(lips));
        float mouth = max(abs(at.x) - 24.0,
                          abs(at.y + 51.0 - 0.003 * at.x * at.x) - 0.9);
        colour = mix(colour, vec3(0.10, 0.03, 0.025), 0.8 * within(mouth));
    } else if (piece == 4) {
        //  The sole.
        float sole = within(at.y - 8.0);
        colour = mix(colour, vec3(0.05, 0.035, 0.025), sole);
        rough = mix(rough, 0.8, sole);
    } else if (piece == 5) {
        //  The cuff's seam.
        colour *= 1.0 - 0.25 * within(abs(at.y - 507.0) - 1.2);
    }
    BASE_COLOR = vec4(colour, 1.0);
    METALNESS = 0.0;
    ROUGHNESS = rough;
    SPECULAR_AMOUNT = piece == 4 ? 0.5 : 0.25;
    vec3 out_ = normalize(VAR_WORLD_NORMAL);
    vec3 lit = vec3(0.0, 250.0, 0.0) - VAR_WORLD_POSITION;
    float above = 0.5 + 0.5 * out_.y;
    float table = 0.5 + 0.5 * dot(out_, normalize(lit));
    EMISSIVE_COLOR = colour * fillStrength
                   * (0.45 * above + 0.6 * table * table);
}
