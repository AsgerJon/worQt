"""
The 'worQt.gaming.billiards.gui' package shows a three-cushion table in
3D, drawn by Qt Quick 3D:

- roomLight, radianceBytes: the light of the room round the table, an
  HDR image the scene is lit by and the balls mirror, and its '.hdr'
  bytes.
- Prism: a piece of the table's triangles, or a ball's trail, for Qt
  Quick 3D.
- handPicture, cuePicture, HAND_LENGTH, HAND_WIDTH, STROKE_MOST: a
  gloved bridge hand and the cue in it, seen from above, two pictures
  laid behind ball 1 with the last shot's trails, the cue sliding back
  and forth through the bridge as it strikes, as 'cueBackAt' has it:
  drawn back, held, sent on to meet the ball, following through
  'FOLLOW_SHARE' of the backswing over 'FOLLOW_SECONDS'.
- TableView: the table and its balls, 'carom.qml' in a 'QQuickWidget';
  a drag turns round the table, the wheel comes nearer.
- HitPicker, PaintHitPicker: the cue ball's face, the point struck
  chosen on it.
- ShotPanel, PaintShotPanel: where a shot is set up, beside the table:
  how the game stands, the choices the rules give, the cue ball, the
  ball looked from, 'Mark', '▸▸ Fast' and 'Skip lag' and, with the full
  map, the point struck and the power; the stroke on the table takes
  the shot.
- UnfoldedMap, PaintUnfoldedMap: the table unfolded beside it, its
  mirrored copies and the arc of the English across them.
- BilliardsSounds: what a shot shown sounds like, played in a process
  of its own.
- StillLife, Viewpoint: what a game is played with, table, balls and
  pins, in one picture, a lens over a pin's rings, lit once and coloured
  as often as asked, and where it is seen from.
- ColourWindow: the one window for all the colours of the game played:
  its things in a 'LiveryView', and the two colours of the one chosen
  each in a 'ColourSelector', made of a 'ColourField' of shades, a
  'HueSlider', a 'HexField' and 'ColourSwatches'; and the balls' marks
  in a 'MarkPanel', of 'ChoiceRow's.
- BilliardsToolBar: the buttons above the table, the field of view,
  the aim step and the boxes, 'Hand', 'Sound' and 'Shadow'.
- BilliardsWindow: the window round it, the balls moving on the
  cloth; 'savedLanguage', the language it was last told to speak, and
  'savedOpponent', whom it was last told to play against,
  'savedOpening', how it was last told to open a three-cushion game,
  one of 'OPENINGS', 'savedBallDesign', the marks the balls were last
  told to carry, 'savedLiveries', the colours each game was last told
  to have, 'savedRules', the rule book it was last told to judge
  three-cushion by, and 'savedPhysics', the engine it was last told to
  play three-cushion by, one of 'PHYSICS'.
- BilliardsApp: the application, run with 'python -m
  worQt.gaming.billiards'.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from ._room_light import radianceBytes, roomLight
from ._prism import Prism
from ._hand_picture import HAND_LENGTH, HAND_WIDTH, STROKE_MOST
from ._hand_picture import FOLLOW_SECONDS, FOLLOW_SHARE
from ._hand_picture import cueBackAt, cuePicture, handPicture
from ._table_view import TableView
from ._billiards_tool_bar import BilliardsToolBar
from ._hit_picker import HitPicker, PaintHitPicker
from ._shot_panel import ShotPanel, PaintShotPanel
from ._unfolded_map import UnfoldedMap, PaintUnfoldedMap
from ._billiards_sounds import BilliardsSounds
from ._viewpoint import Viewpoint
from ._still_life import StillLife
from ._livery_view import LiveryView, PaintLiveryView
from ._colour_field import ColourField, PaintColourField
from ._hue_slider import HueSlider, PaintHueSlider
from ._hex_field import HexField, PaintHexField
from ._colour_swatches import ColourSwatches, PaintColourSwatches
from ._colour_selector import ColourSelector, PaintColourSelector
from ._choice_row import ChoiceRow, PaintChoiceRow
from ._mark_panel import MarkPanel
from ._colour_window import ColourWindow
from ._billiards_window import BilliardsWindow, savedLanguage
from ._billiards_window import savedOpponent
from ._billiards_window import OPENINGS, savedOpening
from ._billiards_window import savedBallDesign, savedRules
from ._billiards_window import PHYSICS, savedPhysics
from ._billiards_window import savedLiveries
from ._billiards_app import BilliardsApp

__all__ = (
  'radianceBytes',
  'roomLight',
  'Prism',
  'HAND_LENGTH',
  'HAND_WIDTH',
  'handPicture',
  'cuePicture',
  'cueBackAt',
  'STROKE_MOST',
  'FOLLOW_SECONDS',
  'FOLLOW_SHARE',
  'TableView',
  'BilliardsToolBar',
  'HitPicker',
  'PaintHitPicker',
  'ShotPanel',
  'PaintShotPanel',
  'UnfoldedMap',
  'PaintUnfoldedMap',
  'BilliardsSounds',
  'Viewpoint',
  'StillLife',
  'LiveryView',
  'PaintLiveryView',
  'ColourField',
  'PaintColourField',
  'HueSlider',
  'PaintHueSlider',
  'HexField',
  'PaintHexField',
  'ColourSwatches',
  'PaintColourSwatches',
  'ColourSelector',
  'PaintColourSelector',
  'ChoiceRow',
  'PaintChoiceRow',
  'MarkPanel',
  'ColourWindow',
  'BilliardsWindow',
  'savedLanguage',
  'savedOpponent',
  'OPENINGS',
  'savedOpening',
  'savedBallDesign',
  'savedLiveries',
  'savedRules',
  'PHYSICS',
  'savedPhysics',
  'BilliardsApp',
)
