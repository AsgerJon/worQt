"""
The 'worQt.gaming.billiards._stepped' package is the stepped table
compiled: the research's table ('worQt.billiards_physics'), its laws
and its steps of time, written again as Warp functions so the game can
play it. Module for module, function for function and name for name it
is the research's own: '_parts' its nets and lengths, '_measures' the
measures it takes as given, '_cloth_law', '_cushion_law' and
'_collision_law' its three laws, '_physics' its steps. So as the
research changes, the function of the same name here follows it; the
test 'test_stepped_kernels' holds the two together, the torch package
the reference.

What is a method of a law there is here a function taking the law
first. Nothing learned and no measure is written in here: every number,
the nets' shapes among them, comes from the data file ('SteppedData').
What the game needs and the research does not have, balls come to rest,
samples, touches told, is '_play's, and is said there.

Units are the research's: metres, seconds, kilograms, newtons, rad/s;
float64 throughout ('_parts.real').

Nothing is imported here: Warp is loaded only once a table is played.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations
