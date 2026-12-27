"""
The 'worQt.gaming.billiards._stepped' package is the stepped table
compiled: the research's table ('worQt.billiards_physics'), its laws
and its steps of time, written again as Warp functions so the game can
play it. Module for module, function for function and name for name it
is the research's own: '_parts' its nets and lengths, '_measures' the
measures it takes as given, '_heights' and '_geometry' where the balls
are, '_cloth_law', '_cushion_law' and '_collision_law' its three laws and
'_slate_law' how the slate bears a ball, '_lookahead' what is about to be
touched, '_table_walls' what nothing gets through, '_physics' its steps.
So as the research changes, the function of the same name here follows
it; the test 'test_stepped_kernels' holds the two together, the torch
package the reference.

What is a method of a law there is here a function taking the law
first. Nothing learned and no measure is written in here: every number,
the nets' shapes among them, comes from the data file ('SteppedData');
but for a few small ones of the stepping itself, which the research
keeps where it uses them and so do these, 'SOONEST', 'AT_HAND', 'SLIPS',
'PASSES' and 'AMISS', held to the research's by the same test. What the
game needs and the research does not have, balls come to rest, samples,
touches told, a ball off the table laid aside, is '_play's, and is said
there.

Keglebillard is played by the same laws in a kernel of its own,
'_kegle_play': '_slots' its cushions cut away over the holes, and the
holes, '_slotted_physics' a step among them, '_pin_contacts' what a ball
at any height and a pin do to each other, '_pin_steps' how balls and pins
go through a step together. The research has none of it; the plain
reckoning they are held to is the tests' own ('PlainKegle').

Units are the research's: metres, seconds, kilograms, newtons, rad/s;
float64 throughout ('_parts.real').

Nothing is imported here: Warp is loaded only once a table is played.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations
