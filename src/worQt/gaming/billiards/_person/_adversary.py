"""
Adversary is the opponent as a person in the room: in his chair while the
table is the other player's, at the table while it is his, and the clock
he goes by.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import Callable

from ._carryover import Carryover
from ._intermission import Intermission
from ._shot_decision import ShotDecision
from ._situation import Situation
from ._table_geometry import TableGeometry
from ._table_turn import TableTurn
from ._vantage import SITTING, STANDING
from ._vectors import wayOf

#  s, CHOICES. His hand is on the cloth 'LAID' before he strikes: no ball
#  may roll there any longer. After a stroke he has got up and may begin
#  another turn 'UPRIGHT' later.
LAID = 1.85
UPRIGHT = 1.9
#  He is told his stroke so much sooner than would just do: come early to
#  the ball he stands by it till he may bend.
EARLY = 0.3
STICK = (290.0, 200.0)  # mm to his right and before him his stick is
_MANY = 8  # places told along a way of his


class Adversary:
  """
  Adversary is at the table of 'kind', from the start in the chair by the
  wall ('Intermission'), and plays turns ('TableTurn') as he is told, one
  going over into the next, and into sitting down and getting up, without
  a jump, whatever moment it comes at. In the order of a game:

  - 'begins': it is his turn. He may be told so seated, on his way to the
    chair, sitting down in it or getting up, and after a stroke once he is
    'ready'; he gets up and goes to the table, thinking;
  - 'decided': his stroke; 'meets' is then when on his clock the tip meets
    the ball, infinite before and after. 'leadFor' tells beforehand how
    long that takes;
  - 'dropped': he is not to play it: he stays in the room, gets up if he
    was down on it, and stands, to be told what next: 'begins' or 'rests';
  - 'struck': the tip has met the ball, the balls roll;
  - 'rests': the table is the other player's. Once he is up he goes to his
    chair, by a way clear of the player's eye if he is told where that is,
    and sits down in it. Told so at his stroke, he drops it; told so again
    it changes nothing;
  - 'watches': where the balls are from now on, for him to follow with his
    eyes while he 'rests': told as he comes, as a shot begins and as the
    balls are laid anew.

  The clock, 'clock', in seconds, begins anew with each 'begins' and each
  'rests' and goes as 'advance' has it: as fast as the game is shown, and
  standing still where he would lay his hand down before the balls lie
  still. 'struckAt' is when on it his tip met the ball last, below nought
  once he 'rests', infinite if it met none in his turn. 'turn' is the turn
  he is at, 'None' while he 'rests'. All places are the scene's, in mm.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('kind', 'geometry', 'turn', 'clock', 'meets', 'struckAt',
               'told', '_rest', '_shown', '_before', '_joints', '_at')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, kind: str) -> None:
    """The '__init__' method takes which table he plays at, and has him in
    the chair there."""
    self.kind, self.geometry = kind, TableGeometry(kind)
    self.turn, self._rest = None, Intermission(self.geometry)
    self.clock, self.meets = 0.0, math.inf
    self.struckAt, self.told = math.inf, False
    self._shown, self._before = None, 0.0
    self._joints, self._at = None, None

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def ready(self, ) -> bool:
    """The 'ready' method tells whether he may begin a turn: he has none,
    has dropped the stroke he had, or has struck in it and got up."""
    if self.turn is None or self.turn.dropped < math.inf:
      return True
    return self.clock > self.struckAt + UPRIGHT

  def begins(self, cueName: str, balls: dict, pins: tuple,
             watcher: tuple | None, aside: bool = False) -> None:
    """The 'begins' method has him begin a turn with the ball 'cueName',
    'balls' each ball's middle by name, 'pins' the feet of those standing;
    he goes on from where he is. The player's eye is on its way to
    'watcher', which he keeps clear of; 'None' if that is not chosen yet:
    'places' then tells where he goes, a place clear of all of that is
    chosen, and 'watchedFrom' tells him, before he strikes. 'aside' has him
    think out of the way of the player, who is still at the table."""
    radius = self.geometry.table.radius
    situation = Situation(0, 0, '', self.kind, self.geometry, cueName,
                          balls, radius, pins, None, watcher,
                          tuple(balls[cueName]), None)
    self.turn = TableTurn(situation, self._handedOver(), aside)
    self._rest = None
    self.clock, self.meets = 0.0, math.inf
    self.struckAt, self.told = math.inf, False

  def rests(self, eyeAt: Callable[[float], tuple] = None) -> None:
    """The 'rests' method has him go to his chair and sit down; 'eyeAt'
    returns where the player's eye is, in the scene, so many seconds from
    now."""
    if self._rest is not None:
      return
    self.dropped()
    self._rest = Intermission(self.geometry, self._handedOver(), eyeAt)
    self.turn = None
    self.meets, self.told = math.inf, False
    self.struckAt -= self.clock
    self.clock = 0.0
    if self._shown is not None:
      self.watches(self._shown)

  def dropped(self, ) -> None:
    """The 'dropped' method calls off the stroke he was told, if he has not
    struck it."""
    if not self.told or self.struckAt < math.inf:
      return
    self.turn.drops(self.clock)
    self.meets, self.told = math.inf, False
    self._joints = self._at = None

  def watches(self, shown: Callable[[float], dict]) -> None:
    """The 'watches' method has him follow the balls with his eyes where
    'shown' has them, every ball's place by name so many seconds from now,
    below nought some time ago: he asks for the last half second. It is to
    go on telling of these balls, not of others laid later: those he is
    told of anew, and his look goes over to them."""
    self._shown = shown
    if self._rest is not None:
      self._rest.lookout.turns(self.clock, self._timed(shown))
      self._joints = self._at = None

  def decided(self, ball: tuple, aim: tuple, speed: float, top: float,
              side: float, rise: float, rolling: float = 0.0) -> None:
    """The 'decided' method tells him his stroke: the ball's middle, the
    way along the cloth, the speed in mm/s, the point struck and the
    rise in degrees; the last ball 'rolling' on for so many seconds, he
    lays his hand down no sooner."""
    decision = ShotDecision(ball, self.geometry.table.radius, aim, speed,
                            top, side, rise)
    #  Red in hand is put down somewhere else than it lay.
    self.turn.situation.balls[self.turn.situation.cueName] = tuple(ball)
    soonest = self.clock + rolling + LAID if rolling > 0.0 else -math.inf
    self.meets = float(self.turn.decided(self.clock, decision, soonest))
    self.told = True
    self._joints = self._at = None

  def watchedFrom(self, eye: tuple) -> None:
    """The 'watchedFrom' method tells him where the player's eye is taken
    to now, to step back out of its way."""
    self.turn.situation.watcher = tuple(eye)

  def struck(self, shown: Callable[[float], dict]) -> None:
    """The 'struck' method tells him the tip has met the ball, and that
    'shown' has every ball's place by name so many seconds from now."""
    met = self.meets
    self.struckAt, self.meets = met, math.inf
    self.turn.struck(met, self._timed(shown))
    self._joints = self._at = None

  def leadFor(self, ball: tuple, aim: tuple) -> float:
    """The 'leadFor' method returns how many seconds before the last ball
    lies still he may be told a stroke at 'ball', (x, y, z), along 'aim'
    along the cloth: by as much as he has to get up and walk to it, his
    hand is later on the cloth."""
    return self.turn.struckIn(self.clock, ball, aim) - LAID + EARLY

  def advance(self, seconds: float, resting: bool) -> None:
    """The 'advance' method moves his clock on by 'seconds'; while the
    balls are not 'resting' no further than to where he lays his hand
    down, and no further than that by which the strike is due."""
    until = self.clock + seconds
    if self.meets < math.inf:
      if not resting:
        until = min(until, self.meets - LAID)
      until = min(until, self.meets + seconds)
    self.clock = max(until, self.clock)

  def held(self, ) -> None:
    """The 'held' method has him wait with the tip at the ball: the game
    did not let him strike."""
    self.clock = min(self.clock, self.meets)

  def over(self, ) -> float | None:
    """The 'over' method returns how many seconds ago the tip met the
    ball, the stroke not struck yet; 'None' before."""
    if self.clock < self.meets:
      return None
    return self.clock - self.meets

  def phase(self, ) -> str:
    """The 'phase' method returns the word for what he does."""
    return self._stance().phaseAt(self.clock)

  def joints(self, ) -> dict:
    """The 'joints' method returns where every joint of him is now, by
    name."""
    if self._at != self.clock:
      self._joints = self._stance().jointsAt(self.clock)
      self._at = self.clock
    return self._joints

  def places(self, ) -> tuple:
    """The 'places' method returns where he is, and then where he will be
    as far as he knows: along the way he walks and, once he has his
    stroke, until it is struck; each (x, z)."""
    here, at = self.joints(), self._stance().at
    found = [(here[name][0], here[name][2]) for name in ('pelvis', 'head')]
    until = self.meets if self.told and self.meets < math.inf else at.ends()
    left = max(until - self.clock, 0.0)
    if left > 0.0:
      found += [at.placeAt(self.clock + left * k / _MANY)
                for k in range(1, _MANY + 1)]
    if self.told and self.meets < math.inf:
      down = self.turn.jointsAt(self.meets)
      found += [(down[name][0], down[name][2]) for name in ('pelvis',
                                                           'head')]
    return tuple(found)

  def placeIn(self, seconds: float) -> tuple[float, float]:
    """The 'placeIn' method returns where he walks, stands or sits so many
    seconds from now, as far as he knows, (x, z)."""
    return self._stance().at.middleAt(self.clock + seconds)

  def apartFrom(self, eye: tuple, seconds: float = 0.0) -> float:
    """The 'apartFrom' method returns how far he will be from 'eye', so
    many seconds from now: from the middle of him, up to the crown, or
    from anything between that and the stick in his hand."""
    at, moment = self._stance().at, self.clock + seconds
    (x, z), ahead = at.middleAt(moment), wayOf(at.yawAt(moment))
    down = at.course.shareAt(moment)
    right, forth = STICK
    stickX = -right * ahead[2] + forth * ahead[0]
    stickZ = right * ahead[0] + forth * ahead[2]
    offX, offZ = eye[0] - x, eye[2] - z
    share = (offX * stickX + offZ * stickZ) / (right ** 2 + forth ** 2)
    share = min(max(share, 0.0), 1.0)
    high = STANDING + down * (SITTING - STANDING)
    return math.hypot(offX - share * stickX, offZ - share * stickZ,
                      max(eye[1] - high, 0.0))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _stance(self, ) -> TableTurn | Intermission:
    """Returns what he is at."""
    return self._rest if self.turn is None else self.turn

  def _handedOver(self, ) -> Carryover:
    """Returns what he is at, for the next to go on from. What he was at
    before that, if it is over, is let go of: else a game would be kept
    from its first turn on."""
    stance = self._stance()
    before = stance.carryover
    if before is not None and before.over(self.clock):
      before.forgets()
    self._joints = self._at = None
    self._before += self.clock
    return Carryover(stance, self.clock)

  def _timed(self, shown: Callable[[float], dict]) -> Callable:
    """Returns 'shown', told from now on, as a function of the clock as it
    goes now, whatever clock he goes by later."""
    before = self._before
    return lambda moment: shown(before + moment - self._before - self.clock)
