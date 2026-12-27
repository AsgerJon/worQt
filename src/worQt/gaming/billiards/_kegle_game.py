"""
KegleGame is a keglebillard game as it is played, shot by shot: the
match kept, how the balls lie for each shot, and the call on each.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import NamedTuple, TYPE_CHECKING

from ._carom_table import Ball, isParked
from ._kegle_match import DISTANCES, KegleMatch
from ._kegle_referee import KegleCall, KegleReferee, KegleShot
from ._kegle_table import KegleTable
from ._phrasebook import ENGLISH, Phrasebook
from ._referee import FROZEN

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._kegle_motion import KegleRecorder
  from ._recorder import Recording

#  mm of air, past a ball's width, in each step along the head string
#  to a free place for red in hand, so red never comes down frozen to a
#  ball a step away.
HAND_AIR = 1.0


class KegleGame(NamedTuple):
  """
  KegleGame is a keglebillard game on 'table', its 'match' kept
  ('KegleMatch'), the game loop as three-cushion's is in the window: it
  never changes, each step returns the game after it.

  The players lag exactly as in three-cushion (the user; 2.1),
  'lagBalls'; the winner chooses who lays out, 'chosen'; the layout has
  the whites on their spots and red in hand, 'layoutBalls'. Red in hand,
  at the layout as after it went into a pocket (the user), is put down
  within a quarter of either short cushion, clear of the whites,
  'redPlaced'. 'shotOf' reads a recorded shot as the referee sees it:
  the touches, the pins left down, whether red was in hand and from
  where, and whether red had crossed the middle line as it first struck
  a white; 'called' calls it as the series stands; 'judged' keeps the
  match and lays the balls for the next shot: from the layout again
  after a ball off the table or for the other's last series, red in
  hand again after it went into a pocket, else as they lie, a white gone
  into a pocket back on its spot ('unparked'). A ball gone off the table
  over a cushion comes back as one gone into a pocket does; in a game all
  are laid out anew after one (11).

  No ball is ever laid on another. A white gone into a pocket goes back
  on its spot only while the spot is free: taken, the white waits off
  the table, in its pocket, until the shot that frees the spot is over
  (9.2). Red in hand comes down on the layout's place, or, a white
  lying there, on the nearest free place along the head string, never
  left in its pocket. The player at the table may ask for a new layout
  while red lies on the spot of a white that waits (9.1) or frozen to
  a ball (7.3): 'layoutRight' tells whether he may, 'laidAnew' lays it.
  """

  table: KegleTable = KegleTable()
  match: KegleMatch = KegleMatch()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def begun(self, ) -> KegleGame:
    """The 'begun' method returns the game begun anew, lagging for the
    layout, to the match's distance."""
    return KegleGame(self.table, self.match.begun())

  def withDistance(self, distance: int) -> KegleGame:
    """The 'withDistance' method returns the game begun anew to
    'distance', one of 'DISTANCES'."""
    match = KegleMatch(self.match.names, distance)
    return KegleGame(self.table, match.begun())

  def nextDistance(self, ) -> KegleGame:
    """The 'nextDistance' method returns the game begun anew to the next
    distance there is, after the last the first (the user: 200 to 800 in
    hundreds)."""
    index = DISTANCES.index(self.match.distance) if (
      self.match.distance in DISTANCES) else -1
    return self.withDistance(DISTANCES[(index + 1) % len(DISTANCES)])

  def lagBalls(self, ) -> tuple[Ball, Ball, Ball]:
    """The 'lagBalls' method returns the balls as the players lag, as
    for three-cushion (the user): the whites on the head string, red on
    the foot spot."""
    return self.table.table.lagPosition()

  def layoutBalls(self, ) -> tuple[Ball, Ball, Ball]:
    """The 'layoutBalls' method returns the balls laid out: the whites
    on their spots, red in hand at the head end, to be put down where
    the player likes ('redPlaced')."""
    return self.table.opening()

  def redPlaced(self, balls: tuple[Ball, ...], x: float,
                y: float) -> tuple[Ball, ...] | None:
    """The 'redPlaced' method returns 'balls' with red put down by hand
    at 'x', 'y', within a quarter of either short cushion and clear of
    the other balls; 'None' where it may not lie."""
    if not self.table.inHand(x, y):
      return None
    reach = 2.0 * self.table.table.radius
    for ball in balls:
      if ball.name != 'red' and math.hypot(ball.x - x, ball.y - y) < reach:
        return None
    return tuple(Ball('red', x, y, ball.turn) if ball.name == 'red'
                 else ball for ball in balls)

  def lagged(self, ball: str) -> KegleGame:
    """The 'lagged' method returns the game after a lag won by 'ball',
    white the first player's, yellow the second's; no ball, and the lag
    is played again; any other ball raises ('KegleMatch.lagged')."""
    return KegleGame(self.table, self.match.lagged(ball))

  def chosen(self, lays: bool) -> KegleGame:
    """The 'chosen' method returns the game after the lag's winner chose
    to lay out, or to let the other."""
    return KegleGame(self.table, self.match.chosen(lays))

  def shotOf(self, recording: Recording, recorder: KegleRecorder,
             inHand: bool) -> KegleShot:
    """The 'shotOf' method returns the shot 'recording', played by
    'recorder', as the referee sees it: its touches, the pins it left
    down, whether red was played from 'inHand', where from, and whether
    red had crossed the middle line as it first struck a white."""
    start = {ball.name: ball for ball in recording.ballsAt(0.0)}
    red = start.get('red')
    redFrom = (red.x, red.y) if red is not None else (0.0, 0.0)
    return KegleShot(recording.touchesOf(), recorder.fallenOf(recording),
                     inHand, redFrom, self._firstWhite(recording))

  def called(self, recording: Recording, recorder: KegleRecorder,
             book: Phrasebook = ENGLISH) -> KegleCall:
    """The 'called' method returns the referee's call on the shot
    'recording', played by 'recorder', as the series stands, in
    'book's language."""
    shot = self.shotOf(recording, recorder, self.match.inHand)
    return KegleReferee(self.table, book).call(shot, self.match.streak)

  def named(self, names: tuple) -> KegleGame:
    """The 'named' method returns the game, the players called
    'names'."""
    return KegleGame(self.table, self.match.named(names))

  def judged(self, call: KegleCall,
             balls: tuple[Ball, ...]) -> tuple[KegleGame, tuple]:
    """The 'judged' method returns the game after the shot called
    'call', the balls lying as 'balls' once all rest, and the balls as
    the next shot is played from: laid out anew, red in hand again, or
    as they lie, those gone into a pocket back on the table as
    'unparked' has them: no two on one another, red never in a
    pocket, a white only while it waits for its spot."""
    match = self.match.judged(call)
    game = KegleGame(self.table, match)
    if match.phase == 'over':
      return game, self.unparked(balls)
    if match.layout:
      return game, self.layoutBalls()
    if match.inHand:
      return game, self._backOnTable(balls, True)
    return game, self.unparked(balls)

  def unparked(self, balls: tuple[Ball, ...]) -> tuple[Ball, ...]:
    """The 'unparked' method returns 'balls' with those gone into a
    pocket, or off the table over a cushion, back on it. A white goes
    on the layout spot opposite the other white (9.1, 9.3), both whites
    gone as the layout has them, but only on a free spot: while a ball
    lies within a ball's width of it the white stays where it is kept,
    off the table, and goes back after the shot that freed the spot
    (9.2). Red comes down in hand where the layout has it (9.4), or, a
    white lying there, at the nearest free place along the head string;
    it is never left off the table. No ball is put down on another."""
    named = {ball.name: ball for ball in balls}
    red = named.get('red')
    inHand = red is not None and isParked(red.x, red.y)
    return self._backOnTable(balls, inHand)

  def layoutRight(self, balls: tuple[Ball, ...]) -> str:
    """The 'layoutRight' method returns the paragraph that gives the
    player at the table the right to a new layout before his shot from
    'balls', as 'judged' or 'unparked' left them: '7.3' while red lies
    frozen to another ball, within 'FROZEN'; '9.1' while a white gone
    into a pocket waits off the table, red lying on its spot; empty
    while he has none: the balls clear, red in hand, or the game not in
    play. He need not ask: playing on, the white waits (9.2)."""
    match = self.match
    if match.phase != 'play' or match.inHand:
      return ''
    red = {ball.name: ball for ball in balls}['red']
    if isParked(red.x, red.y):
      return ''
    reach = 2.0 * self.table.table.radius
    for ball in balls:
      if ball.name == 'red' or isParked(ball.x, ball.y):
        continue
      apart = math.hypot(ball.x - red.x, ball.y - red.y)
      if reach - apart > -FROZEN:
        return '7.3'
    for ball in balls:
      if ball.name == 'red' or not isParked(ball.x, ball.y):
        continue
      spot = self._spotOf(balls, ball.name)
      if math.hypot(red.x - spot.x, red.y - spot.y) < reach:
        return '9.1'
    return ''

  def laidAnew(self, balls: tuple[Ball, ...]) -> tuple[KegleGame, tuple]:
    """The 'laidAnew' method returns the game and the balls after the
    player at the table asked for the new layout 'layoutRight' gives
    him for 'balls': the same player plays on from the layout, red in
    hand, his series going on ('KegleMatch.laidAnew'). Without the
    right it raises."""
    if not self.layoutRight(balls):
      raise ValueError('no new layout may be asked for: red lies '
                       'neither frozen to a ball (7.3) nor on the spot '
                       'of a white gone into a pocket (9.1), or is in '
                       'hand, or the game is not in play')
    return KegleGame(self.table, self.match.laidAnew()), self.layoutBalls()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _backOnTable(self, balls: tuple[Ball, ...],
                   inHand: bool) -> tuple[Ball, ...]:
    """Returns 'balls' with each white gone into a pocket or off the
    table back on its spot if the spot is free, else left where it is
    kept, and, 'inHand', red put down in hand, wherever it was, on the
    cloth or gone from it: lifted, it takes no white's spot."""
    out = tuple(balls)
    for ball in balls:
      if ball.name == 'red' or not isParked(ball.x, ball.y):
        continue
      spot = self._spotOf(out, ball.name)
      if self._isFree(out, spot, inHand):
        out = tuple(spot if one.name == spot.name else one for one in out)
    return self._redInHand(out) if inHand else out

  def _spotOf(self, balls: tuple[Ball, ...], name: str) -> Ball:
    """Returns the white 'name', gone into a pocket or off the table,
    as it lies back on its layout spot: the spot opposite the other white
    (9.1, 9.3, 'KegleTable.respotted'), or, the other white gone too, the
    spot the layout has it on."""
    others = [ball for ball in balls if ball.name not in (name, 'red')]
    if len(others) != 1:
      raise ValueError('keglebillard has two whites: beside %r there '
                       'are %d' % (name, len(others)))
    if isParked(others[0].x, others[0].y):
      laid = self.layoutBalls()
    else:
      laid = self.table.respotted(balls, name)
    return {ball.name: ball for ball in laid}[name]

  def _isFree(self, balls: tuple[Ball, ...], spot: Ball,
              lifted: bool) -> bool:
    """Tells whether the ball 'spot' may be put down where it is: no
    other of 'balls' on the table within a ball's width of its middle;
    red, 'lifted' in hand, not counted."""
    reach = 2.0 * self.table.table.radius
    for ball in balls:
      if ball.name == spot.name or isParked(ball.x, ball.y):
        continue
      if lifted and ball.name == 'red':
        continue
      if math.hypot(ball.x - spot.x, ball.y - spot.y) < reach:
        return False
    return True

  def _redInHand(self, balls: tuple[Ball, ...]) -> tuple[Ball, ...]:
    """Returns 'balls' with red put down in hand at the place nearest
    the layout's that 'redPlaced' takes: the layout's own, or, a white
    in the way, along the head string from it, a ball's width and
    'HAND_AIR' at a time, either way; none free, which two whites
    cannot bring about, raises."""
    red = self.layoutBalls()[2]
    step = 2.0 * self.table.table.radius + HAND_AIR
    for count in range(int(self.table.table.width / step) + 1):
      for side in ((0.0,) if not count else (1.0, -1.0)):
        placed = self.redPlaced(balls, red.x + side * count * step, red.y)
        if placed is not None:
          return placed
    raise ValueError('no free place for red in hand along the head '
                     'string, the balls lying as %r' % (balls,))

  def _firstWhite(self, recording: Recording) -> tuple | None:
    """Returns, as red first struck a white in 'recording', whether it
    had crossed the middle line between the middle pockets first, and
    where across the table's length that white lay, ('crossed', 'y');
    'None' if it struck none."""
    middle = 0.5 * self.table.table.length
    names = recording.names
    if 'red' not in names:
      return None
    red = names.index('red')
    for time, touch in recording.touches:
      if touch.kind != 'ball' or 'red' not in (touch.first, touch.second):
        continue
      other = touch.second if touch.first == 'red' else touch.first
      stop = int(math.floor(time * recording.rate)) + 1
      ys = recording.placesOf(0, stop)[:, red, 1]
      start = float(ys[0]) if len(ys) else middle
      side = 1.0 if start > middle else -1.0
      crossed = bool(len(ys)) and bool(((ys - middle) * side <= 0.0).any())
      white = {ball.name: ball for ball in recording.ballsAt(time)}[other]
      return crossed, white.y
    return None
