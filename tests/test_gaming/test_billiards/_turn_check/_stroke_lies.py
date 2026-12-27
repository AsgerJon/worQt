"""
stroke_lies draws situations of the computer's turn by chance, from a
seed, as the game would have them: 'strokeLies(count, seed)' a list of
'Situation', 'strokeLie(seed, number)' one of them again. Run it to have
their counts told and the geometry held against the game's own
clearance.

What is the game's: the tables, the balls, the pins set up only where
they stand clear, the least rise ('Clearance.leastRise'), the point
struck drawn in to what the chalk holds ('Cue.hitOf'), the paces, heights
and English the computer thinks of. What is a CHOICE here: how often each
sort of lie comes ('SORTS'), the hand's slips put on them, where he
stands as the turn begins and where the player's eye is taken.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random
import sys

import numpy

from worQt.gaming.billiards._person._shot_decision import (
  STICK_LENGTH, ShotDecision)
from worQt.gaming.billiards._person._situation import Situation
from worQt.gaming.billiards._person._table_geometry import TableGeometry
from worQt.gaming.billiards._carom_table import Ball
from worQt.gaming.billiards._clearance import Clearance
from worQt.gaming.billiards._cue import Cue
from worQt.gaming.billiards._kegle_table import KegleTable

#  The sorts of lie, taken in turn, so that every ten hold them all: a
#  CHOICE, harder than a game's own mix.
SORTS = ('open', 'near', 'frozen', 'reach', 'corner', 'open', 'raised',
         'reach', 'frozen', 'along')
#  The computer's own points struck and paces ('RacePlan', 'CaromIdeas',
#  'KegleIdeas'); a slip of the hand is put on each.
TOPS = {'carom': (0.42, 0.15), 'kegler': (0.42, 0.0, -0.35)}
ENGLISH = (0.0, 0.4, -0.4)
PACES = {'carom': (3000.0, 3400.0, 4000.0, 4600.0, 5200.0),
         'kegler': (1300.0, 1500.0, 2000.0, 2500.0, 3000.0, 3500.0)}
EYE_UP = 850.0  # mm over the cloth, 1650 over the floor: 'Room.eye'
#  mm outside the rails: where he stands as the turn begins, and where the
#  player's eye is taken to; and how far that keeps from him and from the
#  stick run on behind the ball. CHOICES.
STAND_OUT = (550.0, 900.0)
EYE_OUT = (1100.0, 1500.0)
EYE_CLEAR = 1200.0
PIN_WIDE, PIN_HIGH = 10.0, 120.0


def strokeLies(count: int, seed: int) -> list:
  """The 'strokeLies' function returns 'count' situations drawn from
  'seed'."""
  return [strokeLie(seed, number) for number in range(count)]


def strokeLie(seed: int, number: int) -> Situation:
  """The 'strokeLie' function returns situation 'number' of 'seed', the
  same whenever it is asked, its decision in it."""
  rng = random.Random('%d/%d' % (seed, number))
  kind = 'kegler' if number % 3 == 2 else 'carom'
  sort = SORTS[number % len(SORTS)]
  geometry = TableGeometry(kind)
  clearance, cue = Clearance(geometry.table), Cue()
  for _ in range(400):
    drawn = _drawn(rng, geometry, sort)
    if drawn is None:
      continue
    balls, aim = drawn
    top = rng.choice(TOPS[kind]) + rng.gauss(0.0, 0.05)
    if sort == 'raised':
      top = rng.uniform(-0.55, 0.1)
    side = rng.choice(ENGLISH) + rng.gauss(0.0, 0.05)
    top, side = cue.hitOf(top, side)
    rise = clearance.leastRise(balls[0], aim[0], aim[1], top, side)
    if sort == 'raised' and rise < 25.0:
      continue
    speed = rng.choice(PACES[kind]) * max(rng.gauss(1.0, 0.06), 0.5)
    return _situation(rng, seed, number, sort, geometry, balls, aim,
                      (speed, top, side, rise))
  raise RuntimeError('no lie of the sort %r came of 400 tries' % (sort,))


def _drawn(rng: random.Random, geometry: TableGeometry,
           sort: str) -> tuple | None:
  """Returns the balls, the cue ball first, and the aim on the table, one
  try at a lie of 'sort'; 'None' where the balls touch, one lies over a
  pocket, or the aim leads into a cushion the ball lies at."""
  table = geometry.table
  wide, long, radius = table.width, table.length, table.radius
  flush = math.sqrt(radius * radius - (table.nose - radius) ** 2) + 0.02
  x = rng.uniform(320.0, wide - 320.0)
  y = rng.uniform(320.0, long - 320.0)
  if sort == 'reach':
    x = rng.uniform(420.0, wide - 420.0)
    y = rng.uniform(850.0, long - 850.0)
  elif sort in ('near', 'frozen', 'raised', 'along'):
    off = flush if sort != 'near' else rng.uniform(35.0, 160.0)
    if sort == 'raised':
      off = rng.choice((flush, flush, rng.uniform(31.0, 60.0)))
    if rng.random() < 0.6:
      x = rng.choice((off, wide - off))
      y = rng.uniform(120.0, long - 120.0)
    else:
      y = rng.choice((off, long - off))
      x = rng.uniform(120.0, wide - 120.0)
  elif sort == 'corner':
    x = rng.choice((1.0, -1.0)) * rng.uniform(flush, 260.0) % wide
    y = rng.choice((1.0, -1.0)) * rng.uniform(flush, 260.0) % long
  places = [(x, y)]
  while len(places) < 3:
    at = (rng.uniform(flush, wide - flush), rng.uniform(flush, long - flush))
    if all(math.dist(at, other) > 2.0 * radius + 1.0 for other in places):
      places.append(at)
  if geometry.kind == 'kegler':
    holes = KegleTable(table).holes()
    if any(math.dist(at, hole) < 46.0 for at in places for hole in holes):
      return None
  names = ('white', 'yellow', 'red')
  balls = tuple(Ball(name, *at) for name, at in zip(names, places))
  target = rng.choice(places[1:])
  turn = math.atan2(target[1] - y, target[0] - x)
  apart = math.dist(target, (x, y))
  if sort == 'reach':
    turn = rng.choice((0.5, -0.5)) * math.pi + math.radians(
      rng.uniform(-28.0, 28.0))
  elif sort == 'raised':
    inX, inY = 0.5 * wide - x, 0.5 * long - y
    edgeX, edgeY = min(x, wide - x), min(y, long - y)
    turn = math.atan2(0.0, inX) if edgeX < edgeY else math.atan2(inY, 0.0)
    turn += math.radians(rng.uniform(-40.0, 40.0))
  elif sort == 'along':
    turn = (rng.choice((0.0, math.pi)) if min(y, long - y) < min(
      x, wide - x) else rng.choice((0.5, -0.5)) * math.pi)
    turn += math.radians(rng.uniform(-6.0, 6.0))
  elif rng.random() < 0.7:
    thick = rng.uniform(-0.95, 0.95)
    turn += math.asin(min(2.0 * radius * thick / apart, 0.99))
  else:
    turn = rng.uniform(-math.pi, math.pi)
  aim = (math.cos(turn), math.sin(turn))
  free = flush + 1.0
  if ((x < free and aim[0] < 0.03) or (x > wide - free and aim[0] > -0.03)
      or (y < free and aim[1] < 0.03)
      or (y > long - free and aim[1] > -0.03)):
    return None
  return balls, aim


def _situation(rng: random.Random, seed: int, number: int, sort: str,
               geometry: TableGeometry, balls: tuple, aim: tuple,
               stroke: tuple) -> Situation:
  """Returns the situation of 'balls' and the stroke 'aim', (speed, top,
  side, rise), taken over into the scene."""
  radius = geometry.table.radius
  places = {ball.name: geometry.scenePlace(ball.x, ball.y, radius)
            for ball in balls}
  pins = ()
  if geometry.kind == 'kegler':
    kegle = KegleTable(geometry.table)
    spots = kegle.pinSpots()
    pins = tuple(geometry.scenePlace(*spots[k], 0.0)
                 for k in kegle.pinsPlaced(balls))
  name = balls[0].name
  decision = ShotDecision(places[name], radius, (aim[0], 0.0, -aim[1]),
                          *stroke)
  decision.blocked = _blocked(decision, places, name, pins)
  stand = _roundTable(rng, geometry, STAND_OUT)
  stand = (*stand, math.degrees(math.atan2(stand[0], stand[1])))
  watcher = _watcher(rng, geometry, stand, decision)
  ball = places[name]
  watched = (0.5 * ball[0], 150.0, 0.5 * ball[2])
  return Situation(seed, number, sort, geometry.kind, geometry, name,
                   places, radius, pins, stand, watcher, watched, decision)


def _blocked(decision: ShotDecision, places: dict, name: str,
             pins: tuple) -> tuple:
  """Returns the names of the other balls and the pins, 'pin0' on, that
  the game's own stick lies in, drawn back as far as it is or not at
  all."""
  along = numpy.linspace(0.0, STICK_LENGTH + decision.backswing, 160)
  line = numpy.array([decision.pointAt(value) for value in along])
  thick = numpy.array([decision.radiusAt(value) for value in along])
  out = []
  for other, place in places.items():
    if other != name:
      apart = numpy.linalg.norm(line - numpy.array(place), None, 1)
      if (apart - thick).min() < decision.radius:
        out.append(other)
  for k, foot in enumerate(pins):
    flat = numpy.hypot(line[:, 0] - foot[0], line[:, 2] - foot[2])
    low = line[:, 1] - thick < PIN_HIGH
    if ((flat - thick < PIN_WIDE) & low).any():
      out.append('pin%d' % k)
  return tuple(out)


def _roundTable(rng: random.Random, geometry: TableGeometry,
                out: tuple) -> tuple[float, float]:
  """Returns a place on the floor round the table, drawn along a way
  about it, 'out' from its rails, at least and at most."""
  far = rng.uniform(*out)
  halfX, halfZ = geometry.outerX + far, geometry.outerZ + far
  along = rng.uniform(0.0, 4.0 * (halfX + halfZ))
  for sign in (1.0, -1.0):
    if along < 2.0 * halfZ:
      return sign * halfX, along - halfZ
    along -= 2.0 * halfZ
    if along < 2.0 * halfX:
      return along - halfX, sign * halfZ
    along -= 2.0 * halfX
  return halfX, halfZ


def _watcher(rng: random.Random, geometry: TableGeometry, stand: tuple,
             decision: ShotDecision) -> tuple:
  """Returns where the player's eye is taken: 'EYE_UP' over the cloth,
  'EYE_OUT' outside the rails, 'EYE_CLEAR' from where he stands and from
  the stick's line behind the ball, inside the walls."""
  left, right, far, near = geometry.walls()
  bx, _, bz = decision.ball
  wayX, wayZ = -decision.aim[0], -decision.aim[2]
  for _ in range(400):
    x, z = _roundTable(rng, geometry, EYE_OUT)
    along = max((x - bx) * wayX + (z - bz) * wayZ, 0.0)
    off = math.hypot(x - bx - along * wayX, z - bz - along * wayZ)
    apart = math.hypot(x - stand[0], z - stand[1])
    if (off > EYE_CLEAR and apart > EYE_CLEAR and left + 200.0 < x
        < right - 200.0 and far + 200.0 < z < near - 200.0):
      return x, EYE_UP, z
  raise RuntimeError('the player\'s eye finds no place')


