//  Apache-2.0 license
//  Copyright (c) 2026 Asger Jon Vistisen
//
//  ScoreBar is the score over the view (the user: "Have a more
//  satisfactory GUI showing current score and run"): as three-cushion
//  television shows it, one bar along the bottom of the view. Both
//  players side by side, each his ball, his name, under it his innings
//  or series, average and best, and his points large beside the
//  middle; the middle the distance and the inning or series under
//  way. The player at the table is the lit one: his points on his
//  ball's colour, a gold line over his half, his name bright, and
//  beside his points the run under way; the other is dim. Over his half
//  float the flags of the moment: match ball or the last series, pins
//  due with the reds made in a row, a cushion due. A line under each
//  half grows towards the middle as the points near the distance.
//
//  'info' holds it all, shaped as the club board's 'info' is
//  ('BilliardsWindow._gameBoard'). Of it the bar reads 'names',
//  'balls', 'points', 'stats', 'labels', 'shares', 'at', 'won', 'run',
//  'runLabel', 'title', 'roundLabel', 'round', 'due', 'dueLabel',
//  'lamp' and 'lampOn'. The balls may have any colours (the user): of
//  each player's, 'inks' is what his points are written in on it, 'rims'
//  the rim of its disc and his way to the distance, paler than a ball
//  too dark to show on the bar, else the ball's own, and 'dot' the mark
//  on the marked white. Four facts are new, each left out without harm:
//  'phase', the match's own, and 'lagLabel', the word for the lag, said
//  in the middle while 'phase' is 'lag' or 'choose'; 'cushionDue' and
//  'cushionLabel', keglebillard's rule 5.11. A board with no names, a
//  free table or the sandbox, shows no bar.
//
//  Pure Qt Quick: rectangles and text, nothing that needs a GPU. The
//  bar is 'height' tall and as wide as its parent lets it be, 'widest'
//  at most; whoever shows it lays its bottom where it belongs. Short of
//  room it writes a long name smaller, then cuts it short; lets go of
//  the small figures; and last of the balls. It holds no pointer
//  handler: the view under it is meant to keep its mouse.

import QtQuick

