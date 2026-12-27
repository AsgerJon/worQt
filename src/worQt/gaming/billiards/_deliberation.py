"""
Deliberation is one decision of the computer opponent, thought out a
step at a time, in the window's own process or in a worker's.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import os
import random
from typing import TYPE_CHECKING

from ._carom_opponent import CaromOpponent
from ._imagination import Imagination
from ._kegle_opponent import KegleOpponent
from ._kegle_referee import Streak
from ._lag_finder import LagFinder

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator

  from ._carom_table import Ball
  from ._cue import Cue
  from ._decision import Decision
  from ._kegle_table import KegleTable
  from ._motion import Motion
  from ._skill import Skill
  from ._stepped_motion import SteppedMotion

#  What may be asked of the opponent: a three-cushion stroke, a
#  keglebillard stroke, or a lag.
KINDS = ('carom', 'kegler', 'lag')
#  How much lower than its asker a worker thinking sets itself in the
#  system's order of who runs first (the user, after a machine went
#  down under load: "one core on low priority"): the game's window and
#  everything else on the machine come before the opponent's thinking.
NICENESS = 10
#  How a lag is struck: rolling, no English.
_LAG_TOP = 0.42


class Deliberation:
  """
  Deliberation is one decision of the computer opponent (the user's
  ask: "An AI opponent"): what is asked, 'kind', one of 'KINDS'; the
  ball it plays, 'cue'; in three-cushion whether the shot is an
  'opening', where red is met first; in keglebillard how the series
  stands, 'streak', and whether red is 'inHand', to be put down first;
  the hand that plays, 'skill'; and the 'seed' its hand's slips are
  drawn from, so the same deliberation over the same balls gives the
  same stroke. It thinks on the real engine ('Imagination': 'motion',
  'cue stick' and keglebillard's table 'kegle'), through the same cue
  and referee as the player.

  It is thought out by 'stretches(balls)', the balls as they lie: a
  step at a time, yielding ('thinking', strokes played, strokes it may
  play) as it goes and last ('answer', the answer). The name and the
  shape are those a 'Recorder' has, so a 'ShotWorker' thinks it out in
  a process of its own, as it plays a shot: streamed back as it comes,
  never waited for, dropped when another is asked. Thought out in a
  worker, that process is set 'NICENESS' lower in the system's order
  once, so the thinking never crowds the window. 'answered(balls)'
  thinks it out here and now and returns the answer.

  The answer is a dict of plain values: 'kind'; 'cue'; 'aim', the way
  the stroke is struck, along the cloth, of length one; 'speed' mm/s;
  'top' and 'side'; all four AS EXECUTED by the hand ('Skill.executed')
  from the stroke 'meant' (angle in radians, speed, top, side);
  'found', whether a stroke that scores as meant was found; 'played',
  the strokes played in the head; 'place', where red in hand is put
  down, else 'None'; and 'idea', the stroke in a player's words
  (English, for logs).
  """

  __slots__ = ('kind', 'motion', 'stick', 'kegle', 'cue', 'opening',
               'streak', 'inHand', 'skill', 'seed')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, kind: str, motion: Motion | SteppedMotion,
               stick: Cue, kegle: KegleTable | None, cue: str, opening: bool,
               streak: Streak | None, inHand: bool, skill: Skill,
               seed: int) -> None:
    """The '__init__' method keeps what is asked; a kind not in 'KINDS'
    raises, and a keglebillard stroke asked without its table."""
    if kind not in KINDS:
      raise ValueError("a deliberation is one of %r, not %r" % (
        KINDS, kind))
    if kind == 'kegler' and kegle is None:
      raise ValueError('a keglebillard stroke is thought out on a '
                       'keglebillard table: none was given')
    self.kind = kind
    self.motion = motion
    self.stick = stick
    self.kegle = kegle
    self.cue = cue
    self.opening = True if opening else False
    self.streak = Streak() if streak is None else streak
    self.inHand = True if inHand else False
    self.skill = skill
    self.seed = int(seed)

  def __reduce__(self, ) -> tuple:
    """Lets a deliberation be handed to another process."""
    return Deliberation, (self.kind, self.motion, self.stick, self.kegle,
                          self.cue, self.opening, self.streak,
                          self.inHand, self.skill, self.seed)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def stretches(self, balls: tuple[Ball, ...]) -> Iterator[tuple]:
    """The 'stretches' method thinks the decision out for 'balls' as
    they lie, a step at a time: it yields ('thinking', strokes played,
    strokes it may play) after each stroke played in the head, and last
    ('answer', the answer). In a worker's process it first sets that
    process lower in the system's order, once."""
    _lowered()
    imagination = Imagination(self.motion, self.stick, self.kegle)
    balls = tuple(balls)
    if self.kind == 'lag':
      yield 'answer', self._lagged(imagination, balls)
      return
    if self.kind == 'carom':
      steps = CaromOpponent(imagination).deciding(
        balls, self.cue, self.opening, self.skill)
    elif self.inHand:
      steps = KegleOpponent(imagination).decidingInHand(
        balls, self.streak, self.skill)
    else:
      steps = KegleOpponent(imagination).deciding(
        balls, self.streak, False, self.skill)
    decision = None
    for step in steps:
      if isinstance(step, tuple):
        yield 'thinking', step[0], step[1]
      else:
        decision = step
    yield 'answer', self._answer(decision)

  def answered(self, balls: tuple[Ball, ...]) -> dict:
    """The 'answered' method thinks the decision out for 'balls' here
    and now and returns the answer."""
    last = None
    for last in self.stretches(balls):
      pass
    return last[1]

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _answer(self, decision: Decision) -> dict:
    """Returns the answer 'decision' comes to: its stroke as the hand
    executes it."""
    chosen = decision.chosen
    return self._executed(chosen.stroke(), decision.found,
                          decision.evaluations, decision.place,
                          chosen.idea)

  def _lagged(self, imagination: Imagination, balls: tuple) -> dict:
    """Returns the answer to a lag: the ball 'cue' struck straight down
    the table as hard as 'LagFinder' finds for this hand."""
    ball = {each.name: each for each in balls}[self.cue]
    speed = LagFinder(imagination).found(ball, self.skill)[0]
    return self._executed((-0.5 * math.pi, speed, _LAG_TOP, 0.0), True,
                          imagination.count, None, 'a lag')

  def _executed(self, meant: tuple, found: bool, played: int,
                place: tuple | None, idea: str) -> dict:
    """Returns the answer for the stroke 'meant', as the hand executes
    it, its slips drawn from the seed."""
    rng = random.Random(self.seed)
    angle, speed, top, side = self.skill.executed(rng, *meant)
    return {'kind': self.kind, 'cue': self.cue,
            'aim': (math.cos(angle), math.sin(angle)), 'speed': speed,
            'top': top, 'side': side, 'meant': tuple(meant),
            'found': True if found else False, 'played': int(played),
            'place': place, 'idea': idea}


#  Whether this process has been set lower in the system's order.
_LOWERED = [False]


def _lowered() -> None:
  """Sets this process 'NICENESS' lower in the system's order, once,
  if it is a worker's: a process spawned by another, never the game's
  own, and only where the system has such an order."""
  if _LOWERED[0]:
    return
  _LOWERED[0] = True
  import multiprocessing
  if multiprocessing.parent_process() is None:
    return
  if hasattr(os, 'nice'):
    os.nice(NICENESS)
