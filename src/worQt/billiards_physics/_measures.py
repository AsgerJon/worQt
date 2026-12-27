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
#  How far behind its nose line a cushion's cloth ends and the wood of
#  the rail begins: a ball whose middle is past it is off the table, as
#  the French code has it (1.1.02, cushions 50 mm wide; 2.1.14, a ball
#  that touches the frame is off). How high the cushion's top is there:
#  as the game's table is drawn, not measured.
BACK = 0.05
CREST = 0.045
#  The time steps a table is played by, in seconds: on open cloth; near
#  a cushion, where a ball is pushed and rubbed for a hundredth of a
#  second or so; and while two balls are together, which they are for
#  a quarter of a thousandth of a second at 2 m/s, longer where they meet
#  slower.
STEP = 0.002
FINE = 0.0001
FINEST = 0.000005
#  How much nearer than two radii two balls' middles are as the two
#  touch, and how much nearer the nose line than its reach a ball's is as
#  it touches a cushion: half a thousandth of a millimetre. A place at the
#  table's far end is told to a quarter of that either way, so two balls
#  laid touching may be a third of a thousandth into each other by their
#  numbers alone: they lie beside each other, and nothing presses them.
#  The width is a choice.
HAIR = 5e-7
#  How deep a ball's middle may sink past the place where it first
#  touches a cushion: no rubber gives more. A wall behind the cushion's
#  own springs, which stop a ball of up to 10 m/s before it.
DEEPEST = 0.02
#  How much nearer than two radii two balls' middles may come: no ball
#  gives more.
CLOSEST = 0.003
#  How deep under where it lies at rest a ball may be pressed into the
#  cloth: a choice, a wall behind the slate's own push. A ball that
#  comes down at 3 m/s goes less than a quarter of it.
SUNK = 0.003
