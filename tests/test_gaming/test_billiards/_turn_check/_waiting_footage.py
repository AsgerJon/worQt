"""
WaitingFootage is the opponent between his turns, as the game drives him:
seated, called to the table, sent back to his chair, called again.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random
from types import SimpleNamespace

import numpy

from worQt.gaming.billiards._person import Adversary, BodyPlan
from worQt.gaming.billiards._person import Vantage
from worQt.gaming.billiards._person._body_plan import JOINTS
from ._rolling_balls import RollingBalls
from ._stroke_lies import strokeLie

RATE = 60.0  # frames a second
#  What he is at as he is called to the table the second time, taken in
#  turn, so that every four footages have them all.
CALLED = ('returning', 'sitting down', 'seated', 'returning')
#  s into it he is called at the most: he takes so long to sit down.
_INTO = {'returning': 4.0, 'sitting down': 1.8, 'seated': 4.0}
_AWAY = (0.0, 1e5, 0.0)  # the player's eye while it is not looking on
_LONGEST = 60.0  # s: he is lost


class WaitingFootage:
  """
  WaitingFootage is what an 'Adversary' does in one drawn piece of a game,
  sixty frames a second: he sits, is called to one lie, plays it, has it
  called off, or is sent back before he knows his stroke; goes to his
  chair, and is called to another lie at a moment drawn from all of what
  he does then ('CALLED'); and strikes, or is sent back once more at a
  drawn moment and sits down.

  'seconds', 'joints', 'phases', 'balls' and 'plan' are a 'TurnFootage's;
  'lie' holds what 'PostureMeasures' asks of one, its 'watcher' a place a
  frame; 'events' what he was told, each (word, moment, what he was at).
  """

  __slots__ = ('lie', 'plan', 'seconds', 'joints', 'phases', 'balls',
               'strike', 'events', 'adversary', '_rng', '_rows', '_shown',
               '_places', '_eyes', '_eye', '_vantage')

  def __init__(self, seed: int, number: int) -> None:
    """The '__init__' method plays it."""
    self._rng = random.Random('%d/%d/waiting' % (seed, number))
    first = strokeLie(seed, number)
    second = strokeLie(seed, number + 300)
    self.adversary = Adversary(first.kind)
    self._vantage = Vantage(first.geometry)
    self._rows, self.phases, self._places, self._eyes = [], [], [], []
    self._eye, self.events = _AWAY, []
    self._lies(first)
    self._goesOn(self._rng.uniform(0.3, 2.5))
    self._plays(first, self._rng.choice(('struck', 'struck', 'struck',
                                         'sent back', 'called off')))
    self._rests(second)
    self._lies(second)
    self._until(CALLED[number % len(CALLED)])
    self._plays(second, self._rng.choice(('struck', 'sent back',
                                          'called off')))
    self._rests(second)
    self._until('seated')
    self._goesOn(1.5)
    table = numpy.array(self._rows)
    self.seconds = numpy.arange(len(table)) / RATE
    self.joints = {name: table[:, k] for k, name in enumerate(JOINTS)}
    self.balls = {name: numpy.array([places.get(name, (0.0, -1e5, 0.0))
                                     for places in self._places])
                  for name in first.balls}
    self.plan, self.strike = BodyPlan(), math.inf
    self.lie = SimpleNamespace(
      number=number, geometry=first.geometry, radius=first.radius, pins=(),
      watcher=numpy.array(self._eyes)[:, None, :],
      decision=SimpleNamespace(blocked=tuple(first.balls)))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _now(self, ) -> float:
    """Returns the moment of the next frame."""
    return len(self._rows) / RATE

  def _told(self, word: str) -> None:
    """Keeps what he is told now."""
    self.events.append((word, self._now(), self.adversary.phase()))

  def _rests(self, lie: object) -> None:
    """Has him sent to his chair, the player at the table behind the ball
    of 'lie', his camera to be kept clear of."""
    self._told('rests')
    _, home = _aimedAt(lie)
    self.adversary.rests(lambda seconds: home)
    self._eye = _AWAY

  def _lies(self, lie: object) -> None:
    """Has the balls lie as in 'lie', and him told so."""
    self._shown = lambda seconds: lie.balls
    self.adversary.watches(self._shown)

  def _frame(self, ) -> None:
    """Takes a frame, and has his clock go on by it."""
    joints = self.adversary.joints()
    self._rows.append([joints[name] for name in JOINTS])
    self.phases.append(self.adversary.phase())
    self._places.append(self._shown(0.0))
    self._eyes.append(self._eye)
    self.adversary.advance(1.0 / RATE, True)

  def _goesOn(self, seconds: float) -> None:
    """Takes the frames of so many seconds."""
    for _ in range(max(round(seconds * RATE), 0)):
      self._frame()

  def _until(self, word: str) -> None:
    """Goes on until he is at 'word', and on into it to a drawn moment; or
    until he is seated: sent back before he was out of the chair he need
    not walk there."""
    began = self._now()
    while self.adversary.phase() not in (word, 'seated'):
      if self._now() > began + _LONGEST:
        raise ValueError('he never comes to be %r, but goes on %r'
                         % (word, self.adversary.phase()))
      self._frame()
    word = self.adversary.phase()
    until = self._rng.uniform(0.0, _INTO[word])
    for _ in range(round(until * RATE)):
      if self.adversary.phase() != word:
        break
      self._frame()

  def _plays(self, lie: object, ends: str) -> None:
    """Has him called to 'lie', and strike, be sent back while he thinks,
    or have the stroke 'called off'; the player's eye taken to where it
    looks on from as the game takes it."""
    adversary, rng = self.adversary, self._rng
    self._told('begins')
    strokes, home = _aimedAt(lie)
    ball = lie.balls[lie.cueName]
    adversary.begins(lie.cueName, lie.balls, lie.pins, None)
    self._eye = self._vantage.seeing(home, adversary.places(), strokes)
    adversary.watchedFrom(self._eye)
    if ends == 'sent back':
      self._goesOn(rng.uniform(0.0, 3.5))
      return
    self._goesOn(rng.uniform(0.0, 4.0))
    self._told('decided')
    decision = lie.decision
    adversary.decided(decision.ball, decision.aim, decision.speed,
                      decision.top, decision.side, decision.rise)
    self._eye = self._vantage.seeing(
      self._eye, adversary.places(), ((ball, decision.aim),), self._eye)
    adversary.watchedFrom(self._eye)
    left = adversary.meets - adversary.clock
    if ends == 'called off':
      self._goesOn(rng.uniform(0.0, left - 0.05))
      self._told('dropped')
      adversary.dropped()
      return
    while adversary.over() is None:
      self._frame()
    self._told('struck')
    rolling = RollingBalls(lie, self._now() - adversary.over(), 14.0)
    rolling.now = math.inf
    self._shown = lambda seconds: rolling.shown(self._now() + seconds)
    adversary.struck(self._shown)
    adversary.watches(self._shown)
    self._goesOn(rng.uniform(1.3, 3.4))


def _aimedAt(lie: object) -> tuple:
  """Returns the strokes at every other ball of 'lie', each (ball, way),
  and where the player's camera is that aims the first of them."""
  ball = lie.balls[lie.cueName]
  strokes = tuple((ball, _wayTo(ball, place))
                  for name, place in lie.balls.items()
                  if name != lie.cueName)
  way = strokes[0][1]
  return strokes, (ball[0] - 1826.0 * way[0], 555.0,
                   ball[2] - 1826.0 * way[2])


def _wayTo(ball: tuple, place: tuple) -> tuple:
  """Returns the way along the cloth from 'ball' to 'place'."""
  x, z = place[0] - ball[0], place[2] - ball[2]
  long = math.hypot(x, z)
  return x / long, 0.0, z / long
