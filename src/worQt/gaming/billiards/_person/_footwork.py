"""
Footwork is where his feet are: each on the floor or on its way through
the air to the next place it stands, never both in the air.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._body_plan import ANKLE_UP, HEEL_BACK, TOE_AHEAD
from ._table_room import pushedOut
from ._vectors import mixed, softened, swung

#  CHOICES: s from one footfall to the next, at least and at most; the
#  share of it a foot is in the air; mm a foot is lifted, and more, by this
#  share of it, on a long step; mm either side of his way the feet come
#  down.
SHORTEST, LONGEST = 0.30, 0.60
AIRBORNE = 0.93
LIFTED = (36.0, 0.04)
HALF_WIDE = 78.0
OTHER = {'left': 'right', 'right': 'left'}
PASSING = 150.0  # mm between the ankles as one foot passes the other
ROOMY = 250.0  # and as they stand, on the last steps
ABREAST = 150.0  # and a foot set down beside the other, seen across him
REACHED = 520.0  # mm his hips are from a foot he is about to lift, at most
STILL = 25.0  # mm a foot is out of place before he moves it
STRIDE = 1150.0  # mm a foot goes in one step at the most
STEP = 600.0  # mm he goes himself meanwhile, at the most
MESHED, STRETCHED = 4.0, 7.0  # what a mm of leg in leg costs, and one too
#  far for a leg, against the rest
TRIED = 5  # so many ways to take his steps are looked at closely
HIP = 90.0  # mm from the hips' middle to either, 'BodyPlan's own
_MOMENT = 7.0 / 240.0  # s either side over which his speed is taken


class Footwork:
  """
  Footwork is the steps of a turn. 'swings' are the steps, one after the
  other: (side, lifts, lands, from place, from way, to place, to way,
  round), a place the ankle's over a foot flat on the floor, 'round' how
  far out it swings to pass the other foot. 'changed' are the feet already
  in the air as he made up his mind, each time: (swing, when, how much
  farther on it comes down instead, x and z, its way then, and how far out
  it swings besides, to pass the other leg). 'walked'
  adds the steps that carry him along a way; steps not begun by then are
  dropped.

  A foot comes down where he will be half way through standing on it, so
  the strides are as long as he is fast, and the last two put the feet
  where they are to be. 'continued' hands the feet on to what he does next.
  """

  __slots__ = ('geometry', 'floor', 'first', 'ahead', 'swings', 'changed')

  def __init__(self, geometry: object, feet: dict) -> None:
    """The '__init__' method begins with the feet where they are: by side,
    (place, way, lift)."""
    self.geometry, self.floor = geometry, geometry.floor
    self.first = {side: (foot[0], foot[1]) for side, foot in feet.items()}
    self.ahead = 0.0  # the right foot of the left, as he begins
    self.swings, self.changed = [], []

  def feetAt(self, seconds: float) -> dict:
    """The 'feetAt' method returns both feet, by side, (place, way,
    lift)."""
    out = {}
    for side, (place, way) in self.first.items():
      for swing in self.swings:
        if swing[0] != side or seconds <= swing[1]:
          continue
        if seconds >= swing[2]:
          place, way = self._landed(swing)
          continue
        share = (seconds - swing[1]) / (swing[2] - swing[1])
        gone = _strode(share)
        place = mixed(swing[3], swing[5], gone)
        high = LIFTED[0] + LIFTED[1] * math.dist(swing[3], swing[5])
        up = min(high, 80.0) * math.sin(math.pi * share)
        aside = math.sin(math.pi * share) ** 2
        place = (place[0] + aside * swing[7][0], place[1] + up,
                 place[2] + aside * swing[7][1])
        way = swung(swing[4], swing[6], gone)
        for changed, since, moreX, moreZ, last, bow in self.changed:
          if changed is not swing:
            continue
          left = swing[2] - since - 0.02
          part = softened((seconds - since) / left)
          aside = math.sin(math.pi * min(max((seconds - since) / left, 0.0),
                                         1.0)) ** 2
          place = (place[0] + part * moreX + aside * bow[0], place[1],
                   place[2] + part * moreZ + aside * bow[1])
          way = swung(way, last, part)
        break
      out[side] = (place, way, 0.0)
    return out

  def gaitAt(self, seconds: float) -> tuple[float, float]:
    """The 'gaitAt' method returns how far the right foot is ahead of the
    left in his step, -1 to 1, and which foot carries him, -1 all on the
    left, 1 all on the right."""
    ahead, carried = self.ahead, 0.0
    for side, lifts, lands, *_ in self.swings:
      sign = 1.0 if side == 'right' else -1.0
      if seconds >= lands:
        ahead = sign
      elif seconds > lifts:
        share = (seconds - lifts) / (lands - lifts)
        ahead += (sign - ahead) * softened(share)
        carried = -sign * math.sin(math.pi * share)
        break
      else:
        break
    return ahead, carried

  def landsAt(self, seconds: float) -> float:
    """The 'landsAt' method returns when the foot in the air at 'seconds'
    comes down, 'seconds' itself if none is."""
    return max([swing[2] for swing in self.swings
                if swing[1] < seconds < swing[2]], default=seconds)

  def continued(self, seconds: float) -> Footwork:
    """The 'continued' method returns the feet as they are at 'seconds',
    told on a clock that begins then: a foot in the air comes down where
    it was going, no step to come is taken."""
    feet = {side: (place, way, 0.0)
            for side, (place, way) in self.first.items()}
    out = Footwork(self.geometry, feet)
    out.ahead = self.ahead
    for swing in self.swings:
      side, lifts, lands = swing[:3]
      if lifts >= seconds:
        break
      if lands <= seconds:
        out.first[side] = self._landed(swing)
        out.ahead = 1.0 if side == 'right' else -1.0
        continue
      on = (side, lifts - seconds, lands - seconds, *swing[3:])
      out.swings.append(on)
      out.changed += [(on, since - seconds, *more)
                      for changed, since, *more in self.changed
                      if changed is swing]
    return out

  def walked(self, begins: float, ends: float, goal: dict,
             where: object, last: str) -> float:
    """The 'walked' method adds the steps from 'begins' to 'ends' so that
    the feet end at 'goal', by side (place, way, lift). 'where(seconds)'
    is his place on the floor and the way he faces. He
    sets off with the foot that lets him step without crossing his legs,
    and by choice ends with 'last'. Returns when the last foot is
    down."""
    known = {}

    def there(seconds: float) -> tuple:
      """Returns 'where' at the nearest 240th of a second, asked once."""
      k = round(240.0 * seconds)
      if k not in known:
        known[k] = where(k / 240.0)
      return known[k]

    return self._walked(begins, ends, goal, there, last)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _walked(self, begins: float, ends: float, goal: dict,
              where: object, last: str) -> float:
    """Returns what 'walked' does, 'where' asked as often as it likes."""
    self.swings = [swing for swing in self.swings if swing[1] < begins]
    start = self.landsAt(begins)
    if start > begins:
      self._change(self.swings[-1], begins, where)
    feet = self.feetAt(start + 1e-9)
    if self.swings and self.swings[-1][2] >= start:
      feet[self.swings[-1][0]] = (*self._landed(self.swings[-1]), 0.0)
    off = {side: math.dist(feet[side][0], goal[side][0])
           + 60.0 * math.dist(feet[side][1], goal[side][1])
           for side in feet}
    if max(off.values()) < STILL:
      return start
    held = (self.swings[-1][0] if self.swings
            and self.swings[-1][2] > begins - 0.22 else None)
    far = max(math.dist(feet[one][0], goal[one][0]) for one in feet)
    marks = [where(start + k / 12.0 * (ends - start))[0] for k in range(13)]
    long = sum(math.dist(a, b) for a, b in zip(marks, marks[1:]))
    count = max(int(math.ceil(long / STEP)) + (1 if long > 350.0 else 0), 2,
                2 * int(math.ceil(far / STRIDE)))
    count = max(min(count, int((ends - start) / SHORTEST)), 2)
    plans = self._plans(feet, held, count, start, ends, goal, where, last)
    #  The likeliest few with their feet swung clear of the other leg.
    tried = []
    for _, cost, swings in sorted(plans, key=lambda plan: plan[0])[:TRIED]:
      swings = self._bettered(feet, swings, where)
      tried.append((cost + self._crossed(feet, swings, where), swings))
    self.swings += min(tried, key=lambda plan: plan[0])[1]
    return self.swings[-1][2]

  def _plans(self, feet: dict, held: str | None, count: int, start: float,
             ends: float, goal: dict, where: object, last: str) -> list:
    """Returns the ways to take some 'count' steps, the first not with the
    foot 'held': each what it costs, what of that is not for legs crossing,
    and the steps."""
    plans = []
    for more, late in ((-1, 0.0), (0, 0.0), (1, 0.0), (2, 0.0), (1, 0.14),
                       (2, 0.14), (2, 0.28)):
      for side in OTHER:
        steps, until = max(count + more, 2), ends + late
        if side == held or (until - start) / steps < 0.9 * SHORTEST:
          continue
        swings = self._planned(feet, side, steps, start, until, goal, where)
        cost = 35.0 * abs(more) + (0.0 if swings[-1][0] == last else 50.0) \
            + 700.0 * late + self._stretched(feet, swings, where)
        plans.append((cost + self._crossed(feet, swings, where), cost,
                      swings))
    if not plans:
      side = OTHER[held] if held is not None else last
      plans.append((0.0, 0.0, self._planned(feet, side, count, start, ends,
                                            goal, where)))
    return plans

  def _landed(self, swing: tuple) -> tuple:
    """Returns where the foot of 'swing' comes down, and its way."""
    place, way = swing[5], swing[6]
    for changed, _, moreX, moreZ, last, _ in self.changed:
      if changed is swing:
        place, way = (place[0] + moreX, place[1], place[2] + moreZ), last
    return place, way

  def _change(self, swing: tuple, begins: float, where: object) -> None:
    """Brings a foot already in the air down where he now goes, as far as
    there is time for it."""
    left = swing[2] - begins
    if left < 0.08:
      return
    other = self.feetAt(swing[2])[OTHER[swing[0]]][0]
    place, way = self._uncrossed(
      swing[0], self._fallen(swing[0], swing[2] + 0.2, where), other,
      where(swing[2])[1], where(swing[2] + 0.4)[0])
    was, last = self._landed(swing)
    moreX, moreZ = place[0] - was[0], place[2] - was[2]
    share = min(2400.0 * left / max(math.hypot(moreX, moreZ), 1.0), 1.0)
    self.changed.append(self._passing(
      (swing, begins, share * moreX, share * moreZ, swung(last, way, share)),
      where))

  def _passing(self, change: tuple, where: object) -> tuple:
    """Returns the 'change' of a foot in the air, told but for its last,
    with how far out it swings besides: to whichever side, and no farther
    than, it passes the other leg clear."""
    swing, begins, moreX, moreZ, _ = change
    goneX = swing[5][0] + moreX - swing[3][0]
    goneZ = swing[5][2] + moreZ - swing[3][2]
    long = max(math.hypot(goneX, goneZ), 1.0)
    best, least = None, math.inf
    for out in (0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5):
      bow = -out * PASSING * goneZ / long, out * PASSING * goneX / long
      self.changed.append((*change, bow))
      worst = max(self._meshedAt(begins + part * (swing[2] - begins), where)
                  for part in (0.2, 0.35, 0.5, 0.65, 0.8, 0.95))
      tried = self.changed.pop()
      cost = max(worst, 0.0) + 8.0 * abs(out)
      if cost < least:
        best, least = tried, cost
    return best

  def _meshedAt(self, seconds: float, where: object) -> float:
    """Returns how many mm the legs are in each other, below nought when
    clear."""
    feet = self.feetAt(seconds)
    return _meshed(feet['left'][0], feet['right'][0], where(seconds)[1])

  def _planned(self, feet: dict, side: str, count: int, start: float,
               ends: float, goal: dict, where: object) -> list:
    """Returns 'count' steps from 'feet', the first with the foot 'side',
    the last two onto 'goal'."""
    step = min(max((ends - start) / count, SHORTEST), LONGEST)
    #  When, evenly, and where the feet come down then; the time shared
    #  out again, a long step longer; and where, once more.
    spans, falls = [step] * count, []
    for _ in range(3):
      if falls:
        whole = sum(700.0 + fall[3] for fall in falls)
        spans = [count * step * (700.0 + fall[3]) / whole for fall in falls]
      falls, one, begun = [], side, start
      stands = {name: feet[name][0] for name in feet}
      for k, span in enumerate(spans):
        begun += span
        if k >= count - 2:
          fall = goal[one][0], goal[one][1]
        else:
          fall = self._uncrossed(
            one, self._fallen(one, begun + 0.5 * spans[k + 1], where),
            stands[OTHER[one]], where(begun)[1],
            where(begun + spans[k + 1])[0])
          if k == count - 3:
            fall = self._besides(fall, goal[OTHER[one]][0], goal[one][0])
        falls.append((one, *fall, math.dist(stands[one], fall[0])))
        stands[one] = fall[0]
        one = OTHER[one]
    begun, stands, swings = start, dict(feet), []
    for (side, place, way, _), span in zip(falls, spans):
      lifts = begun + 0.5 * (1.0 - AIRBORNE) * span
      lands, begun = lifts + AIRBORNE * span, begun + span
      swings.append((
        side, lifts, lands, stands[side][0], stands[side][1], place, way,
        self._round(side, stands[side][0], place, stands[OTHER[side]][0],
                    where(lifts)[1])))
      stands[side] = (place, way, 0.0)
    return swings

  def _uncrossed(self, side: str, fall: tuple, stood: tuple, ahead: tuple,
                 leaves: tuple) -> tuple:
    """Returns where the foot 'side' comes down, 'fall', a place and a way,
    moved out to its own side of the other foot, 'stood', as he then faces,
    'ahead': going sideways or turning he sets it beside that one, not over
    it, and steps out with the other next. His leg is to reach it still
    from 'leaves', (x, z), where he is as he lifts it again: else it comes
    down farther on; and as far that way as there is floor outside the
    table for all of it."""
    (x, y, z), way = fall
    sign = 1.0 if side == 'right' else -1.0
    outX, outZ = -sign * ahead[2], sign * ahead[0]
    offX, offZ = x - stood[0], z - stood[2]
    past = abs(offX * ahead[0] + offZ * ahead[2])
    more = ABREAST - 0.2 * past - offX * outX - offZ * outZ
    if more <= 0.0:
      return fall
    #  Told from where he lifts it again: out to its side, and ahead.
    offX, offZ = x - leaves[0], z - leaves[1]
    reach = max(REACHED, math.hypot(offX, offZ))
    out = min(max(offX * outX + offZ * outZ + more, -reach), reach)
    forth = offX * ahead[0] + offZ * ahead[2]
    most = math.sqrt(reach * reach - out * out)
    forth = min(max(forth, -most), most)
    moreX = out * outX + forth * ahead[0] - offX
    moreZ = out * outZ + forth * ahead[2] - offZ
    for share in (1.0, 0.75, 0.5, 0.25):
      thereX, thereZ = x + share * moreX, z + share * moreZ
      if min(self.geometry.outOf(thereX + far * way[0],
                                 thereZ + far * way[2])
             for far in (-HEEL_BACK, 0.0, TOE_AHEAD)) > 25.0:
        return (thereX, y, thereZ), way
    return fall

  def _besides(self, fall: tuple, next_: tuple, last: tuple) -> tuple:
    """Returns where a foot comes down, 'fall', a place and a way, moved
    so far from the place the other foot is to have next that both have
    room, towards the place 'last' it will have itself."""
    (x, y, z), way = fall
    offX, offZ = x - next_[0], z - next_[2]
    if math.hypot(offX, offZ) >= ROOMY:
      return fall
    towardsX, towardsZ = last[0] - next_[0], last[2] - next_[2]
    offX, offZ = offX + towardsX, offZ + towardsZ
    long = max(math.hypot(offX, offZ), 1.0)
    x, z = next_[0] + ROOMY * offX / long, next_[2] + ROOMY * offZ / long
    moreX, moreZ = pushedOut(self.geometry, x, z, 120.0)
    return (x + moreX, y, z + moreZ), way

  def _bettered(self, feet: dict, swings: list, where: object) -> list:
    """Returns 'swings', each foot swung round the other leg by whichever
    side keeps the legs clear of each other best."""
    stood, out = {side: foot[0] for side, foot in feet.items()}, []
    for swing in swings:
      side, lifts, _, start, _, end, _, bow = swing
      other = stood[OTHER[side]]
      worst = _entangled(swing, other, where, (0.2, 0.35, 0.5, 0.65, 0.8))
      if worst > 0.0:
        ways = [(worst + 0.05 * math.hypot(*bow), 0, bow)]
        for sign in (0.0, 1.0, -1.0, 1.5, -1.5, 0.5, -0.5):
          tried = self._round(side, start, end, other, where(lifts)[1],
                              sign)
          mesh = _entangled((*swing[:7], tried), other, where,
                            (0.2, 0.35, 0.5, 0.65, 0.8))
          ways.append((mesh + 0.05 * math.hypot(*tried), len(ways), tried))
        swing = (*swing[:7], min(ways)[2])
      out.append(swing)
      stood[side] = end
    return out

  @staticmethod
  def _crossed(feet: dict, swings: list, where: object) -> float:
    """Returns how much he crosses his legs in 'swings', in mm: the feet
    the wrong way about as one comes down, or one swung round the
    other."""
    stands = {side: foot[0] for side, foot in feet.items()}
    total = 0.0
    for swing in swings:
      side, _, lands, _, _, place, _, round_ = swing
      total += MESHED * _entangled(swing, stands[OTHER[side]], where,
                                   (0.3, 0.5, 0.7))
      stands[side] = place
      ahead = where(lands)[1]
      apart = ((stands['left'][0] - stands['right'][0]) * ahead[2]
               - (stands['left'][2] - stands['right'][2]) * ahead[0])
      total += max(120.0 - apart, 0.0) + 0.6 * math.hypot(*round_)
    return total

  @staticmethod
  def _stretched(feet: dict, swings: list, where: object) -> float:
    """Returns how far off his feet he is in 'swings', in mm: more than a
    leg reaches as one comes down or as it is lifted again, or a step
    longer than one takes."""
    total, stood = 0.0, {side: foot[0] for side, foot in feet.items()}
    for side, lifts, lands, start, _, end, _, _ in swings:
      total += 0.8 * max(math.dist(start, end) - 1180.0, 0.0)
      for place, seconds in ((stood[side], lifts), (end, lands)):
        x, z = where(seconds)[0]
        off = math.hypot(place[0] - x, place[2] - z)
        total += STRETCHED * (max(off - 400.0, 0.0)
                              + 3.0 * max(off - REACHED, 0.0))
      stood[side] = end
    return total

  def _round(self, side: str, start: tuple, end: tuple, stood: tuple,
             ahead: tuple, least: float = 0.0) -> tuple[float, float]:
    """Returns how far out, (x, z), a foot swings from 'start' to 'end' to
    pass clear of the other, which is at 'stood': by its own side of him
    as he faces 'ahead' when it is lifted, and by 'least' times 'PASSING'
    whatever it takes, the other side below nought. Never into the
    table."""
    wayX, wayZ = end[0] - start[0], end[2] - start[2]
    offX, offZ = stood[0] - start[0], stood[2] - start[2]
    long = math.hypot(wayX, wayZ)
    if long < 40.0:
      return 0.0, 0.0
    share = (offX * wayX + offZ * wayZ) / (long * long)
    sign = 1.0 if side == 'right' else -1.0
    outX, outZ = -wayZ / long, wayX / long
    if sign * (outZ * ahead[0] - outX * ahead[2]) < 0.0:
      outX, outZ = -outX, -outZ
    apart = -offX * outX - offZ * outZ
    passes = -0.05 < share < 1.05 and apart > -260.0
    push = max(PASSING - apart, 0.0) if passes else 0.0
    share = min(max(share, 0.2), 0.8)
    push = min(push / math.sin(math.pi * share) ** 2, 280.0)
    push = least * PASSING if least else push
    offX, offZ = push * outX, push * outZ
    #  And round the corner of the table, a leg's width clear of it.
    need = min(150.0, self.geometry.outOf(start[0], start[2]),
               self.geometry.outOf(end[0], end[2]))
    for part in (0.25, 0.75, 0.4, 0.6, 0.5):
      swell = math.sin(math.pi * part) ** 2
      moreX, moreZ = pushedOut(
        self.geometry, start[0] + part * wayX + swell * offX,
        start[2] + part * wayZ + swell * offZ, need)
      offX, offZ = offX + moreX / swell, offZ + moreZ / swell
    return offX, offZ

  def _fallen(self, side: str, seconds: float, where: object) -> tuple:
    """Returns where the foot 'side' comes down that he will stand on
    about 'seconds', and the way it points."""
    (x, z), way = where(seconds)
    speed = math.dist(where(seconds - _MOMENT)[0],
                      where(seconds + _MOMENT)[0]) / (2.0 * _MOMENT)
    sign = HALF_WIDE if side == 'right' else -HALF_WIDE
    #  A little behind him: a leg reaches back farther than ahead.
    back = 0.05 * speed
    turn = math.radians(7.0 if side == 'right' else -7.0)
    toes = (way[0] * math.cos(turn) - way[2] * math.sin(turn), 0.0,
            way[2] * math.cos(turn) + way[0] * math.sin(turn))
    return (x - sign * way[2] - back * way[0], self.floor + ANKLE_UP,
            z + sign * way[0] - back * way[2]), toes


def _entangled(swing: tuple, stood: tuple, where: object,
               shares: tuple) -> float:
  """Returns how many mm the legs go through each other as the foot of
  'swing' goes past the other, standing at 'stood', at worst at 'shares' of
  the step: both legs all but straight from the hips."""
  side, lifts, lands, start, _, end, _, (bowX, bowZ) = swing
  worst = 0.0
  for share in shares:
    gone, swell = _strode(share), math.sin(math.pi * share) ** 2
    foot = (start[0] + gone * (end[0] - start[0]) + swell * bowX, 0.0,
            start[2] + gone * (end[2] - start[2]) + swell * bowZ)
    way = where(lifts + share * (lands - lifts))[1]
    left, right = (stood, foot) if side == 'right' else (foot, stood)
    worst = max(worst, _meshed(left, right, way))
  return worst


def _meshed(left: tuple, right: tuple, way: tuple) -> float:
  """Returns how many mm the legs of one facing 'way', his feet at 'left'
  and 'right', are in each other, below nought when clear: both all but
  straight from the hips."""
  #  From the left hip to the right, and from the left foot to the right.
  hipX, hipZ = -2.0 * HIP * way[2], 2.0 * HIP * way[0]
  offX, offZ = right[0] - left[0], right[2] - left[2]
  return max(thick - math.hypot(hipX + part * (offX - hipX),
                                hipZ + part * (offZ - hipZ))
             for part, thick in ((0.45, 124.0), (0.7, 104.0), (1.0, 96.0)))


def _strode(share: float) -> float:
  """Returns how far a foot has gone at 'share' of its step: it is lifted
  before it goes and there before it is down, and goes evenly between."""
  gone = min(max((share - 0.09) / 0.82, 0.0), 1.0)
  ramp = 0.23
  if gone < ramp:
    return 0.5 * gone * gone / (ramp * (1.0 - ramp))
  if gone > 1.0 - ramp:
    return 1.0 - 0.5 * (1.0 - gone) ** 2 / (ramp * (1.0 - ramp))
  return (gone - 0.5 * ramp) / (1.0 - ramp)
