"""
Imagination is the table the computer opponent thinks on: the real
engine, cue and referees, with every stroke played in it counted.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from ._clearance import Clearance
from ._kegle_game import KegleGame
from ._kegle_motion import KegleMotion, KegleRecorder
from ._kegle_referee import KegleReferee, KegleShot
from ._recorder import Recording
from ._referee import Referee, Rules, Shot

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._carom_table import Ball
  from ._cue import Cue
  from ._kegle_referee import Streak
  from ._kegle_table import KegleTable
  from ._motion import Motion
  from ._stepped_motion import SteppedMotion

#  Samples a second a keglebillard stroke is played at in the head: the
#  pins' count and the touches are the same at any rate, and fewer
#  samples are played faster.
_RATE = 50.0
#  Seconds a stroke is played on at the most.
_LONGEST = 60.0


class Imagination:
  """
  Imagination is the table the computer opponent thinks on. Its
  imagination IS the real engine, the one that will play the stroke,
  the game's own or the stepped table: it plays a stroke as meant,
  through the same 'cue' ('Cue.sent') on the same 'motion', the balls as
  they lie, and reads the same referee's call. What it knows is where the
  balls lie and the rules; its hand is another matter ('Skill'). Its
  stick is a stick like the player's: it lies as level as the cushion
  behind the ball lets it, its butt lifted as far as it takes to pass
  over ('Clearance.leastRise'), and the stroke is played so.

  'carom' plays a three-cushion stroke, 'kegler' a keglebillard stroke
  on the table 'kegle', red struck, 'alone' one ball by itself (the
  lag). 'count' is how many strokes have been played in it.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, motion: Motion | SteppedMotion, cue: Cue,
               kegle: KegleTable = None) -> None:
    """The '__init__' method keeps the 'motion' and the 'cue' strokes
    are played with, and keglebillard's table 'kegle', none for
    three-cushion."""
    self.motion = motion
    self.cue = cue
    self.kegle = kegle
    self.table = motion.table
    self.radius = motion.table.radius
    self.reach = motion.reach()
    self.clearance = Clearance(motion.table)
    self.referee = Referee(Rules(), motion)
    self.count = 0
    self.kegleMotion = None
    self.kegleReferee = None
    self.kegleGame = None
    if kegle is not None:
      self.kegleMotion = KegleMotion(kegle, motion)
      self.kegleReferee = KegleReferee(kegle)
      self.kegleGame = KegleGame(kegle)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def struckOf(self, balls: tuple, cue: str, angle: float, speed: float,
               top: float, side: float) -> tuple:
    """The 'struckOf' method returns 'balls' with the ball 'cue' struck
    to leave along 'angle', radians on the table, at 'speed' mm/s as a
    ball struck in the middle leaves, at 'top' and 'side', the stick's
    butt lifted as far as the cushion behind the ball makes it
    ('riseOf')."""
    return tuple(self._sent(ball, angle, speed, top, side)
                 if ball.name == cue else ball for ball in balls)

  def riseOf(self, ball: Ball, angle: float, top: float,
             side: float) -> float:
    """The 'riseOf' method returns how far, in degrees, the stick's
    butt is lifted to strike 'ball' at 'top' and 'side', drawn in to
    where the chalk holds, so it leaves along 'angle': the least that
    passes over the cushion and rail behind it, nought where a level
    stick does."""
    top, side = self.cue.hitOf(top, side)
    return self.clearance.leastRise(ball, math.cos(angle),
                                    math.sin(angle), top, side)

  def carom(self, balls: tuple, cue: str, angle: float, speed: float,
            top: float, side: float, opening: bool) -> tuple:
    """The 'carom' method plays the three-cushion stroke and returns
    the referee's 'Call', the touches and the balls at rest; 'opening'
    tells the referee the shot is a break."""
    self.count += 1
    struck = self.struckOf(balls, cue, angle, speed, top, side)
    after, touches = self.motion.played(struck, _LONGEST)
    shot = Shot(cue, cue, tuple(balls), tuple(touches), tuple(after),
                opening, math.cos(angle), math.sin(angle), False, False)
    return self.referee.call(shot), tuple(touches), tuple(after)

  def kegler(self, balls: tuple, angle: float, speed: float, top: float,
             side: float, streak: Streak, inHand: bool) -> tuple:
    """The 'kegler' method plays the keglebillard stroke, red struck,
    and returns the referee's 'KegleCall', the touches and the balls at
    rest; 'streak' is how the series stands, 'inHand' whether red was
    put down by hand. An imagination given no keglebillard table
    raises."""
    if self.kegle is None:
      raise ValueError('this imagination was given no keglebillard '
                       'table to play on')
    self.count += 1
    struck = self.struckOf(balls, 'red', angle, speed, top, side)
    recorder = KegleRecorder(self.kegleMotion, _RATE, 50, _LONGEST,
                             self.kegle.pinsPlaced(struck))
    recording = Recording(tuple(ball.name for ball in struck), _RATE)
    for stretch in recorder.stretches(struck):
      recording = recording.joined(stretch)
    if inHand:
      shot = self.kegleGame.shotOf(recording, recorder, True)
    else:
      shot = KegleShot(recording.touchesOf(),
                       recorder.fallenOf(recording))
    call = self.kegleReferee.call(shot, streak)
    return call, shot.touches, recording.last()

  def alone(self, ball: Ball, angle: float, speed: float, top: float,
            side: float) -> tuple:
    """The 'alone' method plays 'ball' by itself, struck as 'Cue.sent'
    strikes it, and returns it at rest and its touches (the lag is
    judged a ball at a time)."""
    self.count += 1
    struck = self._sent(ball, angle, speed, top, side)
    after, touches = self.motion.played((struck,), _LONGEST)
    return after[0], tuple(touches)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _sent(self, ball: Ball, angle: float, speed: float, top: float,
            side: float) -> Ball:
    """Returns 'ball' struck as 'Cue.sent' strikes it, to leave along
    'angle' at 'speed' mm/s, at 'top' and 'side', the stick's butt
    lifted as far as the cushion behind the ball makes it."""
    return self.cue.sent(ball, math.cos(angle), math.sin(angle), speed,
                         top, side, self.radius,
                         self.riseOf(ball, angle, top, side))