def _told(count: int, seed: int) -> None:
  """Prints what is drawn, and holds this folder's table and stick
  against the game's own 'Clearance.gapOf'."""
  tally, blocked = {}, 0
  worst = (0.0, None)
  for lie in strokeLies(count, seed):
    decision = lie.decision
    tally.setdefault(lie.sort, []).append(decision.rise)
    blocked += 1 if decision.blocked else 0
    along = numpy.linspace(0.0, STICK_LENGTH, 2901)
    line = numpy.array([decision.pointAt(value) for value in along])
    thick = numpy.array([decision.radiusAt(value) for value in along])
    #  Only the cushions and rails, as the game has it.
    wood = [prism.distances(line) for prism in lie.geometry.prisms
            if prism.name not in ('bed', 'body', 'pedestal')]
    mine = float((numpy.min(wood, 0) - thick).min())
    x, y = lie.geometry.tablePlace(decision.ball[0], decision.ball[2])
    game = Clearance(lie.geometry.table).gapOf(
      Ball('white', x, y), decision.aim[0], -decision.aim[2], decision.top,
      decision.side, decision.rise)
    if game < 45.0 and abs(mine - game) > worst[0]:
      worst = (abs(mine - game), lie.number, round(mine, 3),
               round(game, 3))
  for sort, values in sorted(tally.items()):
    print('%-8s %4d lies, rise %5.1f to %5.1f degrees'
          % (sort, len(values), min(values), max(values)))
  print('the game\'s own stick lies in a ball or pin in %d of %d'
        % (blocked, count))
  print('the gap under the stick, mine against the game\'s, parts most by '
        '%.3f mm: lie, mine, game %r' % (worst[0], worst[1:]))


if __name__ == '__main__':
  _told(int(sys.argv[1]) if len(sys.argv) > 1 else 200,
        int(sys.argv[2]) if len(sys.argv) > 2 else 1)
