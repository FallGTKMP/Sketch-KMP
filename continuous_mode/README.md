# Continuous Sketch (continuous_mode/)

The same sketch as Discrete (every tool: drawing, Modify, Pattern, constraints, dimensions, dynamism),
but **Finish** always makes a **Blender curve object** (Bezier), in Object Mode and in Edit Mode.
No faces, no areas, no Face Cut, no Boolean modes.

| Folder | What it does | Needs Blender |
|---|---|---|
| `geometry/bezier.py` | Each shape as cubic Bezier pieces: lines exact, arcs/circles/ellipses in pieces of 90 degrees max, splines exact (each spline curve is a cubic) | no |
| `geometry/chains.py` | Joins shapes that touch end to end into one continuous curve (a rectangle = one closed curve) | no |
| `output/curve_object.py` | Creates the curve object (`Curve Sketch.000`, `.001`...) and rebuilds it after Edit Sketch | yes |
| `finish/finish_flow.py` | Finish: rebuild when editing, otherwise leave Edit Mode if needed and create the curve | yes |

The sketch math is stored inside the curve object, so **Edit Sketch** reopens it and Finish updates the same curve.
