"""
The rounds of the research as they are run: taught, proved, told and
kept.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING

import torch

from ._doubts import openQuestions, shotQuestions, taughtTables
from ._inquiry import Inquiry
from ._physics import Physics
from ._predictions import predictions, setAside
from ._rules import hardRules
from ._shots import clubShots

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from typing import Callable

#  Where the rounds are kept: what each found, and the table as taught.
KEPT = Path('previews') / 'billiards-research'


def researchRounds(last: int = 3, steps: int = 400, first: int = 0,
                   say: Callable = print) -> Physics:
  """The 'researchRounds' function runs the rounds 'first' to 'last'
  of the research, one after the other on one table: each round takes
  in the predictions of its number ('predictions'), teaches the table
  'steps' steps by all the predictions so far, looks for a breach of
  every hard rule, and tells, through 'say', how it goes while it
  goes and what each prediction came to. Begun past round nought, it
  goes on from the table the round before kept. What a round found is
  added to 'rounds.md' in 'KEPT', and the table as taught is kept
  there too. Returns the table. It runs on one processor thread: its
  numbers are a few to a few dozen at a time, which a graphics card
  is slower at."""
  torch.set_num_threads(1)
  torch.manual_seed(20261225)
  physics = Physics()
  KEPT.mkdir(parents=True, exist_ok=True)
  if first > 0:
    physics.load_state_dict(torch.load(KEPT / ('round-%d.pt' % (first - 1))))
  say('The learned table: %d numbers. Hard rules: %d.' % (
    physics.size(), len(hardRules())))
  for number in range(first, last + 1):
    inquiry = Inquiry(physics, hardRules(), predictions(number))
    told = _round(inquiry, number, steps, say)
    with open(KEPT / 'rounds.md', 'a', encoding='utf-8') as file:
      file.write(told)
    torch.save(physics.state_dict(), KEPT / ('round-%d.pt' % number))
  return physics


def _round(inquiry: Inquiry, number: int, steps: int,
           say: Callable) -> str:
  """Runs round 'number': teaches the table of 'inquiry' 'steps' steps,
  saying how it goes, proves the rules, and returns what the round
  found, as it is kept."""
  count = len(inquiry.predictions())
  say('ROUND %d: %d predictions, %d steps (about %.0f min on one core)'
      % (number, count, steps, steps * 0.5 / 60.0 + 0.5))
  began = time.perf_counter()
  before = inquiry.fares()

  def told(step: int, loss: float) -> None:
    """Says the step and its loss every twenty-fifth step."""
    if step % 25 == 0:
      say('  round %d step %4d of %d  loss %.5f  %.0f s' % (
        number, step, steps, loss, time.perf_counter() - began))

  first, least = inquiry.taught(steps, 0.003, told)
  after = inquiry.fares()
  proofs = inquiry.proved(number)
  lines = ['', '## Round %d (%s): %d predictions, %d steps, %.0f s' % (
    number, time.strftime('%Y-%m-%d %H:%M'), count, steps,
    time.perf_counter() - began), '',
    'Loss %.5f -> %.5f. Holding: %d of %d before, %d after.' % (
      first, least, sum(row['held'] for row in before), count,
      sum(row['held'] for row in after)), '']
  for was, row in zip(before, after):
    shown = ', '.join('%.3g' % value for value in row['measured'][:6])
    more = ' ...' if len(row['measured']) > 6 else ''
    band = '%.3g to %.3g' % (row['low'][0], row['high'][0])
    lines.append('- %s **%s** (%s): loss %.4g -> %.4g; now %s%s; band %s'
                 % ('holds' if row['held'] else 'MISSES', row['name'],
                    row['source'], was['loss'], row['loss'], shown, more,
                    band))
  physics = inquiry.physics()
  with torch.no_grad():
    for each in setAside():
      told = each.measured(physics)
      low, high = each.band()
      lines.append('- set aside, not taught: **%s** (%s): %s; now %.3g '
                   'to %.3g; band %.3g to %.3g' % (
                     each.name(), each.source(),
                     'would hold' if each.heldOf(told) else 'would miss',
                     float(told.min()), float(told.max()), low[0],
                     high[0]))
  lines.append('')
  broken = [name for name, _, _, holds in proofs if not holds]
  lines.append('Hard rules: %d of %d hold%s.' % (
    len(proofs) - len(broken), len(proofs),
    '' if not broken else '; BROKEN: ' + ', '.join(broken)))
  with torch.no_grad():
    slow, fast = (float(value) for value in physics.collision.gripOf(
      torch.tensor((0.3, 3.0))))
  lines.append("The laws' own numbers: the nose's grip up and down %.3f, "
               'along the cushion %.3f; the grip between balls %.3f at a '
               'slip of 0.3 m/s, %.3f at 3.' % (
                 float(physics.cushion.upGrip()),
                 float(physics.cushion.alongGrip()), slow, fast))
  told = '\n'.join(lines) + '\n'
  say(told)
  return told


def researchQuestions(count: int = 5, steps: int = 400, last: int = 3,
                      say: Callable = print) -> tuple:
  """The 'researchQuestions' function finds what the predictions up
  to round 'last' leave open: 'count' tables are taught 'steps' steps
  each from different starts ('taughtTables'): the table kept after
  that round, 'round-N.pt' in 'KEPT', nudged by chance, or the plain
  laws where none is kept. The balls at a cushion those that learned
  everything disagree most about are told through 'say', widest
  first, and added to 'rounds.md' in 'KEPT': the next things to ask
  the user, or to measure. The tables that learned everything are
  kept there too, 'doubt-N-K.pt' for the Kth of round N, so that what
  would tell them apart can be looked for without teaching them
  again. Returns the questions."""
  torch.set_num_threads(1)
  began = time.perf_counter()
  kept = KEPT / ('round-%d.pt' % last)
  start = torch.load(kept) if kept.exists() else None
  say('Teaching %d tables from different starts, %d steps each (up to '
      '%.0f min on one core)' % (count, steps, count * steps * 1.8 / 60.0))
  tables = taughtTables(count, steps, last, lambda words: say(
    '%s  %.0f s' % (words, time.perf_counter() - began)), start)
  lines = ['', '## Open questions after round %d (%s): %d tables that '
           'show every prediction, or all but by hairs' % (
             last, time.strftime('%Y-%m-%d %H:%M'), len(tables)), '',
           'Where tables taught the same things disagree, nothing said '
           'so far decides. Widest first, a ball coming at a cushion:',
           '']
  questions = openQuestions(tables) if len(tables) > 1 else ()
  for question in questions:
    lines.append('- **%s**: out at %s degrees off square (%.0f apart); '
                 'speed out over speed in %s (%.2f apart)' % (
                   question['words'],
                   ', '.join('%.0f' % way for way in question['ways']),
                   question['wide'],
                   ', '.join('%.2f' % pace for pace in question['paces']),
                   question['paceWide']))
  told = '\n'.join(lines) + '\n'
  say(told)
  KEPT.mkdir(parents=True, exist_ok=True)
  with open(KEPT / 'rounds.md', 'a', encoding='utf-8') as file:
    file.write(told)
  for member, table in enumerate(tables):
    torch.save(table.state_dict(), KEPT / ('doubt-%d-%d.pt' % (
      last, member)))
  return questions


def researchShots(last: int = 5, most: int = 8,
                  say: Callable = print) -> tuple:
  """The 'researchShots' function finds the shots most worth laying
  out at a table after round 'last': the tables the open questions of
  that round kept ('doubt-N-K.pt' in 'KEPT') each play every shot of
  'clubShots', and the 'most' shots that tell them apart best
  ('shotQuestions') are told through 'say', the worthiest first, and
  added to 'rounds.md'. Returns them. Without tables kept for that
  round it raises: 'researchQuestions' teaches and keeps them."""
  torch.set_num_threads(1)
  tables = []
  for path in sorted(KEPT.glob('doubt-%d-*.pt' % last)):
    physics = Physics()
    physics.load_state_dict(torch.load(path))
    tables.append(physics)
  if len(tables) < 2:
    raise FileNotFoundError('no two tables kept for round %d in %s'
                            % (last, KEPT))
  shots = clubShots()
  began = time.perf_counter()
  say('%d tables each play %d shots, as told and a little off (a few '
      'minutes on one core)' % (len(tables), len(shots)))
  questions = shotQuestions(tuple(tables), shots, most)
  lines = ['', '## Shots to lay out after round %d (%s): %d tables, %d '
           'shots, %.0f s' % (last, time.strftime('%Y-%m-%d %H:%M'),
                              len(tables), len(shots),
                              time.perf_counter() - began), '',
           'Places are in diamonds counted from one corner: across from '
           'the long cushion there, along from the short one. The '
           'worthiest first: the tables furthest apart beside what a '
           'stroke a little off does.', '']
  for question in questions:
    moves = ', '.join('%s %+.2f' % (word, value)
                      for word, value in question['moves'].items())
    lines.append('- **%s** (worth %.1f). %s The tables land it at %s '
                 '(%.2f apart). A stroke a little off moves it %.2f '
                 '(%s).' % (
                   question['name'], question['worth'], question['words'],
                   ', '.join('%.2f' % place
                             for place in question['places']),
                   question['gap'], question['scatter'], moves))
  told = '\n'.join(lines) + '\n'
  say(told)
  with open(KEPT / 'rounds.md', 'a', encoding='utf-8') as file:
    file.write(told)
  return questions


def mainResearch() -> int:
  """The 'mainResearch' function runs the research as the command
  line asks: the last round, the steps a round, the first round, each
  if given; or, its first word 'questions', the open questions, with
  how many tables, how many steps each and the last round whose
  predictions they are taught, each if given; or, its first word
  'shots', the shots to lay out, with the round whose kept tables
  play them and how many are told, each if given; nought once done."""
  if sys.argv[1:2] == ['questions']:
    researchQuestions(*[int(word) for word in sys.argv[2:5]])
    return 0
  if sys.argv[1:2] == ['shots']:
    researchShots(*[int(word) for word in sys.argv[2:4]])
    return 0
  researchRounds(*[int(word) for word in sys.argv[1:4]])
  return 0
