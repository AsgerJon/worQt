"""
The open questions of the research: what the predictions so far do not
settle, at a cushion and in whole shots a player can lay out.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch

from ._inquiry import Inquiry
from ._landings import TOUCHES, landings
from ._measures import CUSHIONS, RADIUS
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
#  A stroke as told, then the same a little off, the ways a player's
#  stroke scatters: softer and harder, the tip lower and higher, to the
#  left and to the right, the aim to the right and to the left. These
#  sizes are this file's: 15 in a hundred of the speed, a twentieth of
#  the radius, half a degree.
_STROKES = ((1.0, 0.0, 0.0, 0.0),
            (0.85, 0.0, 0.0, 0.0), (1.15, 0.0, 0.0, 0.0),
            (1.0, -0.05, 0.0, 0.0), (1.0, 0.05, 0.0, 0.0),
            (1.0, 0.0, -0.05, 0.0), (1.0, 0.0, 0.05, 0.0),
            (1.0, 0.0, 0.0, -math.radians(0.5)),
            (1.0, 0.0, 0.0, math.radians(0.5)))
_SCATTERS = ('struck harder', 'the tip higher', 'the tip further right',
             'the aim further left')
#  How near a touch on a cushion can be told by eye, in diamonds: about
#  two centimetres. This file's too.
_EYE = 0.06
#  The cushions as a player counting from the corner is told them.
_NAMED = {'left': 'the long cushion at 0 across',
          'right': 'the long cushion at 4 across',
          'foot': 'the short cushion at 0 along',
          'head': 'the short cushion at 8 along'}
_ORDINALS = ('first', 'second', 'third')


#  How little a table may still lose on all the predictions together
#  and be taken to have learned them: taught step by step in time, a
#  table comes to the edge of a band by hairs, not into it.
_NEAR = 0.01
#  How far every number of a table is nudged by chance for a start of
#  its own: from the plain laws, and from a table kept.
_NUDGES = (0.25, 0.1)


def taughtTables(count: int, steps: int, last: int = 3,
                 say: Callable = None, start: dict = None) -> tuple:
  """The 'taughtTables' function returns 'count' tables, each taught
  'steps' steps by the predictions up to round 'last', each from a
  start of its own: the plain laws with every number nudged by chance,
  or, handed 'start', the numbers of a table kept ('state_dict'),
  nudged less. They obey the same rules and are taught the same
  things; where they still differ, nothing said so far decides. Only
  the tables that came to show every prediction, or to lose no more
  than '_NEAR' on all of them together, are returned: one that did not
  has not learned what is known, and its doubts are its own."""
  tables = []
  for member in range(count):
    torch.manual_seed(1000 + member)
    physics = Physics()
    if start is not None:
      physics.load_state_dict(start)
    nudge = _NUDGES[0] if start is None else _NUDGES[1]
    with torch.no_grad():
      for each in physics.parameters():
        each.add_(torch.randn_like(each) * nudge)
    inquiry = Inquiry(physics, hardRules(), predictions(last))
    first, least = inquiry.taught(steps)
    held = sum(row['held'] for row in inquiry.fares())
    every = len(inquiry.predictions())
    kept = held == every or least <= _NEAR
    if say is not None:
      say('  table %d of %d: loss %.4f -> %.5f, %d of %d predictions '
          'hold%s' % (member + 1, count, first, least, held, every,
                      '' if kept else ': left out'))
    if kept:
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
    left = torch.stack([physics.struck(came)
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


def shotQuestions(tables: tuple, shots: tuple, most: int = 8,
                  seconds: float = 6.0) -> tuple:
  """The 'shotQuestions' function returns the 'most' of 'shots' most
  worth laying out at a table to tell 'tables' apart, the worthiest
  first (the user: "ask some really good questions that I can settle
  by dipping down to the local billards club"). Every table plays
  every shot, as told and with the stroke a little off each way. Of
  each shot one touch of one ball on a cushion is watched, the one
  the tables are furthest apart on beside what a stroke a little off
  does to it; only a touch every table and every stroke puts on the
  same cushion is taken. Each question tells the shot in words, what
  to watch, the place each table lands it at, in diamonds, how far
  the tables are apart ('gap'), how far a stroke a little off moves
  it ('scatter', and by each way of being off, 'moves'), and its
  'worth': the gap over the scatter and what the eye can tell
  together. A shot with no such touch within 'seconds' of play is
  left out."""
  lands = [landings(physics, shots, _STROKES, seconds)
           for physics in tables]
  questions = []
  for at, shot in enumerate(shots):
    #  [table, stroke, ball, touch, what]
    told = torch.stack([each[at] for each in lands])
    best = None
    for ball in range(told.shape[2]):
      for touch in range(TOUCHES):
        cushion = told[:, :, ball, touch, 0]
        if float(cushion.min()) < 0.0 or bool((cushion != cushion[0, 0]
                                               ).any()):
          continue
        place = told[:, :, ball, touch, 1]
        moves = 0.5 * (place[:, 2::2] - place[:, 1::2]).mean(0)
        scatter = float((moves * moves).sum().sqrt())
        gap = float(place[:, 0].max() - place[:, 0].min())
        worth = gap / math.hypot(scatter, _EYE)
        if best is None or worth > best['worth']:
          name = CUSHIONS[int(cushion[0, 0])][0]
          best = {
            'name': shot.name(), 'ball': ball, 'touch': touch + 1,
            'cushion': name, 'worth': worth, 'gap': gap,
            'scatter': scatter,
            'places': tuple(float(value) for value in place[:, 0]),
            'moves': {word: float(value)
                      for word, value in zip(_SCATTERS, moves)},
            'words': '%s Watch where %s touches its %s cushion, %s: '
                     'how far %s.' % (
                       shot.words(),
                       'the cue ball' if ball == 0 else 'ball %d' % (
                         ball + 1), _ORDINALS[touch], _NAMED[name],
                       'along' if name in ('left', 'right') else 'across')}
    if best is not None:
      questions.append(best)
  questions.sort(key=lambda question: -question['worth'])
  return tuple(questions[:most])
