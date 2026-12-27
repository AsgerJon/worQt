"""
TestBilliardsSounds covers 'BilliardsSounds', what a shot shown sounds
like, with a stand-in for the sound process keeping what it is asked:
every sound it may ask for is in the bank; a clack for balls meeting, a
thud for a cushion, a pin's note for a ball knocking it, sad when red
does, a knock for a pocket, sad for red; a ball off the table, an
unknown kind and an unknown ball are passed over; louder the faster; a
few at most at once; a contact there as the shot begins sounds in its
first frame, one on a frame's edge once; red meeting its second white
is the happy one, in
keglebillard only; a pin rings its landing as it comes down onto the
cloth, never in the air however it tumbles, once a shot, the sad one
when it is red's; a pin going off the table fizzes; a ball landing on
the cloth after a hop thumps, once each time it lands, louder the
harder, never for a hop too low to see nor as it goes off the table; one
striking the floor knocks, louder the harder; a shot played fast
winds up, whirrs and winds down; turned off, nothing is asked. And the
real sound process leaves no file behind: each is gone once it is
loaded, and all of them once it is closed, however early, another
game's files left alone; nor does a game that never closes its sounds,
gone at once, come to its end or failed, or one that lets its player
go: let go, the player takes its sound process with it, and closed it
is held by nothing; a copy of the game made by a fork ends nothing. A
folder that may not be looked in, or a file that will not go, makes
nothing raise and is told apart from trouble with the sounds, and not
again of the next start.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import gc
import math
import os
import sys
import tempfile
import time
import weakref
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING

import numpy

from worQt.gaming.billiards import PIN_STATE, STATE, Recording, Touch
from worQt.gaming.billiards import _sounds
from worQt.gaming.billiards.gui._billiards_sounds import BANK
from worQt.gaming.billiards.gui._billiards_sounds import BilliardsSounds
from worQt.gaming.pusher._sound_player import SoundPlayer, _fileName

from . import BilliardsTest
from ._programs import ROOT, ranFor

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator

NAMES = ('white', 'yellow', 'red')
STANDING = 45.1  # mm over the cloth a standing pin's centre of mass is
LYING = 10.0  # mm over the cloth a lying pin's centre of mass is
FRAME = 0.016  # s a frame shows
#  A game that starts its sounds, those of the bank named third, in the
#  folder named first and leaves as soon as the first sound file shows,
#  never closing them, as named second: at once, nothing of Python's
#  ending run ('exit'); by coming to its end ('return'); by an error
#  ('raise'); or by coming to its end having let its player go ('drop').
#  It writes 'saw' as the file shows; if none does in half a minute it
#  leaves with status 3, its sound process killed first, so that
#  nothing holds what it wrote to open.
LEAVER = '''
import os
import sys
import time

from worQt.gaming.pusher._sound_player import SoundPlayer

folder, how, bank = sys.argv[1:]
player = SoundPlayer()
player.start(folder, bank)
deadline = time.monotonic() + 30.0
while not os.listdir(folder):
  if time.monotonic() > deadline:
    player.__sound_process__.kill()
    os._exit(3)
  time.sleep(0.002)
sys.stdout.write('saw\\n')
sys.stdout.flush()
if how == 'exit':
  os._exit(0)
if how == 'raise':
  raise RuntimeError('the game failed as it began')
if how == 'drop':
  del player
'''
#  A game that starts its sounds, those of the bank named second, in
#  the folder named first and is copied at once by a fork; the copy lets
#  its player go and is gone, nothing of Python's ending run. The game
#  then waits for its sound process to say that its sounds are loaded,
#  or that one would not load, and writes 'went on'; 'cut off' if the
#  process ended having said neither. If neither happens in half a
#  minute it leaves with status 3, its sound process killed first.
FORKER = '''
import os
import sys
import time

from worQt.gaming.pusher._sound_player import SoundPlayer

folder, bank = sys.argv[1:]
player = SoundPlayer()
player.start(folder, bank)
copy = os.fork()
if not copy:
  del player
  os._exit(0)
os.waitpid(copy, 0)
deadline = time.monotonic() + 30.0
while player.running and not (player.ready or player.trouble):
  if time.monotonic() > deadline:
    player.__sound_process__.kill()
    os._exit(3)
  time.sleep(0.01)
  player.heard()
told = player.ready or player.trouble
sys.stdout.write('went on\\n' if told else 'cut off\\n')
sys.stdout.flush()
'''
#  The variable naming, to the banks here in the sound process, the
#  folder they lock; and those banks as 'SoundPlayer.start' is given
#  one.
LOCKED = 'WORQT_TEST_LOCKED_FOLDER'
LOCKING = '%s:lockingBank' % __name__
ORPHANED = '%s:orphanedBank' % __name__


def soundsOf() -> tuple[BilliardsSounds, list]:
  """The sounds with a stand-in for the sound process, and the list all
  it is asked goes into: ('play', name, volume), ('loop', name, volume)
  or ('stop', name)."""
  asked = []
  player = SimpleNamespace()
  player.play = lambda name, volume: asked.append(('play', name, volume))
  player.loop = lambda name, volume: asked.append(('loop', name, volume))
  player.stop = lambda name: asked.append(('stop', name))
  sounds = BilliardsSounds()
  sounds.__sound_player__ = player
  return sounds, asked


def namesOf(asked: list) -> list[str]:
  """The names asked for, in order."""
  return [each[1] for each in asked]


def ballRows(count: int, speed: float) -> numpy.ndarray:
  """'count' samples, a ms apart, of three balls 300 mm apart, unturned,
  the first, white, moving at 'speed' mm/s along x."""
  rows = numpy.zeros((count, len(NAMES), STATE))
  rows[:, :, 0] = 500.0 + 300.0 * numpy.arange(len(NAMES))
  rows[:, :, 1] = 500.0
  rows[:, :, 2] = 1.0
  rows[:, 0, 6] = speed
  return rows


def pinRows(count: int) -> numpy.ndarray:
  """'count' samples, a ms apart, of five pins standing, credited to no
  ball."""
  rows = numpy.zeros((count, 5, PIN_STATE))
  rows[:, :, 0] = numpy.arange(5)
  rows[:, :, 3] = STANDING
  rows[:, :, 4] = 1.0
  rows[:, :, 9] = -1.0
  return rows


def leant(rows: numpy.ndarray, number: int, first: int, last: int,
          degrees: float, height: float) -> None:
  """Leans pin 'number' of 'rows' 'degrees' off upright, its centre of
  mass 'height' mm over the cloth, from sample 'first' up to 'last'."""
  half = math.radians(degrees) / 2.0
  rows[first:last, number, 3] = height
  rows[first:last, number, 4] = math.cos(half)
  rows[first:last, number, 5] = math.sin(half)


def recordingOf(touches: tuple, pins: numpy.ndarray = None) -> Recording:
  """A second of the three balls, white at 2 m/s, with 'touches', and
  in keglebillard the 'pins'."""
  pinParts = () if pins is None else (pins,)
  return Recording(NAMES, 1000.0, (ballRows(1000, 2000.0),), (0,),
                   touches, True, pinParts)


def shown(sounds: BilliardsSounds, recording: Recording,
          seconds: float) -> None:
  """Shows 'recording' from its start for 'seconds', a frame at a
  time."""
  for frame in range(round(seconds / FRAME)):
    sounds.between(recording, frame * FRAME, (frame + 1) * FRAME)


def loaded(sounds: BilliardsSounds, seconds: float) -> None:
  """Waits until the sound process says its sounds are loaded, or that
  one would not load, 'seconds' at most."""
  player = sounds.player
  deadline = time.monotonic() + seconds
  while not (player.ready or player.trouble):
    if time.monotonic() > deadline or not player.running:
      raise AssertionError('the sound process said nothing')
    time.sleep(0.05)
    sounds.heard()


def emptied(folder: str, seconds: float) -> list[str]:
  """What is left in 'folder' once it is empty, or after 'seconds'."""
  deadline = time.monotonic() + seconds
  while os.listdir(folder) and time.monotonic() < deadline:
    time.sleep(0.05)
  return os.listdir(folder)


def written(folder: str, seconds: float) -> list[str]:
  """What is in 'folder' once anything is, or after 'seconds'."""
  deadline = time.monotonic() + seconds
  while not os.listdir(folder) and time.monotonic() < deadline:
    time.sleep(0.002)
  return os.listdir(folder)


def gameRan(game: str, *told: str) -> tuple[int, str, list[str]]:
  """Runs the program 'game', told 'told' after the folder of its own
  its sounds are to be in, which 'LOCKED' names to it too, finding its
  modules where this test finds them: how it ended, all it and its
  sound process wrote, and what was left in the folder once both were
  gone."""
  with tempfile.TemporaryDirectory() as folder:
    env = dict(os.environ)
    env['PYTHONPATH'] = os.pathsep.join(filter(None, sys.path))
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env['QT_QPA_PLATFORM'] = 'offscreen'
    env[LOCKED] = folder
    argv = [sys.executable, '-c', game, folder, *told]
    try:
      status, said = ranFor(argv, str(ROOT), env, 60.0)
    finally:
      os.chmod(folder, 0o700)
    return status, said, sorted(os.listdir(folder))


def leaverRan(how: str, bank: str) -> tuple[int, str, list[str]]:
  """Runs 'LEAVER', leaving 'how', its sounds those of 'bank', as
  'gameRan' runs a game and tells of it."""
  return gameRan(LEAVER, how, bank)


def lockingBank() -> SimpleNamespace:
  """A bank of one sound for the sound process, which locks the folder
  'LOCKED' names, nothing to be removed from it, once the process has
  written that sound's file and made its copies: the process takes a
  bank's sounds one at a time, each written before the next is
  asked for."""
  bank = SimpleNamespace()
  bank.items = lambda: _lockedItems(False)
  return bank


def orphanedBank() -> SimpleNamespace:
  """A bank as 'lockingBank', which then holds the sound process up
  until the game that started it is gone, so that the process finds
  that out before it does anything else."""
  bank = SimpleNamespace()
  bank.items = lambda: _lockedItems(True)
  return bank


def _lockedItems(orphaned: bool) -> Iterator[tuple[str, list]]:
  """The one sound of 'lockingBank' and 'orphanedBank'; asked for
  another, it locks the folder, waits, if 'orphaned', until the
  process that started this one is gone, 20 s at most, and has none."""
  asker = os.getppid()
  yield 'tock', [_sounds.tock(0)]
  os.chmod(os.environ[LOCKED], 0o500)
  deadline = time.monotonic() + 20.0
  while orphaned and os.getppid() == asker:
    if time.monotonic() > deadline:
      raise RuntimeError('the game that started the sounds is not gone')
    time.sleep(0.005)


class TestBilliardsSounds(BilliardsTest):
  """Tests for 'BilliardsSounds'."""

  #  The real sound process is started fourteen times, six of them by
  #  a program of its own: 23 to 33 s together on a machine loaded
  #  eight to fifteen deep, 82 to 90 s with eight of this class run at
  #  once (2026-12-24). No wait inside a test is longer than 60 s, and
  #  with a process made to hang at every start the class took 270 s,
  #  each of the ten tests that wait on it saying so itself: the
  #  deadline is over that.
  __time_out__ = 360.0

  def test_balls_landing(self) -> None:
    """A ball that hopped is heard as it comes down on the cloth, in the
    frame it does and that alone, each hop, lower, softer than the one
    before, whatever the frames; one whose hop none can see is not; nor
    does a ball going off the table, laid aside from one sample to the
    next, land; and a ball on the cloth all the while never does."""
    rows = ballRows(1000, 2000.0)
    fall = 9810.0
    starts, begin = [], 0.1
    for speed in (1500.0, 700.0, 150.0):
      flight = 2.0 * speed / fall
      for k in range(1000):
        t = 0.001 * k - begin
        if 0.0 <= t < flight:
          rows[k, 0, 12] = speed * t - 0.5 * fall * t * t
          rows[k, 0, 13] = speed - fall * t
      begin += flight
      starts.append(begin)
    recording = Recording(NAMES, 1000.0, (rows[:400], rows[400:]), (0, 400),
                          (), True)
    for frame in (0.001, FRAME, 0.05, 1.0):
      sounds, asked = soundsOf()
      heard = []
      for k in range(round(1.0 / frame)):
        sounds.between(recording, frame * k, frame * (k + 1))
        heard.extend([frame * (k + 1)] * (len(asked) - len(heard)))
      self.assertEqual(namesOf(asked), ['landing', 'landing'], frame)
      for when, landed in zip(heard, starts):
        self.assertLess(abs(when - 0.5 * frame - landed),
                        0.5 * frame + 0.0021)
      self.assertGreater(asked[0][2], asked[1][2])
      self.assertAlmostEqual(asked[0][2], sounds.landingVolume(1500.0), 1)
    gone = ballRows(100, -3000.0)
    gone[:50, 0, 12], gone[:50, 0, 13] = 60.0, -900.0
    gone[50:, 0, 1] = -20000.0
    sounds, asked = soundsOf()
    shown(sounds, Recording(NAMES, 1000.0, (gone,), (0,), (
      (0.0495, Touch('off', 'white', '')),), True), 0.1)
    self.assertEqual(asked, [])
    #  Nor one that comes down into a pocket: that has a sound of its own.
    down = ballRows(100, 500.0)
    down[:50, 0, 12], down[:50, 0, 13] = 20.0, -600.0
    sounds, asked = soundsOf()
    shown(sounds, Recording(NAMES, 1000.0, (down,), (0,), (
      (0.0495, Touch('pocket', 'white', '0')),), True), 0.1)
    self.assertEqual(namesOf(asked), ['pocket'])

  def test_dropped(self) -> None:
    """A ball off the table striking the floor knocks, louder the
    harder, and never louder than loud."""
    sounds, asked = soundsOf()
    for speed in (300.0, 1600.0, 4000.0, 9000.0):
      sounds.dropped(speed)
    self.assertEqual(namesOf(asked), ['floor'] * 4)
    volumes = [each[2] for each in asked]
    self.assertEqual(volumes, sorted(volumes))
    self.assertLess(volumes[0], volumes[1])
    self.assertEqual(volumes[2:], [1.0, 1.0])
    sounds.enabled = False
    sounds.dropped(1000.0)
    self.assertEqual(len(asked), 4)

  def test_touches(self) -> None:
    """Each kind of contact asks for its own sound as the shot shown
    passes it, every one of them in the bank; a ball off the table, a
    kind there is no sound for and a ball not in the shot ask for
    none."""
    touches = ((0.010, Touch('ball', 'white', 'red')),
               (0.030, Touch('cushion', 'white', 'left')),
               (0.050, Touch('pin', 'white', '3')),
               (0.070, Touch('pin', 'red', '4')),
               (0.090, Touch('pocket', 'white', 'head left')),
               (0.110, Touch('pocket', 'red', 'foot right')),
               (0.130, Touch('off', 'white', '')),
               (0.150, Touch('jaw', 'white', 'head left')),
               (0.170, Touch('ball', 'ghost', 'white')),
               (0.190, Touch('ball', 'white', 'nobody')))
    sounds, asked = soundsOf()
    recording = recordingOf(touches, pinRows(1000))
    for frame in range(10):
      sounds.between(recording, 0.02 * frame, 0.02 * (frame + 1))
    self.assertEqual(namesOf(asked), ['clack', 'thud', 'pin3', 'sadPin4',
                                      'pocket', 'sadPocket'])
    self.assertEqual({each[0] for each in asked}, {'play'})
    sounds.struck(2000.0)
    sounds.fanfare()
    sounds.fastForward(True)
    sounds.fastForward(False)
    self.assertEqual(namesOf(asked)[6:], ['tock', 'fanfare', 'windUp',
                                          'whirr', 'whirr', 'windDown'])
    sounds.dropped(1000.0)
    hopped = ballRows(100, 0.0)
    hopped[49, 0, 12], hopped[49, 0, 13] = 0.5, -900.0
    shown(sounds, Recording(NAMES, 1000.0, (hopped,), (0,), (), True), 0.1)
    self.assertEqual(namesOf(asked)[12:], ['floor', 'landing'])
    for number in range(5):
      for credit in (-1.0, float(NAMES.index('red'))):
        sounds, more = soundsOf()
        pins = pinRows(1000)
        leant(pins, number, 100, 1000, 90.0, LYING)
        pins[100:, number, 9] = credit
        pins[500:, (number + 1) % 5, 8] = 2.0
        touched = ((0.2, Touch('pin', 'white', str(number))),
                   (0.3, Touch('pin', 'red', str(number))),
                   (0.6, Touch('ball', 'red', 'white')),
                   (0.7, Touch('ball', 'red', 'yellow')))
        shown(sounds, recordingOf(touched, pins), 0.8)
        asked.extend(more)
    self.assertEqual(set(namesOf(asked)), set(_sounds.takes()))

  def test_louder_the_faster(self) -> None:
    """A meeting sounds louder the faster, from faint to full; a ball
    into a cushion as loud as its own speed makes it, balls meeting as
    the speed they close at; a ball into a pocket never faintly."""
    sounds, asked = soundsOf()
    volumes = [sounds.volumeOf(speed) for speed in
               (0.0, 500.0, 2000.0, 3500.0, 9000.0)]
    self.assertEqual(volumes, sorted(volumes))
    self.assertAlmostEqual(volumes[0], 0.12, 9)
    self.assertEqual(volumes[-2:], [1.0, 1.0])
    touches = ((0.010, Touch('cushion', 'white', 'left')),
               (0.030, Touch('ball', 'white', 'red')),
               (0.050, Touch('ball', 'yellow', 'red')),
               (0.070, Touch('pocket', 'yellow', 'head left')))
    recording = recordingOf(touches)
    shown(sounds, recording, 0.1)
    self.assertEqual(namesOf(asked), ['thud', 'clack', 'clack', 'pocket'])
    self.assertAlmostEqual(asked[0][2], sounds.volumeOf(2000.0), 9)
    self.assertAlmostEqual(asked[1][2], sounds.volumeOf(2000.0), 9)
    self.assertAlmostEqual(asked[2][2], sounds.volumeOf(0.0), 9)
    self.assertAlmostEqual(asked[3][2], 0.5, 9)

  def test_few_at_once(self) -> None:
    """Six contacts in one frame ask for four sounds; the two passed
    over are not made up for in the next."""
    six = tuple((0.001 * (k + 1), Touch('cushion', 'white', 'left'))
                for k in range(6))
    sounds, asked = soundsOf()
    recording = recordingOf(six)
    sounds.between(recording, 0.0, FRAME)
    self.assertEqual(namesOf(asked), ['thud'] * 4)
    sounds.between(recording, FRAME, 2.0 * FRAME)
    self.assertEqual(len(asked), 4)

  def test_from_the_start(self) -> None:
    """A contact there as the shot begins, logged at its start (the cue
    ball struck into the cushion it lies against), sounds in the shot's
    first frame, as loud as the ball was struck fast, and in no later
    one, nor in a frame showing nothing of the shot yet; a contact on a
    later frame's edge sounds once, in the frame ending there; shown
    again from the start, a replay, both sound again."""
    touches = ((0.0, Touch('cushion', 'white', 'left')),
               (FRAME, Touch('ball', 'white', 'red')))
    sounds, asked = soundsOf()
    recording = recordingOf(touches)
    sounds.between(recording, 0.0, 0.0)
    self.assertEqual(asked, [])
    sounds.between(recording, 0.0, FRAME)
    self.assertEqual(namesOf(asked), ['thud', 'clack'])
    self.assertAlmostEqual(asked[0][2], sounds.volumeOf(2000.0), 9)
    sounds.between(recording, FRAME, 2.0 * FRAME)
    sounds.between(recording, 2.0 * FRAME, 3.0 * FRAME)
    self.assertEqual(len(asked), 2)
    sounds.between(recording, 0.0, FRAME)
    self.assertEqual(namesOf(asked), ['thud', 'clack'] * 2)

  def test_carom(self) -> None:
    """In keglebillard red meeting its second white is the happy one,
    once: not its first white, not the same white again, not the whites
    meeting each other; in three-cushion never."""
    touches = ((0.010, Touch('ball', 'red', 'white')),
               (0.030, Touch('ball', 'white', 'red')),
               (0.050, Touch('ball', 'white', 'yellow')),
               (0.070, Touch('ball', 'yellow', 'red')),
               (0.090, Touch('ball', 'red', 'yellow')))
    sounds, asked = soundsOf()
    shown(sounds, recordingOf(touches, pinRows(1000)), 0.11)
    self.assertEqual(namesOf(asked), ['clack', 'clack', 'clack', 'clack',
                                      'carom', 'clack'])
    sounds, asked = soundsOf()
    shown(sounds, recordingOf(touches), 0.11)
    self.assertEqual(namesOf(asked), ['clack'] * 5)

  def test_landing_on_the_cloth(self) -> None:
    """A pin rings its own note, softly, as it comes down onto the
    cloth: tipped over where it stood, or turned over in the air first;
    lying high in the air it rings nothing; one credited to red rings
    the sad one."""
    sounds, asked = soundsOf()
    pins = pinRows(1000)
    leant(pins, 3, 100, 1000, 90.0, LYING)
    shown(sounds, recordingOf((), pins), 0.5)
    self.assertEqual(asked, [('play', 'pin3', sounds.__landed_volume__)])
    sounds, asked = soundsOf()
    pins = pinRows(1000)
    leant(pins, 3, 100, 1000, 90.0, 200.0)
    shown(sounds, recordingOf((), pins), 0.5)
    self.assertEqual(asked, [])
    sounds, asked = soundsOf()
    pins = pinRows(1000)
    leant(pins, 2, 100, 300, 90.0, 200.0)
    leant(pins, 2, 300, 1000, 90.0, LYING)
    shown(sounds, recordingOf((), pins), 0.25)
    self.assertEqual(asked, [])
    shown(sounds, recordingOf((), pins), 0.5)
    self.assertEqual(namesOf(asked), ['pin2'])
    sounds, asked = soundsOf()
    pins = pinRows(1000)
    leant(pins, 4, 100, 1000, 90.0, LYING)
    pins[100:, 4, 9] = float(NAMES.index('red'))
    shown(sounds, recordingOf((), pins), 0.5)
    self.assertEqual(asked, [('play', 'sadLand4',
                              sounds.__landed_volume__)])

  def test_landing_once(self) -> None:
    """A pin tumbling through the air rings nothing however often its
    axis passes lying; it rings once as it comes down, and not again
    for a bounce in the same shot; the shot shown again, or the next
    one, rings it again."""
    sounds, asked = soundsOf()
    pins = pinRows(1000)
    for turn in range(8):
      first = 100 + 50 * turn
      leant(pins, 1, first, first + 25, 90.0, 150.0)
      leant(pins, 1, first + 25, first + 50, 20.0, 150.0)
    leant(pins, 1, 500, 600, 90.0, LYING)
    leant(pins, 1, 600, 700, 30.0, 80.0)
    leant(pins, 1, 700, 1000, 90.0, LYING)
    recording = recordingOf((), pins)
    shown(sounds, recording, 0.48)
    self.assertEqual(asked, [])
    shown(sounds, recording, 1.0)
    self.assertEqual(namesOf(asked), ['pin1'])
    shown(sounds, recording, 1.0)
    self.assertEqual(namesOf(asked), ['pin1', 'pin1'])

  def test_evaporates(self) -> None:
    """A pin going off the table fizzes as it goes, once, and rings no
    landing, lying as it may; one that came down onto the cloth, rang,
    and goes off after fizzes all the same."""
    sounds, asked = soundsOf()
    pins = pinRows(1000)
    leant(pins, 0, 100, 1000, 90.0, 60.0)
    pins[200:, 0, 8] = 2.0
    shown(sounds, recordingOf((), pins), 0.5)
    self.assertEqual(asked, [('play', 'evaporate',
                              sounds.__fizzle_volume__)])
    sounds, asked = soundsOf()
    pins = pinRows(1000)
    leant(pins, 2, 100, 1000, 90.0, LYING)
    pins[400:, 2, 8] = 2.0
    shown(sounds, recordingOf((), pins), 0.6)
    self.assertEqual(asked, [
      ('play', 'pin2', sounds.__landed_volume__),
      ('play', 'evaporate', sounds.__fizzle_volume__)])

  def test_fast_forward(self) -> None:
    """A shot played fast winds up and whirrs over and over, once
    however often it is said; no longer fast, the whirr stops and it
    winds down; the sounds turned off while it whirrs, the whirr
    stops; turned off, it never begins."""
    sounds, asked = soundsOf()
    sounds.fastForward(True)
    sounds.fastForward(True)
    self.assertEqual(asked, [('play', 'windUp', 0.6),
                             ('loop', 'whirr', 0.45)])
    sounds.fastForward(False)
    sounds.fastForward(False)
    self.assertEqual(asked[2:], [('stop', 'whirr'),
                                 ('play', 'windDown', 0.5)])
    sounds.fastForward(True)
    sounds.enabled = False
    self.assertEqual(asked[-1], ('stop', 'whirr'))
    count = len(asked)
    sounds.fastForward(False)
    sounds.fastForward(True)
    self.assertEqual(len(asked), count)

  def test_turned_off(self) -> None:
    """Turned off, nothing is asked for; on again, it is."""
    sounds, asked = soundsOf()
    self.assertTrue(sounds.enabled)
    sounds.enabled = False
    self.assertFalse(sounds.enabled)
    touches = ((0.010, Touch('ball', 'white', 'red')),)
    sounds.between(recordingOf(touches), 0.0, FRAME)
    sounds.struck(2000.0)
    sounds.fanfare()
    self.assertEqual(asked, [])
    sounds.enabled = True
    sounds.between(recordingOf(touches), 0.0, FRAME)
    self.assertEqual(namesOf(asked), ['clack'])

  def test_leaves_no_files(self) -> None:
    """The sound process removes each file it wrote once its sounds are
    loaded from it, or would not load; closed, it is gone and so is
    every file."""
    with tempfile.TemporaryDirectory() as folder:
      sounds = BilliardsSounds()
      try:
        sounds.start(folder)
        process = sounds.player.__sound_process__
        loaded(sounds, 20.0)
        self.assertEqual(emptied(folder, 10.0), [])
        self.assertTrue(sounds.player.running)
      finally:
        sounds.close()
      self.assertFalse(sounds.player.running)
      self.assertFalse(process.is_alive())
      self.assertEqual(os.listdir(folder), [])

  def test_closed_early(self) -> None:
    """Closed before its sounds are loaded, at once or while it writes
    them, the sound process is gone and no file of its own is left,
    whichever sound the file is named for; the files of another game's
    sound process, numbered one more, or its number the beginning of
    theirs or theirs the beginning of its, are left alone."""
    with tempfile.TemporaryDirectory() as folder:
      sounds = BilliardsSounds()
      sounds.start(folder)
      process = sounds.player.__sound_process__
      sounds.close()
      self.assertFalse(sounds.player.running)
      self.assertFalse(process.is_alive())
      self.assertEqual(os.listdir(folder), [])
      sounds.start(folder)
      process = sounds.player.__sound_process__
      self.assertTrue(written(folder, 20.0), 'no sound file was written')
      own = process.pid
      others = [_fileName(number, 'clack', 0)
                for number in (own + 1, 10 * own + 7, own // 10)]
      for name in (_fileName(own, 'unheard', 0), *others):
        Path(folder, name).write_bytes(b'')
      sounds.close()
      self.assertFalse(process.is_alive())
      self.assertEqual(sorted(os.listdir(folder)), sorted(others))
      self.assertIsNone(sounds.player.leftover)

  def test_asker_gone(self) -> None:
    """A game gone at once, nothing of Python's ending run, its sounds
    never closed: the sound process ends by itself and removes every
    file it wrote."""
    status, said, left = leaverRan('exit', BANK)
    self.assertEqual(status, 0, said)
    self.assertIn('saw', said)
    self.assertNotIn('Traceback', said)
    self.assertEqual(left, [], said)

  def test_asker_gone_stuck(self) -> None:
    """A game gone at once, its sounds' folder locked: the sound
    process, which cannot remove its file, ends without a fuss all the
    same."""
    if os.geteuid() == 0:
      self.skipTest('root removes files from any folder')
    status, said, left = leaverRan('exit', ORPHANED)
    self.assertEqual(status, 0, said)
    self.assertIn('saw', said)
    self.assertNotIn('Traceback', said)
    self.assertEqual(len(left), 1, said)

  def test_never_closed(self) -> None:
    """A game that comes to its end, or fails, while its sounds are
    still loading, never having closed them, leaves no file either:
    they are closed as Python ends, and nothing fails there but what
    failed in the game."""
    for how, ending in (('return', 0), ('raise', 1)):
      status, said, left = leaverRan(how, BANK)
      self.assertEqual(status, ending, said)
      self.assertIn('saw', said)
      self.assertEqual(said.count('Traceback'), ending, said)
      self.assertEqual(left, [], (how, said))

  def test_let_go(self) -> None:
    """A player let go while its sounds load, never closed, takes its
    sound process with it: the process ends, soon, not when Python
    does, and no file of its own is left."""
    with tempfile.TemporaryDirectory() as folder:
      player = SoundPlayer()
      player.start(folder, BANK)
      process = player.__sound_process__
      try:
        self.assertTrue(written(folder, 20.0), 'no sound file was written')
        del player
        gc.collect()
        process.join(10.0)
        self.assertFalse(process.is_alive())
        self.assertEqual(emptied(folder, 10.0), [])
      finally:
        if process.is_alive():
          process.kill()
          process.join(10.0)

  def test_let_go_at_the_end(self) -> None:
    """A game that lets its player go while its sounds load and comes
    to its end at once leaves no file either: the sound process is not
    left to Python's ending, which ends it where it is, its files
    lying."""
    status, said, left = leaverRan('drop', BANK)
    self.assertEqual(status, 0, said)
    self.assertIn('saw', said)
    self.assertNotIn('Traceback', said)
    self.assertEqual(left, [], said)

  def test_closed_let_go(self) -> None:
    """A player closed is held by nothing: let go, it is gone, not
    kept until Python ends, one more for every window opened and
    closed."""
    with tempfile.TemporaryDirectory() as folder:
      player = SoundPlayer()
      player.start(folder, BANK)
      player.close()
      kept = weakref.ref(player)
      del player
      gc.collect()
      self.assertIsNone(kept())

  def test_forked(self) -> None:
    """A copy of the game made by a fork, letting its copy of the
    player go, ends nothing: the sounds are the game's own, which
    hears them loaded, or that one would not load, as ever, and which
    leaves no file as it ends."""
    status, said, left = gameRan(FORKER, BANK)
    self.assertEqual(status, 0, said)
    self.assertIn('went on', said)
    self.assertNotIn('Traceback', said)
    self.assertEqual(left, [], said)

  def test_folder_unread(self) -> None:
    """A folder that may be written to but not looked in does not make
    'close' raise: the sound process is gone, and 'leftover', which
    told of nothing while the files went as they were loaded, tells
    that none could be looked for; the folder to be looked in again
    and the sounds started in it once more, it tells of nothing: what
    it told was of the time before."""
    if os.geteuid() == 0:
      self.skipTest('root looks in any folder')
    with tempfile.TemporaryDirectory() as folder:
      sounds = BilliardsSounds()
      sounds.start(folder)
      process = sounds.player.__sound_process__
      try:
        loaded(sounds, 20.0)
        self.assertEqual(emptied(folder, 10.0), [])
        sounds.heard()
        self.assertIsNone(sounds.player.leftover)
        os.chmod(folder, 0o300)
        sounds.close()
      finally:
        os.chmod(folder, 0o700)
        sounds.close()
      self.assertFalse(process.is_alive())
      self.assertIsNotNone(sounds.player.leftover)
      sounds.start(folder)
      try:
        self.assertTrue(sounds.player.running)
        self.assertIsNone(sounds.player.leftover)
      finally:
        sounds.close()

  def test_file_stuck(self) -> None:
    """A file the sound process cannot remove, its folder locked once
    the file was written, is told by 'leftover', apart from 'trouble',
    which is about the sounds, the process going on; and 'close',
    which cannot remove the file either, ends it, raises nothing and
    tells of the file too."""
    if os.geteuid() == 0:
      self.skipTest('root removes files from any folder')
    before = os.environ.get(LOCKED)
    with tempfile.TemporaryDirectory() as folder:
      os.environ[LOCKED] = folder
      player = SoundPlayer()
      try:
        player.start(folder, LOCKING)
        process = player.__sound_process__
        deadline = time.monotonic() + 30.0
        while player.leftover is None or not (
            player.ready or player.trouble):
          if time.monotonic() > deadline or not player.running:
            raise AssertionError('no file left was told of: %r, %r' % (
              player.leftover, player.trouble))
          time.sleep(0.05)
          player.heard()
        self.assertNotEqual(player.trouble, player.leftover)
        if player.ready:
          self.assertIsNone(player.trouble)
        self.assertTrue(player.running)
        player.close()
        self.assertFalse(process.is_alive())
        self.assertIsNotNone(player.leftover)
        self.assertEqual(len(os.listdir(folder)), 1)
      finally:
        os.chmod(folder, 0o700)
        player.close()
        if before is None:
          del os.environ[LOCKED]
        else:
          os.environ[LOCKED] = before
