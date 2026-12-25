"""
The open questions of the research: what the predictions so far do not
settle.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch

from ._inquiry import Inquiry
from ._measures import RADIUS
from ._physics import Physics
from ._predictions import predictions
from ._rules import hardRules

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from typing import Callable

#  The balls a cushion is asked about: how fast, how far off square, how
#  much side (of the radius, below nought running), and how they roll
#  (a natural roll, sliding without spin, draw).
_SPEEDS = (0.3, 0.7, 1.5, 3.0, 5.0)
_ANGLES = (0.0, 15.0, 30.0, 45.0, 60.0, 75.0)
_SIDES = (-0.5, -0.25, 0.0, 0.25, 0.5)
_ROLLS = ((1.0, 'rolling'), (0.0, 'sliding without spin'),
          (-1.0, 'with draw'))


def taughtTables(count: int, steps: int, last: int = 3,
                 say: Callable = None) -> tuple[Physics, ...]:
  """The 'taughtTables' function returns 'count' tables, each taught
  'steps' steps by the predictions up to round 'last', each from a
  start of its own: the plain laws with every number nudged by chance.
  They obey the same rules and are taught the same things; where they
  still differ, nothing said so far decides. Only the tables that came
  to show every prediction are returned: one that did not has not
  learned what is known, and its doubts are its own."""
  tables = []
  for member in range(count):
    torch.manual_seed(1000 + member)
    physics = Physics()
    with torch.no_grad():
      for each in physics.parameters():
        each.add_(torch.randn_like(each) * 0.25)
    inquiry = Inquiry(physics, hardRules(), predictions(last))
    first, least = inquiry.taught(steps)
    held = sum(row['held'] for row in inquiry.fares())
    every = len(inquiry.predictions())
    if say is not None:
      say('  table %d of %d: loss %.4f -> %.5f, %d of %d predictions '
          'hold%s' % (member + 1, count, first, least, held, every,
                      '' if held == every else ': left out'))
    if held == every:
      tables.append(physics)
  return tuple(tables)


def openQuestions(tables: tuple, most: int = 8) -> tuple[dict, ...]:
  """The 'openQuestions' function returns the 'most' balls at a
  cushion that 'tables' disagree most about, widest first (the user's
  procedure asks for predictions to be added round by round: these are
  the ones worth asking for). Each is told as how the ball comes, in
  words and numbers, the angle off square each table sends it out at,
  the speed out over the speed in by each, and how far the tables are
  apart on both."""
  asked, rows = [], []
  for speed in _SPEEDS:
    for angle in _ANGLES:
      for side in _SIDES:
        for roll, rolling in _ROLLS:
          across = speed * math.sin(math.radians(angle))
          into = speed * math.cos(math.radians(angle))
          rows.append((across, -into, roll * into / RADIUS,
                       roll * across / RADIUS,
                       2.5 * side * speed / RADIUS))
          asked.append((speed, angle, side, rolling))
  came = torch.tensor(rows)
  with torch.no_grad():
    left = torch.stack([physics.cushion.struck(came)
                        for physics in tables])
  ways = torch.rad2deg(torch.atan2(left[..., 0], left[..., 1]))
  paces = torch.hypot(left[..., 0], left[..., 1]) / torch.hypot(
    came[:, 0], came[:, 1])
  wide = ways.max(0).values - ways.min(0).values
  order = torch.argsort(wide, 0, True)[:most]
  questions = []
  for index in (int(value) for value in order):
    speed, angle, side, rolling = asked[index]
    spin = ('no side' if side == 0.0 else '%s side, %.2f of the radius'
            % ('running' if side < 0.0 else 'reverse', abs(side)))
    if angle == 0.0 and side != 0.0:
      spin = 'side, %.2f of the radius' % abs(side)
    questions.append({
      'words': '%.1f m/s, %.0f degrees off square, %s, %s' % (
        speed, angle, rolling, spin),
      'speed': speed, 'angle': angle, 'side': side, 'rolling': rolling,
      'ways': tuple(float(value) for value in ways[:, index]),
      'paces': tuple(float(value) for value in paces[:, index]),
      'wide': float(wide[index]),
      'paceWide': float(paces[:, index].max() - paces[:, index].min())})
  return tuple(questions)
