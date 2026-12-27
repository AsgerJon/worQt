"""
Tournament is the race the strokes that score as meant are put through:
round after round on the slips of the hand, the best staying in.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import time
from typing import TYPE_CHECKING

import numpy

from ._itinerary import Itinerary
from ._neighbourhood import Neighbourhood
from ._slip_ledger import SlipLedger

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator

  from ._candidate import Candidate
  from ._imagination import Imagination
  from ._race_plan import RacePlan
  from ._referee import Call
  from ._skill import Skill

#  WHAT A SCORER IS WORTH BEFORE A SLIP IS PLAYED (the builder's values,
#  rounded from a fit on positions other than those the opponent is
#  judged on; on 1534 scorers of thirty more it foretold their worth as
#  well as a new fit did, correlation .43). A stroke that scores as meant
#  does so from the hand this often, by the hand's slip in aim, degrees
#  (the levels' own three; between them on the straight line); so much
#  more for each next thicker or thinner hit that scores too; so much
#  for each sister that does, the same hit at another pace or point
#  struck, 'MOST_SISTERS' counted; and it weighs as so many slips.
_AIMS = (0.15, 0.35, 0.8)
_SHARES = (0.25, 0.15, 0.08)
BESIDE = 0.12
SISTER = 0.04
MOST_SISTERS = 3
WEIGHT = 5.0
#  THE FEAR OF A KISS (the user, 2026-12-27: it should be "more scared" to
#  inadvertently carom the cue ball with ball 2 a second time before
#  hitting ball 3): what a slip that kisses ('Itinerary.kissed') counts
#  against its stroke, in slips that score; and the share of its chance a
#  stroke keeps however often it kisses, so that one with a chance is not
#  passed over for a hopeless one that cannot kiss. The builder's values,
#  the user's to tune, swept on 240 drawn positions and 120 on the stepped
#  table, none of them those the opponent is judged on. With half the fear
#  the beginner and the club player kiss a tenth more often; with half as
#  much again and nothing kept they make 2 to 3 caroms in 100 fewer.
FEAR = 1.0
KEPT = 0.5
#  How much an unnatural stroke loses against a natural one.
NATURAL = 0.03
#  The round before which the strokes still in are first drawn to the
#  middle of what scores round them, and how near, in slips of the hand,
#  two then are one (the builder's values).
DRAWN_FROM = 2
SAME = 0.3


class Tournament:
  """
  Tournament finds the most forgiving of the strokes that score as
  meant, for a hand of 'skill': the one its slips score with most often,
  and seldom kiss with.
  'raced(seeds, balls, cue, opening, most, until)' runs the rounds of
  its 'plan' ('RacePlan.rounds'), in each of them every stroke still in
  played on the same slips ('Neighbourhood'), so two are compared on the
  same luck, and the best of them staying in for the next, fewer and on
  more slips. It yields how many strokes it played after each launch, and
  leaves the strokes, best first, in 'ranked'.

  What a stroke is worth, its 'rating', is told by three things. By the
  list, before a slip is played ('prior'): a stroke whose next thicker
  and thinner hits score too stands in a wide window. By every slip
  played near it, its own or another's ('SlipLedger'); 'count' is how
  many slips that comes to. And a natural stroke wins a near tie. From
  the third round on each stroke is first drawn to the middle of the
  slips that score round it, away from those that kiss, no harder than
  the plan's hardest pace and no further out on the ball than the chalk
  holds; two that come to the same stroke go on as one.

  THE FEAR OF A KISS. The cue ball meeting the ball it hit first again,
  before it has met the other ('Itinerary'), costs most caroms, and one
  that comes by it is luck. So a slip that scores by a kiss counts as a
  miss, and any slip that kisses, scoring or not, counts against its
  stroke besides, as much as 'FEAR' slips that score, down to the share
  'KEPT' of the stroke's chance.

  After the first round the best few, the plan's 'senders', send out the
  strokes beside them that the list steps over ('RacePlan.besides'), and
  those of them that score cleanly as meant join the race.

  The best, 'ranked[0]', scores as meant itself, and cleanly: those the
  race leaves are asked in turn, and one that does not goes behind; the
  strokes as they were listed, which all score, stand last in the row
  (where no clean carom was found at all they do so by a kiss). The
  strokes it may play, 'most', are never passed: with too few for the
  whole race none are sent out, then fewer stay in, each on as many slips
  as ever, and the rounds that cannot be afforded are not run. The clock
  is looked at only between rounds: past 'until', on 'time.process_time',
  none are sent out and the race ends with what it knows.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('engine', 'plan', 'skill', 'ranked', '__hand_offsets__',
               '__hand_blocks__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, imagination: Imagination, plan: RacePlan,
               skill: Skill) -> None:
    """The '__init__' method keeps the 'imagination' strokes are played
    in, the 'plan' of the race and the 'skill' of the hand."""
    neighbourhood = Neighbourhood()
    self.engine = imagination
    self.plan = plan
    self.skill = skill
    self.ranked = []
    self.__hand_offsets__ = neighbourhood.offsetsOf(skill)
    self.__hand_blocks__ = neighbourhood.blocks

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def raced(self, seeds: list[Candidate], balls: tuple, cue: str,
            opening: bool, most: int, until: float) -> Iterator[int]:
    """The 'raced' method runs the race among 'seeds', strokes of the
    ball 'cue' from 'balls' that score as meant, 'opening' for a break,
    with 'most' strokes at the most and no round begun past 'until' on
    'time.process_time'. It yields how many strokes each launch played,
    and leaves the strokes in 'ranked', the best first."""
    lie, ledger = (balls, cue, opening), SlipLedger(self.skill)
    self._promised(seeds)
    alive, gone = sorted(seeds, key=_bestFirst), []
    for index in range(len(self.plan.rounds)):
      keep = self._keptIn(index, len(alive), most)
      if not keep or time.process_time() > until:
        break
      alive, gone = alive[:keep], alive[keep:] + gone
      if index >= DRAWN_FROM:
        drawn = self._drawn(alive, ledger)
        gone = [one for one in alive
                if one.asMeant and one not in drawn] + gone
        alive = drawn
      for played in self._rated(alive, index, ledger, lie):
        most -= played
        yield played
      if not index and time.process_time() <= until:
        young = []
        for played in self._sentOut(alive, ledger, lie, most, young):
          most -= played
          yield played
        alive = alive + young
      alive.sort(key=_bestFirst)
    yield from self._settled(alive + gone, lie, most)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _promised(self, seeds: list) -> None:
    """Sets what each of 'seeds' is worth before a slip is played, its
    'prior' and its first 'rating': by the hand, and by which of its
    neighbours in the list score too ('Candidate.cell')."""
    base = float(numpy.interp(self.skill.aim, _AIMS, _SHARES))
    cells = {seed.cell for seed in seeds}
    hits = {}
    for (ball, via, *_), index in cells:
      hits[ball, via, index] = hits.get((ball, via, index), 0) + 1
    for seed in seeds:
      key, index = seed.cell
      beside = sum(1 for step in (-1, 1) if (key, index + step) in cells)
      sisters = min(hits[key[0], key[1], index] - 1, MOST_SISTERS)
      seed.prior = base + BESIDE * beside + SISTER * sisters
      seed.rating, seed.count = seed.prior, 0.0

  def _keptIn(self, index: int, among: int, most: int) -> int:
    """Returns how many of the 'among' strokes still in round 'index' is
    run with, 'most' strokes being left to play: all the plan has, if the
    rest of the race can be afforded so, else its share of them; nought
    if not even one can be played."""
    plan, size = self.plan, self.plan.sizeOf(index)
    left = most - plan.rounds[-1][0]
    rest = self._restFrom(index, among)
    keep = min(plan.rounds[index][0], among)
    if rest > left:
      keep = min(max(int(keep * left / rest + 0.5), 1), left // size)
    return max(keep, 0)

  def _restFrom(self, index: int, among: int) -> int:
    """Returns how many slips the rounds from 'index' on are played on
    with 'among' strokes still in."""
    return sum(min(keep, among) * self.plan.sizeOf(index + k)
               for k, (keep, _, _) in enumerate(self.plan.rounds[index:]))

  def _slipsOf(self, index: int) -> list:
    """Returns the slips of the hand round 'index' is played on."""
    _, block, turned = self.plan.rounds[index]
    begin, end = self.__hand_blocks__[block]
    slips = self.__hand_offsets__[begin:end]
    if turned:
      return [tuple(-value for value in slip) for slip in slips]
    return slips

  def _rated(self, alive: list, index: int, ledger: SlipLedger,
             lie: tuple) -> Iterator[int]:
    """Plays each stroke of 'alive' on the slips of round 'index', takes
    them into 'ledger' and rates every one by all it holds, its chance of
    a clean carom less the fear of its kisses; yields how many strokes
    each launch played."""
    slips = self._slipsOf(index)
    asked = [one.moved(*slip) for one in alive for slip in slips]
    made = []
    yield from self._made(asked, lie, made)
    ledger.add([one.stroke() for one in alive], asked,
               [_cleanIn(*each) for each in made],
               [kissed for _, kissed in made])
    for k, one in enumerate(alive):
      mine = made[k * len(slips):(k + 1) * len(slips)]
      one.tried += len(mine)
      one.total += float(sum(1 for each in mine if _cleanIn(*each)))
      one.fouls += sum(1 for call, _ in mine if call.foul)
      one.kisses += sum(1 for _, kissed in mine if kissed)
      clean, kissed, count = ledger.sharesOf(one.stroke())
      one.count = count
      chance = (WEIGHT * one.prior + clean * count) / (WEIGHT + count)
      feared = FEAR * kissed * count / (WEIGHT + count)
      one.rating = max(chance - feared, KEPT * chance)

  def _sentOut(self, alive: list, ledger: SlipLedger, lie: tuple,
               most: int, young: list) -> Iterator[int]:
    """Has the best of 'alive' send out the strokes beside them that the
    list steps over ('RacePlan.besides'), each struck as meant. The clean
    caroms among those, no more than two for each stroke that sent some
    out, are played on the first round's slips as the listed ones were,
    and go into 'young', rated. Yields how many strokes each launch
    played. Nothing is sent out where the 'most' strokes left would not
    do for it and for the rest of the race."""
    plan = self.plan
    if most < (plan.sendings() + self._restFrom(1, plan.rounds[0][0])
               + plan.rounds[-1][0]):
      return
    senders, hold = sorted(alive, key=_bestFirst)[:plan.senders], (
      self.engine.cue.hitOf)
    sent = [one.redrawn(angle, speed, *hold(top, side)) for one in senders
            for angle, speed, top, side in plan.besides(one.stroke())]
    made = []
    yield from self._made([one.stroke() for one in sent], lie, made)
    for one, each in zip(sent, made):
      one.asMeant = 1.0 if _cleanIn(*each) else 0.0
      one.tried, one.total, one.fouls, one.kisses = 0, 0.0, 0, 0
    young.extend([one for one in sent if one.asMeant][:2 * len(senders)])
    if young:
      yield from self._rated(young, 0, ledger, lie)

  def _made(self, strokes: list, lie: tuple, made: list) -> Iterator[int]:
    """Plays 'strokes', a launch at a time, what each came to going into
    'made', the referee's call and whether it kissed; yields how many
    each launch played."""
    size, (balls, cue, opening) = self.plan.launch, lie
    for begin in range(0, len(strokes), size):
      some = tuple(strokes[begin:begin + size])
      made.extend((call, Itinerary(touches, cue).kissed)
                  for call, touches, _ in self.engine.caroms(
                    balls, cue, some, opening))
      yield len(some)

  def _drawn(self, alive: list, ledger: SlipLedger) -> list:
    """Returns the strokes of 'alive', each drawn to the middle of the
    slips that score round it, as 'ledger' tells it: one that stays
    where it is, itself; of two that come to the same, the better."""
    out, hardest = [], self.plan.hardest
    for one in alive:
      angle, speed, top, side = ledger.middled(one.stroke(), FEAR)
      moved = (angle, min(speed, hardest), *self.engine.cue.hitOf(top, side))
      if all(ledger.apartOf(moved, other.stroke()) > SAME for other in out):
        out.append(one if moved == one.stroke() else one.redrawn(*moved))
    return out

  def _settled(self, ranked: list, lie: tuple, most: int) -> Iterator[int]:
    """Finds the first of 'ranked' that scores as meant, asking those
    drawn away since they were listed while 'most' strokes last, puts it
    first and leaves them all in 'ranked'; yields how many strokes each
    launch played."""
    behind = []
    for place, one in enumerate(ranked):
      if one.asMeant is None and most > 0:
        made = []
        yield from self._made([one.stroke()], lie, made)
        most -= 1
        one.asMeant = 1.0 if _cleanIn(*made[0]) else 0.0
      if one.asMeant:
        self.ranked = [one] + behind + ranked[place + 1:]
        return
      behind.append(one)
    raise RuntimeError('of %d strokes that score as meant the race left '
                       'none that does' % len(ranked))


def _cleanIn(call: Call, kissed: bool) -> bool:
  """Tells whether a stroke 'call' was made of is a clean carom: a point,
  and not by a kiss."""
  return True if call.point and not kissed else False


def _bestFirst(candidate: Candidate) -> float:
  """The key that sorts the best rated stroke first, a natural one
  winning a near tie."""
  return -(candidate.rating - NATURAL * candidate.unnatural())
