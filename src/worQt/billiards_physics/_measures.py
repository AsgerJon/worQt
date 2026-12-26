"""
The measures of the table and its balls that the research takes as
given, in metres, kilograms and seconds.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

RADIUS = 0.03075  # a ball's radius
MASS = 0.21  # a ball's mass
GRAVITY = 9.81
NOSE = 0.037  # the height of a cushion's nose over the cloth
LENGTH = 2.84  # the cloth between the noses, along
WIDTH = 1.42  # and across
#  A diamond: an eighth of the length, a quarter of the width.
DIAMOND = LENGTH / 8.0
#  A solid sphere's moment of inertia about its middle.
INERTIA = 0.4 * MASS * RADIUS * RADIUS
#  The nose touches a ball above its middle: the line from the ball's
#  middle to the nose leans this far up off the cloth's plane.
SINE = (NOSE - RADIUS) / RADIUS
COSINE = math.sqrt(1.0 - SINE * SINE)
TANGENT = SINE / COSINE
#  How near the nose line the middle of a ball touching the cushion is.
REACH = RADIUS * COSINE
#  The cushions: each its name, its inward normal across and along the
#  table, and how far its nose line lies along that normal.
CUSHIONS = (('left', (1.0, 0.0), 0.0), ('right', (-1.0, 0.0), -WIDTH),
            ('foot', (0.0, 1.0), 0.0), ('head', (0.0, -1.0), -LENGTH))
#  The time steps a table is played by, in seconds: on open cloth; near
#  a cushion, where a ball is pushed and rubbed for a hundredth of a
#  second or so; and while two balls are together, which they are for
#  a quarter of a thousandth of a second.
STEP = 0.002
FINE = 0.0001
FINEST = 0.000005
#  How deep a ball's middle may sink past the place where it first
#  touches a cushion: no rubber gives more.
DEEPEST = 0.02
#  How much nearer than two radii two balls' middles may come: no ball
#  gives more.
CLOSEST = 0.003
