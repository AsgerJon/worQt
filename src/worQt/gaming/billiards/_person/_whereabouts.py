"""
Whereabouts is where he is in the room at any moment, on his feet or in
his chair, and which way he faces.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._body_plan import ANKLE_UP
from ._footwork import Footwork
from ._posture import Posture
from ._route_choice import RouteChoice
from ._seat_course import SeatCourse
from ._seated_figure import SeatedFigure
from ._standing_figure import StandingFigure
from ._vectors import eased, softened, wayOf
from ._walk_route import TURNED, WalkRoute
from ._way_round import WayRound

#  s, CHOICES: one walk goes over into another in this time; from what he is
#  told to his first move; and what two steps take at the least.
MELTED, NOTICED, STEPPED = 0.62, 0.06, 0.72
#  His hips rise and fall more evenly than the steps would have them: s
#  before and after, and how much each counts; and as he changes his mind
#  they go over from how high they were for the old steps in this time.
EVENED = ((-0.10, 0.12), (-0.05, 0.22), (0.0, 0.32), (0.05, 0.22),
          (0.10, 0.12))
RAISED = 0.25
_ACROSS, _TOES = 104.0, 0.16  # his feet as he stands: mm, radians out


class Whereabouts:
  """
  Whereabouts is his walks ('routes', each from when it was told), one
  going over into the next so that nothing jumps when he makes up his mind
  in mid-stride; his 'footwork' under them; and his way into the chair and
  out of it, 'course'. 'postureAt' is him upright there, or as far down in
  the chair as he is.

  'continued' hands all of it on to what he does next: from that moment it
  is the same, the walk he is in goes on, but no step nor walk that was
  still to come; 'since', the seconds before, has him breathe on.

  'highAt' is how high his hips are, a little ahead of his steps: those
  told anew, 'evened' has the hips go over to them too.
  """

  __slots__ = ('geometry', 'floor', 'routes', 'footwork', 'course',
               'since', '_standing', '_sitting', '_offs')

  def __init__(self, geometry: object, place: tuple, yaw: float,
               share: float) -> None:
    """The '__init__' method has him stand at 'place', (x, z), facing
    'yaw' in radians, 'share' of the way down into a chair behind him."""
    self.geometry, self.floor = geometry, geometry.floor
    self.routes = [(-math.inf, WalkRoute(geometry, place, yaw, place, yaw,
                                         0.0, False))]
    self.footwork = Footwork(geometry, self.feetOf(place, yaw))
    self.course, self.since = SeatCourse(share), 0.0
    self._standing = StandingFigure(geometry)
    self._sitting = SeatedFigure(geometry)
    self._offs = []  # each from when, and mm the hips were higher then

  @classmethod
  def seated(cls, geometry: object) -> Whereabouts:
    """The 'seated' method returns him sitting in his chair."""
    return cls(geometry, *SeatedFigure(geometry).before(), 1.0)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def placeAt(self, seconds: float) -> tuple[float, float]:
    """The 'placeAt' method returns where he stands, (x, z)."""
    x, z = self.routes[0][1].placeAt(seconds)
    for told, route in self.routes[1:]:
      if seconds < told:
        break
      share = eased((seconds - told) / MELTED)
      other = route.placeAt(seconds)
      x, z = x + share * (other[0] - x), z + share * (other[1] - z)
    return x, z

  def middleAt(self, seconds: float) -> tuple[float, float]:
    """The 'middleAt' method returns where the middle of him is, (x, z): of
    one in his chair that is behind where he stood to sit down."""
    (x, z), down = self.placeAt(seconds), self.course.shareAt(seconds)
    chair = self.geometry.chair
    return x + down * (chair.x - x), z + down * (chair.z - z)

  def yawAt(self, seconds: float) -> float:
    """The 'yawAt' method returns the way he faces, in radians, never
    jumping."""
    yaw = self.routes[0][1].yawAt(seconds)
    for told, route in self.routes[1:]:
      if seconds < told:
        break
      share = eased((seconds - told) / MELTED)
      yaw += share * (route.yawAt(seconds) - yaw)
    return yaw

  def ends(self, ) -> float:
    """The 'ends' method returns when the last walk told is walked."""
    return self.routes[-1][1].ends

  def speedAt(self, seconds: float) -> float:
    """The 'speedAt' method returns how fast he walks."""
    one, other = self.placeAt(seconds - 0.03), self.placeAt(seconds + 0.03)
    return math.dist(one, other) / 0.06

  def standsAt(self, seconds: float) -> tuple:
    """The 'standsAt' method returns his place and the way he faces."""
    return self.placeAt(seconds), wayOf(self.yawAt(seconds))

  def whereAt(self, seconds: float) -> tuple:
    """The 'whereAt' method returns his place, the way he faces and his
    speed."""
    return *self.standsAt(seconds), self.speedAt(seconds)

  def coastedAt(self, seconds: float) -> tuple:
    """The 'coastedAt' method returns where he would come to a stand if he
    stopped at 'seconds', no farther than he was going."""
    return self.placeAt(seconds + 0.5 * MELTED)

  def stoppingAt(self, seconds: float, walk: WalkRoute) -> float:
    """The 'stoppingAt' method returns how long he takes to stop before he
    can go the way of 'walk', nought where he goes on as he went."""
    one, last = self.placeAt(seconds), self.placeAt(seconds - 0.02)
    wentX, wentZ = (one[0] - last[0]) / 0.02, (one[1] - last[1]) / 0.02
    start = walk.placeAt(walk.begins)
    on = walk.placeAt(walk.begins + 0.35)
    wayX, wayZ = on[0] - start[0], on[1] - start[1]
    against = -(wentX * wayX + wentZ * wayZ) / max(math.hypot(wayX, wayZ),
                                                   1.0)
    return 0.34 * min(max(against, 0.0) / 1400.0, 1.0)

  def walks(self, told: float, there: tuple, yaw: float, begins: float,
            turning: bool, pace: float, late: float = 0.0,
            turned: float = TURNED, choice: RouteChoice = None) -> WalkRoute:
    """The 'walks' method has him, told at 'told', walk to 'there', (x, z),
    to stand there facing 'yaw', from 'begins' on, or once he has stopped
    if he was walking the other way, at 'pace' mm/s at most, 'turning' into
    the walk or facing on, and out of it at 'turned' radians a second, to
    face 'yaw' 'late' seconds after he is there; the shortest way, or the
    one that is the 'choice's best. Returns the walk; 'steps' has him take
    the steps for it."""
    here, facing = self.coastedAt(told), self.yawAt(told)

    def made(round_: WayRound = None) -> WalkRoute:
      """Returns the walk by the way 'round_'."""
      return WalkRoute(self.geometry, here, facing, there, yaw, begins,
                       turning, pace, late, turned, round_)

    walk = made() if choice is None else choice.best(made)
    if walk.long > 1.0:
      walk = walk.delayed(self.stoppingAt(told, walk))
    #  One standing still as his clock begins has nothing to go over from.
    if (told <= 0.0 and here == self.placeAt(told) == self.placeAt(1e3)
        and facing == self.yawAt(1e3)):
      self.routes = [(-math.inf, walk)]
    else:
      self.routes.append((told, walk))
    return walk

  def backs(self, there: tuple, pace: float) -> WalkRoute:
    """The 'backs' method has him, his last walk walked, step back to
    'there', facing as he then does, at 'pace' mm/s at most, and returns
    that walk."""
    last = self.routes[-1][1]
    yaw = last.yawAt(math.inf)
    walk = WalkRoute(self.geometry, last.placeAt(math.inf), yaw, there, yaw,
                     last.ends, False, pace)
    self.routes.append((last.ends, walk))
    return walk

  def steps(self, told: float, begins: float, ends: float, goal: dict,
            last: str) -> float:
    """The 'steps' method has him take his steps for the walks from 'told'
    on: from 'begins' to 'ends', his feet to end at 'goal', by choice with
    the foot 'last', and returns when the last is down. Was he walking, he
    steps on at once, and to a stand first if he is to wait."""
    if self.speedAt(told) > 1.0:
      soon = told + NOTICED
      if begins > soon + STEPPED:
        self.footwork.walked(soon, soon + STEPPED, self.feetOf(
          self.coastedAt(told), self.yawAt(begins)), self.standsAt, last)
      else:
        begins = min(begins, soon)
    return self.footwork.walked(begins, ends, goal, self.standsAt, last)

  def feetOf(self, place: tuple, yaw: float) -> dict:
    """The 'feetOf' method returns the feet of one standing at ease at
    'place'."""
    out, ahead = {}, wayOf(yaw)
    for side, sign in (('left', -1.0), ('right', 1.0)):
      across = _ACROSS * sign
      out[side] = ((place[0] - across * ahead[2], self.floor + ANKLE_UP,
                    place[1] + across * ahead[0]),
                   wayOf(yaw - sign * _TOES), 0.0)
    return out

  def postureAt(self, seconds: float, carrying: float, gripping: float,
                chalking: float, handing: float) -> Posture:
    """The 'postureAt' method returns him at that moment, his hands and his
    stick as 'StandingFigure' has them."""
    place, facing, speed = self.whereAt(seconds)
    upright = self._standing.posture(
      place, facing, speed, self.footwork.gaitAt(seconds),
      self.footwork.feetAt(seconds), self.highAt(seconds),
      self.since + seconds, carrying, gripping, chalking, handing)
    share = self.course.shareAt(seconds)
    if share <= 0.0:
      return upright
    return self._sitting.posture(upright, share, self.since + seconds)

  def highAt(self, seconds: float) -> float:
    """The 'highAt' method returns how high his hips are, upright."""
    high = sum(share * self._highAt(seconds + off) for off, share in EVENED)
    return high + sum(off * (1.0 - softened((seconds - told) / RAISED))
                      for told, off in self._offs)

  def evened(self, told: float, high: float) -> None:
    """The 'evened' method has his hips, his steps told anew at 'told', go
    over to what those ask from 'high', how high they were then."""
    self._offs = [one for one in self._offs if one[0] > told - RAISED]
    self._offs.append((told, high - self.highAt(told)))

  def continued(self, seconds: float) -> Whereabouts:
    """The 'continued' method returns the same as told on a clock that
    begins at 'seconds' of this one."""
    out = Whereabouts(self.geometry, (0.0, 0.0), 0.0, 0.0)
    out.routes = [(told - seconds, walk.continued(seconds))
                  for told, walk in self.routes if told <= seconds]
    while len(out.routes) > 1 and out.routes[1][0] <= -MELTED:
      out.routes.pop(0)
    out.footwork = self.footwork.continued(seconds)
    out.course = self.course.continued(seconds)
    out.since = self.since + seconds
    out._offs = [(told - seconds, off) for told, off in self._offs
                 if told > seconds - RAISED]
    return out

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _highAt(self, seconds: float) -> float:
    """Returns how high the hips would be at that one moment, upright."""
    return self._standing.heightAt(*self.whereAt(seconds),
                                   self.footwork.gaitAt(seconds),
                                   self.footwork.feetAt(seconds))