Item {
  id: bar

  property var info: ({})
  //  The widest the bar is, and the room it leaves either side of it.
  property real widest: 1120
  property real beside: 12
  //  Whether points count up to a new figure, or stand there at once.
  property bool counting: true

  readonly property var names: info.names || ["", ""]
  readonly property var balls: info.balls || ["#f2ecd9", "#f5b21b"]
  readonly property var rims: info.rims || balls
  readonly property var inks: info.inks || [ink, ink]
  readonly property var points: info.points || [0, 0]
  readonly property var stats: info.stats || [["", "", ""], ["", "", ""]]
  readonly property var labels: info.labels || ["", "", ""]
  readonly property var shares: info.shares || [0, 0]
  readonly property int at: info.at === undefined ? -1 : info.at
  readonly property int won: info.won === undefined ? -1 : info.won
  readonly property int run: info.run || 0
  readonly property int due: info.due === undefined ? -1 : info.due
  //  Keglebillard, told as the club board tells it: pins may be due.
  readonly property bool kegler: due >= 0
  readonly property bool lagging: info.phase === "lag"
                                  || info.phase === "choose"
  readonly property bool manned: (names[0] || "") !== ""
                                 || (names[1] || "") !== ""

  readonly property color slab: "#f215181c"
  readonly property color gold: "#e5c07b"
  readonly property color amber: "#ffad2a"
  readonly property color red: "#ff4134"
  readonly property color green: "#58f08f"
  readonly property color cream: "#f6f0e4"
  readonly property color faint: "#948b7c"
  readonly property color ink: "#15181c"

  //  The parts of a half, from its outer end to the middle: the ball,
  //  who it is (the name over the small figures), the run, the points.
  readonly property real middleWidth: 132
  readonly property real pointsWidth: 96
  readonly property real runWidth: 62
  readonly property real halfWidth: (width - middleWidth) / 2
  readonly property bool balled: halfWidth >= 300
  readonly property real whoStart: balled ? 46 : 12
  readonly property real whoWidth: Math.max(
    0, halfWidth - whoStart - 8 - runWidth - 6 - pointsWidth)
  //  Short of room for the small figures of either half, both let go
  //  of them and the names stand alone.
  readonly property bool lean:
    whoWidth < Math.max(left.figuresWidth, right.figuresWidth)

  //  The flags of the moment, the player's at the table: each its
  //  words, its tone, and how many of its two pips are lit, none of
  //  them when below nought.
  readonly property var flags: {
    const out = []
    if (info.lampOn && info.lamp)
      out.push({ words: info.lamp, tone: "amber", pips: -1 })
    if (kegler && due >= 1 && info.dueLabel)
      out.push({ words: info.dueLabel, tone: due >= 2 ? "red" : "quiet",
                 pips: Math.min(due, 2) })
    if (info.cushionDue && info.cushionLabel)
      out.push({ words: info.cushionLabel, tone: "amber", pips: -1 })
    return out
  }

  visible: manned
  width: parent ? Math.min(widest, parent.width - 2 * beside) : widest
  height: 64

  //  One player's half, the second mirrored: 'across' lays a part
  //  'room' wide 'out' from the half's outer end.
  component Half: Item {
    id: half
    property int index: 0
    readonly property bool mirrored: index === 1
    readonly property bool playing: bar.at === index
    readonly property bool winner: bar.won === index
    readonly property bool lit: playing || winner
    readonly property bool dim:
      (bar.at >= 0 || bar.won === 0 || bar.won === 1) && !lit
    readonly property color ball: bar.balls[index] || "#f2ecd9"
    readonly property color rim: bar.rims[index] || "#f2ecd9"
    readonly property real share:
      Math.max(0, Math.min(1, bar.shares[index] || 0))
    readonly property real figuresWidth: figures.implicitWidth
    readonly property real trackWidth:
      Math.max(0, width - bar.pointsWidth - 16)
    readonly property int target: bar.points[index] || 0
    property real shown: 0
    width: bar.halfWidth
    height: bar.height
    Component.onCompleted: shown = target
    onTargetChanged: shown = target
    Behavior on shown {
      enabled: bar.counting
      NumberAnimation { duration: 450 }
    }

    function across(out, room) {
      return mirrored ? width - out - room : out
    }

    //  Lit: the half of the player at the table, or of the winner.
    Rectangle {
      anchors.fill: parent
      anchors.margins: 1
      color: half.lit ? Qt.rgba(1, 1, 1, 0.085) : "transparent"
    }

    //  The ball he plays; keglebillard's marked white wears its dot.
    Rectangle {
      visible: bar.balled
      x: half.across(14, width)
      y: bar.lean ? 21 : 10
      width: 22
      height: 22
      radius: 11
      color: half.ball
      border.width: Qt.colorEqual(half.rim, half.ball) ? 0 : 1.5
      border.color: half.rim
      opacity: half.dim ? 0.6 : 1
      Rectangle {
        visible: bar.kegler && half.mirrored
        anchors.centerIn: parent
        width: 6
        height: 6
        radius: 3
        color: bar.info.dot || "#101010"
      }
    }

    Text {
      x: half.across(bar.whoStart, bar.whoWidth)
      y: bar.lean ? 18 : 7
      width: bar.whoWidth
      height: 28
      text: bar.names[half.index] || ""
      color: half.dim ? "#a39886" : bar.cream
      font.pixelSize: 20
      font.bold: true
      //  A long name is written smaller before it is cut short.
      fontSizeMode: Text.HorizontalFit
      minimumPixelSize: 15
      elide: Text.ElideRight
      horizontalAlignment: half.mirrored ? Text.AlignRight
                                         : Text.AlignLeft
      verticalAlignment: Text.AlignVCenter
    }

    //  The small figures: innings or series, average, best.
    Row {
      id: figures
      x: half.across(bar.whoStart, width)
      y: 36
      spacing: 14
      opacity: bar.lean ? 0 : 1
      Repeater {
        model: 3
        delegate: Row {
          spacing: 5
          Text {
            anchors.baseline: figure.baseline
            text: bar.labels[index] || ""
            color: bar.faint
            font.pixelSize: 12
            font.letterSpacing: 0.6
          }
          Text {
            id: figure
            text: (bar.stats[half.index] || [])[index] || ""
            color: half.dim ? "#a39886" : "#ded5c4"
            font.pixelSize: 15
            font.bold: true
          }
        }
      }
    }

    //  The run under way, the player's at the table alone; its room is
    //  kept in the other half, so nothing moves as the turn passes.
    Item {
      visible: half.playing
      x: half.across(half.width - bar.pointsWidth - 6 - bar.runWidth,
                     bar.runWidth)
      width: bar.runWidth
      height: parent.height
      Text {
        y: 9
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        text: bar.info.runLabel || ""
        color: bar.faint
        font.pixelSize: 12
        font.letterSpacing: 1
      }
      Text {
        y: 22
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        text: String(bar.run)
        color: bar.run > 0 ? bar.gold : bar.faint
        font.pixelSize: 28
        font.bold: true
      }
    }

    //  The points, counting up; on his ball's colour while he plays.
    Rectangle {
      x: half.across(half.width - width, width)
      y: 1
      width: bar.pointsWidth
      height: parent.height - 2
      color: half.lit ? half.ball : "#0c0d0f"
      Text {
        anchors.centerIn: parent
        text: String(Math.round(half.shown))
        color: half.lit ? bar.inks[half.index]
                        : half.dim ? "#b4ab9b" : bar.cream
        font.pixelSize: 44
        font.bold: true
      }
    }

    //  The way to the distance, growing towards the middle.
    Rectangle {
      x: half.across(8, width)
      y: parent.height - 6
      width: half.trackWidth
      height: 3
      color: Qt.rgba(1, 1, 1, 0.1)
    }
    Rectangle {
      x: half.across(8, width)
      y: parent.height - 6
      width: Math.round(half.trackWidth * half.share)
      height: 3
      color: half.rim
      opacity: half.dim ? 0.55 : 1
    }

    //  The gold line over the half of the player at the table; green
    //  over the winner's.
    Rectangle {
      visible: half.lit
      x: half.across(3, width)
      y: 1
      width: parent.width - 3
      height: 3
      color: half.winner ? bar.green : bar.gold
    }
  }

  Rectangle {
    anchors.fill: parent
    radius: 4
    color: bar.slab
    border.width: 1
    border.color: Qt.rgba(0.898, 0.753, 0.482, 0.6)
  }

  Half { id: left; index: 0 }
  Half { id: right; index: 1; x: bar.halfWidth + bar.middleWidth }

  //  The middle: the distance, and under it the inning or series under
  //  way, at a lag the lag's own word.
  Item {
    x: bar.halfWidth
    width: bar.middleWidth
    height: parent.height
    Text {
      y: 8
      width: parent.width
      height: 26
      horizontalAlignment: Text.AlignHCenter
      verticalAlignment: Text.AlignVCenter
      text: bar.info.title || ""
      color: bar.gold
      font.pixelSize: 19
      font.bold: true
      font.letterSpacing: 1
    }
    Row {
      visible: !bar.lagging
      anchors.horizontalCenter: parent.horizontalCenter
      y: 36
      spacing: 6
      Text {
        anchors.baseline: round.baseline
        text: bar.info.roundLabel || ""
        color: bar.faint
        font.pixelSize: 12
        font.letterSpacing: 1
      }
      Text {
        id: round
        text: bar.info.round === undefined ? "" : String(bar.info.round)
        color: "#ded5c4"
        font.pixelSize: 15
        font.bold: true
      }
    }
    Text {
      visible: bar.lagging
      x: 6
      y: 35
      width: parent.width - 12
      height: 20
      horizontalAlignment: Text.AlignHCenter
      verticalAlignment: Text.AlignVCenter
      text: bar.info.lagLabel || ""
      color: bar.cream
      font.pixelSize: 14
      font.bold: true
      font.letterSpacing: 1
      fontSizeMode: Text.HorizontalFit
      minimumPixelSize: 9
    }
  }

  //  The flags, floating over the half of the player at the table,
  //  from the middle outwards.
  Row {
    visible: bar.at >= 0
    x: bar.at === 1 ? bar.halfWidth + bar.middleWidth
                    : bar.halfWidth - width
    y: -height - 4
    spacing: 4
    layoutDirection: bar.at === 1 ? Qt.LeftToRight : Qt.RightToLeft
    Repeater {
      model: bar.flags
      delegate: Rectangle {
        id: flag
        //  Kept by name: the pips' own 'modelData' hides this one.
        readonly property int pips: modelData.pips
        readonly property bool alarm: modelData.tone === "red"
        readonly property bool quiet: modelData.tone === "quiet"
        width: said.implicitWidth + 20
        height: 26
        radius: 4
        color: alarm ? bar.red : quiet ? bar.slab : bar.amber
        border.width: quiet ? 1 : 0
        border.color: bar.amber
        Row {
          id: said
          anchors.centerIn: parent
          spacing: 7
          Text {
            text: modelData.words
            color: quiet ? bar.cream : "#1a0f05"
            font.pixelSize: 13
            font.bold: true
            font.letterSpacing: 1
          }
          Repeater {
            model: flag.pips < 0 ? 0 : 2
            delegate: Rectangle {
              anchors.verticalCenter: parent.verticalCenter
              width: 9
              height: 9
              radius: 5
              color: index < flag.pips
                ? (flag.alarm ? "#1a0f05" : bar.amber)
                : Qt.rgba(1, 1, 1, 0.16)
            }
          }
        }
      }
    }
  }
}
