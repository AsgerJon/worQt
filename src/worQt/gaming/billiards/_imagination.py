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
from ._kegle_motion import KegleMotion
from ._kegle_referee import KegleReferee
from ._kegle_rehearsal import KegleRehearsal
from ._motion import Motion
from ._referee import Referee, Rules, Shot
from ._stance_library import StanceLibrary
from ._stepped_kegle_motion import SteppedKegleMotion
from ._stepped_kegle_rehearsal import SteppedKegleRehearsal
from ._stepped_motion import SteppedMotion

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._carom_table import Ball
  from ._cue import Cue
  from ._kegle_referee import Streak
  from ._kegle_table import KegleTable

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
  over ('Clearance.leastRise'), and the stroke is played so. What the
  stick does is asked of a 'StanceLibrary', which reckons it compiled
  and to the last digit as 'Cue' and 'Clearance' do.

  'carom' plays a three-cushion stroke and 'caroms' many of them, from
  the same balls, in one go, each as 'carom' would and for less;
  'kegler' plays a keglebillard stroke on the table 'kegle', red struck,
  'alone' one ball by itself (the lag). 'count' is how many strokes have
  been played in it, 'engineName' which engine it is.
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
    self.stances = StanceLibrary.shared(cue, self.clearance)
    self.referee = Referee(Rules(), motion)
    self.count = 0
    self.kegleRehearsal = None
    self.kegleReferee = None
    self.kegleGame = None
    if kegle is not None:
      self.kegleRehearsal = self._rehearsalOf(kegle)
      self.kegleReferee = KegleReferee(kegle)
      self.kegleGame = KegleGame(kegle)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def engineName(self, ) -> str:
    """The 'engineName' method returns which engine strokes are played
    on, by the name the window's menu 'Physics' has for it: 'classic'
    the game's own, 'stepped' the stepped table. What a stroke costs,
    and which paces score, is the engine's ('RacePlan'). Another
    motion raises."""
    if isinstance(self.motion, SteppedMotion):
      return 'stepped'
    if isinstance(self.motion, Motion):
      return 'classic'
    raise TypeError('no engine is known by the name of %r'
                    % (type(self.motion),))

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
    stance = (math.cos(angle), math.sin(angle),
              *self.cue.hitOf(top, side))
    return self.stances.risesOf(ball, (stance,))[0]

  def carom(self, balls: tuple, cue: str, angle: float, speed: float,
            top: float, side: float, opening: bool) -> tuple:
    """The 'carom' method plays the three-cushion stroke and returns
    the referee's 'Call', the touches and the balls at rest, their dots
    not to be gone by ('Motion.playedAll'); 'opening' tells the referee
    the shot is a break."""
    return self.caroms(balls, cue, ((angle, speed, top, side),),
                       opening)[0]

  def caroms(self, balls: tuple, cue: str, strokes: tuple,
             opening: bool) -> list[tuple]:
    """The 'caroms' method plays each of 'strokes', (angle, speed, top,
    side), from 'balls' as they lie, all in one go, counts every one, and
    returns for each what 'carom' returns of it, the very same."""
    balls = tuple(balls)
    index = [ball.name for ball in balls].index(cue)
    tables = [(*balls[:index], ball, *balls[index + 1:])
              for ball in self.stances.sent(balls[index], strokes)]
    self.count += len(tables)
    out = []
    for (angle, _, _, _), (after, touches) in zip(
        strokes, self.motion.playedAll(tables, _LONGEST)):
      shot = Shot(cue, cue, balls, touches, after, opening,
                  math.cos(angle), math.sin(angle), False, False)
      out.append((self.referee.call(shot), touches, after))
    return out

  def kegler(self, balls: tuple, angle: float, speed: float, top: float,
             side: float, streak: Streak, inHand: bool) -> tuple:
    """The 'kegler' method plays the keglebillard stroke, red struck,
    and returns the referee's 'KegleCall', the touches and the balls at
    rest, their dots not to be gone by ('KegleRehearsal', or, on the
    stepped table, 'SteppedKegleRehearsal'); 'streak' is
    how the series stands, 'inHand' whether red was put down by hand. A
    stroke that is surely a foul of red's is played no further: the
    touches and the balls are then those till there. An imagination
    given no keglebillard table raises."""
    if self.kegleRehearsal is None:
      raise ValueError('this imagination was given no keglebillard '
                       'table to play on')
    self.count += 1
    struck = self.struckOf(balls, 'red', angle, speed, top, side)
    shot, after = self.kegleRehearsal.played(struck, inHand)
    return self.kegleReferee.call(shot, streak), shot.touches, after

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

  def _rehearsalOf(self, kegle: KegleTable) -> (
      KegleRehearsal | SteppedKegleRehearsal):
    """Returns what plays keglebillard's strokes through on 'kegle', by
    the engine of the 'motion'."""
    if isinstance(self.motion, SteppedMotion):
      return SteppedKegleRehearsal(SteppedKegleMotion(kegle, self.motion))
    return KegleRehearsal(KegleMotion(kegle, self.motion))

  def _sent(self, ball: Ball, angle: float, speed: float, top: float,
            side: float) -> Ball:
    """Returns 'ball' struck as 'Cue.sent' strikes it, to leave along
    'angle' at 'speed' mm/s, at 'top' and 'side', the stick's butt
    lifted as far as the cushion behind the ball makes it."""
    return self.stances.sent(ball, ((angle, speed, top, side),))[0]
