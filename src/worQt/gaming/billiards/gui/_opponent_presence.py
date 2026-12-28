"""
OpponentPresence is the opponent in the room: in his chair, at the turns
he plays, and the player's eye drawn back from the table to watch them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING, Callable

from .. import Ball, KegleTable
from .._carom_table import isParked
from .._club_chair import HIGH
from .._person import EYE, HURRY, SITTING, STANDING
from .._person import Adversary, BallFootage, Onlooker, TableGeometry
from .._person import Vantage, openSide
from ._opponent_scene import OpponentScene

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from .._recorder import Recording
  from ._table_view import TableView

#  s and mm, CHOICES.
FADES = 0.3  # he comes and goes in this time where he cannot walk
STAYS = 1.3  # after the stroke the player looks on at the least
SITS = 2.0  # a game begun he is seen in his chair before he goes to the lag
NEAREST = 750.0  # one so near before the eye is not drawn
LOOKS = 6  # moments of the next 'FADES' looked at: the eye goes by quickly
CHALKS = 135.0  # his fingers this near the tip, he chalks it
SET_DOWN = (2.12, 1.66)  # before the strike red goes from hand to cloth
CROWN = 125.0  # from the skull's middle to over the crown
AT_FIRST = (0.0, EYE, 2700.0)  # an eye, till the scene tells where it is
#  What he does while he and his chair are seen, or not, as one.
IN_CHAIR = ('sitting down', 'seated', 'getting up')


class OpponentPresence:
  """
  OpponentPresence keeps an 'Adversary' at the table shown in 'view', in
  his chair from the start of a game on, and the player's eye, an
  'Onlooker', and hands the scene both, 'OpponentScene'. The window
  tells it how the game goes:

  - 'attends', every frame of a game against the computer: he is there;
  - 'shows', every frame: the balls as they are shown, which he follows;
  - 'begins': it is his turn, from these balls, or his and the player's,
    who is at the table still; 'decides': his stroke is known; 'dropped':
    he is not to play it; 'advance' moves him on and tells once the tip has
    met the ball; 'struck': the balls roll;
  - 'falls': a ball goes over the rail, to be seen, till it has 'fallen';
  - 'seen', every frame: whether the player steps back to watch, or is at
    the table; whether the turn is 'his', from the first thought till his
    ball has rolled: once it is not he goes to his chair and sits down;
  - 'gone': he is to leave, 'atOnce' without being seen to.

  At the table the player is never in his way: one who would stand
  before the player's eye, or between it and the table, or is about to, is
  not seen till he is out of it, nor is a chair, the man in it and the
  chair as one. Red in hand he has in his hand, and puts it down as he
  bends to play it.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('_view', '_scene', '_onlooker', '_adversary', '_vantages',
               '_solid', '_chairSolid', '_leaving', '_lie', '_inHand',
               '_ball', '_strokes', '_fall', '_footage', '_done')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, view: TableView) -> None:
    """The '__init__' method takes the 'view' of the table."""
    self._view, self._scene = view, OpponentScene(view)
    self._onlooker, self._adversary = Onlooker(), None
    self._vantages = {}
    self._solid, self._chairSolid, self._leaving = 0.0, 1.0, False
    self._lie = self._ball = self._fall = None
    self._strokes = ()
    self._inHand = self._done = False
    self._footage = BallFootage(())

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @property
  def kind(self, ) -> str:
    """The 'kind' property is the game whose table he is at, empty while
    he is not there."""
    return '' if self._adversary is None else self._adversary.kind

  @property
  def cueName(self, ) -> str:
    """The 'cueName' property is the ball he plays this turn."""
    return self._lie[1]

  @property
  def told(self, ) -> bool:
    """The 'told' property tells whether he knows the stroke he is to
    play and has not struck it yet."""
    adversary = self._adversary
    return (adversary is not None and not self._leaving
            and adversary.meets < math.inf)

  @property
  def watching(self, ) -> bool:
    """The 'watching' property tells whether the player's eye is drawn
    back from the table, or on its way there."""
    return self._onlooker.drawn

  @property
  def share(self, ) -> float:
    """The 'share' property is how much of the way back the eye is."""
    return self._onlooker.share

  @property
  def adversary(self, ) -> Adversary | None:
    """The 'adversary' property is the opponent; 'None' while he is not
    there."""
    return self._adversary

  def strikesIn(self, ) -> float:
    """The 'strikesIn' method returns how many seconds of his own there
    are till the tip meets the ball; infinite while he knows no
    stroke."""
    if not self.told:
      return math.inf
    return self._adversary.meets - self._adversary.clock

  def attends(self, kind: str) -> bool:
    """The 'attends' method has him at 'kind's table, in his chair, if he
    is not there already, and tells whether he is there: not before he
    has left who was to be 'gone'."""
    if self._leaving:
      return False
    if self._adversary is None:
      self._adversary = Adversary(kind)
      self._lookedOn()
    return True

  def shows(self, balls: tuple[Ball, ...], shot: object = None,
            recording: Recording = None, seconds: float = 0.0,
            falls: dict = None) -> None:
    """The 'shows' method tells what is shown now, as 'BallFootage' takes
    it: the balls, and the shot under way, if one is. Other footage than
    till now, he looks over to it."""
    shown = balls, shot, recording, seconds, falls
    if not self._footage.goesOn(*shown):
      self._footage = BallFootage(*shown)
      self._lookedOn()

  def begins(self, kind: str, cueName: str, balls: tuple[Ball, ...],
             inHand: bool, aside: bool = False) -> bool:
    """The 'begins' method has him begin his turn at 'kind's table with
    the ball 'cueName' from 'balls', in his hand if 'inHand', once he
    has done with the one before, and tells whether he has; asked again
    of the same lie, his stroke not struck, it only tells. 'aside' has him
    come up beside the table while the player is still at it, at a lag;
    seen in his chair for a moment first."""
    lie = (kind, cueName, tuple(balls), inHand)
    if not self.attends(kind):
      return False
    adversary = self._adversary
    if lie == self._lie and adversary.struckAt == math.inf:
      return True
    if aside and adversary.turn is None and adversary.clock < SITS:
      return False
    if self.told or not (adversary.ready()
                         or adversary.struckAt == math.inf):
      return False  # still at the stroke before, or getting up from it
    places = self._placesOf(balls)
    if cueName not in places:
      return False
    geometry, pins = adversary.geometry, ()
    if kind == 'kegler':
      kegle = KegleTable(geometry.table)
      spots = kegle.pinSpots()
      pins = tuple(geometry.scenePlace(*spots[k], 0.0)
                   for k in kegle.pinsPlaced(balls))
    ball = places[cueName]
    self._strokes = tuple(
      (ball, _wayTo(ball, place)) for name, place in places.items()
      if name != cueName)
    adversary.begins(cueName, places, pins, None, aside)
    self._setDown()
    self._lie, self._inHand, self._ball = lie, inHand, ball
    if not aside:
      self._stepsBack()
    return True

  def leadFor(self, ball: tuple, aim: tuple) -> float:
    """The 'leadFor' method returns how many seconds before the last ball
    lies still he may be told a stroke at 'ball', (x, y, z), along 'aim'
    along the cloth ('Adversary.leadFor')."""
    return self._adversary.leadFor(ball, aim)

  def decides(self, ball: tuple, aim: tuple, speed: float, top: float,
              side: float, rise: float, rolling: float) -> None:
    """The 'decides' method tells him his stroke: the ball's middle and
    the way along the cloth, in the scene, the speed in mm/s, the point
    struck and the rise in degrees, the last ball 'rolling' on for so many
    seconds of his; the player's eye goes where that is seen well."""
    self._adversary.decided(ball, aim, speed, top, side, rise, rolling)
    self._ball, self._strokes = ball, ((ball, aim),)
    self._stepsBack()

  def advance(self, seconds: float, resting: bool) -> float | None:
    """The 'advance' method moves him on by 'seconds', the balls all
    'resting' or not, and returns, once the tip has met the ball, how
    long ago; 'None' before, and once he 'struck'."""
    if self._adversary is None:
      return None
    self._adversary.advance(seconds, resting)
    return self._adversary.over() if self.told else None

  def struck(self, ) -> None:
    """The 'struck' method tells him his ball is off, the shot 'shows'
    told of last."""
    self._adversary.struck(self._followed())

  def dropped(self, ) -> None:
    """The 'dropped' method calls off the stroke he was told: he gets up
    from it, and stays, to begin again or to go to his chair."""
    if self._adversary is not None:
      self._adversary.dropped()
    self._setDown()
    self._lie = None

  def held(self, ) -> None:
    """The 'held' method has him wait, the tip at the ball."""
    self._adversary.held()

  def falls(self, now: tuple, ways: tuple) -> None:
    """The 'falls' method has the player step back to see a ball go off
    the table: 'now' where it is, (x, y, z), 'ways' the places on the
    floor it goes through, each (x, z), in the scene."""
    if self._fall is None:
      self._onlooker.back(self._vantage(self._kindShown()).onto(
        self._eyeNow(), ways), HURRY)
    self._fall = now

  def fallen(self, ) -> None:
    """The 'fallen' method has the player look at the opponent and the
    table again, no ball falling any more."""
    self._fall = None

  def seen(self, seconds: float, watches: bool, his: bool,
           balls: tuple[Ball, ...]) -> None:
    """The 'seen' method moves the player's eye on by 'seconds', back
    from the table while he 'watches', else to it, sends him to his chair
    once the turn is not 'his', and has the scene draw him as he is now;
    'balls' as the table has them."""
    onlooker, adversary = self._onlooker, self._adversary
    if adversary is not None:
      stroked = adversary.struckAt < math.inf
      if stroked and adversary.clock < adversary.struckAt + STAYS:
        #  Never turned away from him while he is still at his stroke.
        watches, his = watches or onlooker.drawn, True
    if not watches:
      self._fall = None
      onlooker.home()
    elif not onlooker.drawn and adversary is not None:
      if adversary.turn is not None:
        self._stepsBack()
    if adversary is not None:
      #  A frame later: the game has its own to do as the turn goes over.
      if self._done and not his:
        self._rests()
      self._done = not his
    joints = None if adversary is None else adversary.joints()
    places = tuple(self._placesOf(balls).values())
    aspect = self._view.width() / max(self._view.height(), 1)
    if onlooker.drawn and self._fall is not None:
      onlooker.followed(self._fall)
    elif onlooker.drawn and joints is not None:
      x, y, z = joints['head']
      crown = x, y + CROWN, z
      if adversary.turn is None or adversary.struckAt < math.inf:
        #  The balls, him if he goes too.
        onlooker.looked(None, places, (crown,), aspect)
      else:
        needs = [joints['pelvis'], self._ball]
        if self.told:
          needs.append(joints['butt'])
        onlooker.looked(crown, tuple(needs), places, aspect)
    onlooker.advance(seconds)
    self._fades(seconds, joints)
    scene = self._scene
    if onlooker.eye is None:
      scene.watched(0.0, AT_FIRST, (0.0, 0.0, 0.0), 50.0)
    else:
      scene.watched(onlooker.share, onlooker.eye, onlooker.towards,
                    onlooker.degrees)
    if self._adversary is None or not self._view.isVisible():
      return
    scene.worn(joints, self._solid)
    scene.chalked(self._chalkAt(joints))
    if self._inHand:
      scene.carried(self._lie[1], self._carriedAt(joints))

  def gone(self, ) -> None:
    """The 'gone' method has him leave, whatever he was at: he strikes no
    more, and his chair stands empty."""
    self._leaving = self._adversary is not None
    if not self._leaving:
      self._solid = 0.0
    self._setDown()

  def atOnce(self, ) -> None:
    """The 'atOnce' method has him gone and the eye at the table with no
    more ado: another table, or the room walked. All else has changed at
    once with it, so who 'attends' next is there at once too."""
    self._setDown()
    self._solid = self._chairSolid = None
    self._scene.seated(1.0)
    if self._adversary is None and not self._onlooker.share:
      return
    self._adversary = self._lie = self._fall = None
    self._leaving = False
    self._onlooker.atOnce()
    self._scene.watched(0.0, AT_FIRST, (0.0, 0.0, 0.0), 50.0)
    self._scene.unworn()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _kindShown(self, ) -> str:
    """Returns the game whose table is played at, somebody there or
    not."""
    return 'kegler' if self._view.sceneValue('kegler') else 'carom'

  def _vantage(self, kind: str) -> Vantage:
    """Returns the places to look from round 'kind's table."""
    kept = self._vantages.get(kind)
    if kept is None:
      kept = self._vantages[kind] = Vantage(TableGeometry(kind))
    return kept

  def _stepsBack(self, ) -> None:
    """Has the player's eye go to where the opponent's turn is seen best,
    any of the strokes he may play, and off his way; and tells him where
    that is."""
    onlooker, adversary = self._onlooker, self._adversary
    table = self._view.tableGlide()

    def nears(place: tuple) -> float:
      """Returns how near to him the eye comes on its way to 'place'."""
      return min(adversary.apartFrom(eye, seconds)
                 for seconds, eye in onlooker.wayTo(table, place))

    drawn = onlooker.eye if onlooker.drawn else None
    place = self._vantage(self.kind).seeing(
      self._eyeNow(), adversary.places(), self._strokes, drawn, nears)
    adversary.watchedFrom(place)
    onlooker.back(place)

  def _followed(self, ) -> Callable[[float], dict]:
    """Returns where the balls shown now are, by name, so many seconds from
    now: these balls, whatever is shown later."""
    footage = self._footage
    return lambda ahead: self._placesOf(footage.ballsAt(ahead))

  def _lookedOn(self, ) -> None:
    """Has him follow the balls shown now."""
    if self._adversary is not None:
      self._adversary.watches(self._followed())

  def _rests(self, ) -> None:
    """Has him go to his chair, not by where the player's eye is or goes,
    or stay in it."""
    if self._adversary.turn is not None:
      self._setDown()
      self._lie = None
      self._adversary.rests(None if self._view.sceneValue('overhead')
                            else self._eyeGlide())

  def _eyeNow(self, ) -> tuple:
    """Returns where the player's eye is now, in the scene."""
    place = self._view.sceneValue('cameraPlace')
    if place is None:
      return AT_FIRST
    return place.x(), place.y(), place.z()

  def _eyeGlide(self, ) -> Callable[[float], tuple]:
    """Returns where the player's eye will be so many seconds from now, on
    its way back from the table or to it, or there."""
    table = self._view.tableGlide()
    return lambda seconds: self._onlooker.eyeIn(table, seconds)

  def _placesOf(self, balls: tuple[Ball, ...]) -> dict:
    """Returns the middle of each of 'balls' that is on the table, in the
    scene, by name."""
    table = self._view.table
    return {ball.name: (ball.x - 0.5 * table.width, table.radius + ball.z,
                        0.5 * table.length - ball.y)
            for ball in balls if not isParked(ball.x, ball.y)}

  def _fades(self, seconds: float, joints: dict | None) -> None:
    """Has him there, or not where he would be in the player's way, or
    leaving; and his chair, the two of them as one while he is in it."""
    stands, there = self._chairClears(), not self._leaving
    if joints is not None:
      him = self._heClears()
      if self._adversary.phase() in IN_CHAIR:
        him = stands = him and stands
      there = there and him
    self._chairSolid = _faded(self._chairSolid, stands, seconds)
    self._scene.seated(self._chairSolid)
    if joints is None:
      return
    self._solid = _faded(self._solid, there, seconds)
    if self._leaving and self._solid <= 0.0:
      self._adversary = self._lie = None
      self._leaving = False
      self._scene.unworn()

  def _chairClears(self, ) -> bool:
    """Tells whether the chair is out of the player's way."""
    chair = self._vantage(self._kindShown()).geometry.chair
    place, high = (chair.x, chair.z), chair.floor + HIGH
    if self._view.sceneValue('overhead'):
      return True
    eye = self._eyeNow()
    flat = math.dist((eye[0], eye[2]), place)
    return (math.hypot(flat, max(eye[1] - high, 0.0)) > NEAREST
            and not self._hides(self._view.tableGlide()(0.0), place, high))

  def _heClears(self, ) -> bool:
    """Tells whether he is out of the player's way, and will be for as long
    as he takes to be gone."""
    if self._view.sceneValue('overhead'):
      return True
    adversary, onlooker = self._adversary, self._onlooker
    high = SITTING if adversary.phase() == 'seated' else STANDING
    table = self._view.tableGlide()
    #  An eye that stands still goes by nobody: now and then will do.
    ends = [onlooker.eyeIn(table, seconds) for seconds in (0.0, FADES)]
    looks = LOOKS if math.dist(*ends) > 1.0 else 1
    for seconds in (FADES * k / looks for k in range(looks + 1)):
      eye = onlooker.eyeIn(table, seconds)
      if adversary.apartFrom(eye, seconds) <= NEAREST:
        return False
      if self._hides(table(seconds), adversary.placeIn(seconds), high):
        return False
    return True

  def _hides(self, table: tuple, place: tuple, high: float) -> bool:
    """Tells whether one at 'place', (x, z), so 'high' over the cloth, is
    in the way of the player at the table, or on his way there, as he sees
    it from the camera at 'table'; nobody is while he looks on."""
    if self._onlooker.drawn:
      return False
    return self._vantage(self._kindShown()).hides(table, place, high)

  def _chalkAt(self, joints: dict) -> tuple | None:
    """Returns where the cube of chalk is while he chalks: on the tip;
    'None' else."""
    if self._adversary.phase() != 'thinking' or self._inHand:
      return None
    tip, butt = joints['tip'], joints['butt']
    if math.dist(joints[openSide(joints) + 'Index'], tip) > CHALKS:
      return None
    return tuple(tip[k] + 0.006 * (tip[k] - butt[k]) for k in range(3))

  def _carriedAt(self, joints: dict) -> tuple | None:
    """Returns where red is while he has it in hand: out of sight till he
    knows where to put it and is up from his chair, pushing himself up
    with that hand, then in his hand, and from there onto the cloth as he
    bends to play it; 'None' once it lies there."""
    left = self.strikesIn()
    first, last = SET_DOWN
    if left == math.inf and self._adversary.struckAt < math.inf:
      return None
    if left == math.inf or self._adversary.phase() == 'getting up':
      return 0.0, -3000.0, 0.0
    if left <= last:
      return None
    side = openSide(joints)
    hand, tips = joints[side + 'Hand'], joints[side + 'Middle']
    held = [0.45 * hand[k] + 0.55 * tips[k] for k in range(3)]
    held[1] -= 24.0
    share = min(max((first - left) / (first - last), 0.0), 1.0)
    share = share * share * (3.0 - 2.0 * share)
    return tuple(held[k] + share * (self._ball[k] - held[k])
                 for k in range(3))

  def _setDown(self, ) -> None:
    """Has the scene draw red where the table has it again."""
    if self._inHand:
      self._inHand = False
      self._scene.carried(self._lie[1], None)


def _faded(solid: float | None, there: bool, seconds: float) -> float:
  """Returns how solid one is 'seconds' after being 'solid', if he is to
  be 'there', or not; so at once if he was not looked at, 'None'."""
  if solid is None:
    return 1.0 if there else 0.0
  step = seconds / FADES if there else -seconds / FADES
  return min(max(solid + step, 0.0), 1.0)


def _wayTo(ball: tuple, place: tuple) -> tuple:
  """Returns the way along the cloth from 'ball' to 'place', of length
  one."""
  x, z = place[0] - ball[0], place[2] - ball[2]
  long = math.hypot(x, z)
  return x / long, 0.0, z / long
