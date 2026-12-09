# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Constantes: nombres, listas de herramientas, restricciones y valores fijos. Aquí se cambian textos y atajos por defecto."""

from __future__ import annotations


PROP = "sketch_kmp"            # WindowManager: ajustes de sesión
OBJ_PROP = "architect_sketch"      # Objeto: JSON del sketch (matemática original)
ROLE_PROP = "architect_role"       # Objeto: SKETCH (aristas) o FACE (cara + sketch)
KEYMAP_NAME = "Sketch KMP"
KEY_OP = "architect.dim_field"     # Operador "falso" que solo existe para que la tecla sea reasignable
DEFAULT_DIM_KEY = 'TAB'
CMD_OP = "architect.command"      # Operador "falso" de los comandos con tecla reasignable

INFER_PX = 9            # a esta distancia (px) el cursor se pega a la horizontal/vertical
SNAP_PX = 14            # radio de imán, en píxeles
LONG_PRESS = 0.35       # segundos para desplegar las subherramientas (y para que una tecla mantenida abra su anillo)
RING_ON_HOLD = True     # mantener la tecla de una herramienta con variantes abre el anillo para elegir la variante
PIE_DEAD = 70           # zona muerta del centro del menú radial (px)
PIE_RADIUS = 118        # radio del anillo del menú radial (px)

# Fila superior de la cinta: herramientas de dibujo. Line, Circle, Arc, Rectangle y Slot tienen subherramientas.
RIBBON_TOP = (("LINE", "Line"), ("RECTANGLE", "Rectangle"), ("CIRCLE", "Circle"), ("ARC", "Arc"),
              ("SLOT", "Slot"), ("POLYGON", "Polygon"), ("SPLINE", "Spline"), ("POINT", "Point"))

SUBTOOLS = {
    "LINE": (("LINE", "Line", "Two points"),
             ("LINE_MID", "Midpoint Line", "From the midpoint"),
             ("LINE_TANGENT", "Tangent Line", "Tangent to circles / arcs")),
    "CIRCLE": (("CIRCLE_CENTER", "Circle", "Center point"),
               ("CIRCLE_2PT", "Circle", "Two points (diameter)"),
               ("CIRCLE_3PT", "Circle", "Three points"),
               ("ELLIPSE", "Ellipse", "Center, end of the first axis, then the other radius")),
    "SPLINE": (("SPLINE_FIT", "Fit Point Spline", "The curve passes through every point you click"),
               ("SPLINE_CP", "Control Point Spline", "Click control points; the curve is pulled toward them")),
    "POLYGON": (("POLYGON_INS", "Inscribed Polygon", "Center, then a corner (the circle passes through the corners)"),
                ("POLYGON_CIR", "Circumscribed Polygon", "Center, then the middle of a side (the circle touches the sides)"),
                ("POLYGON_SIDE", "Polygon by Side", "Two points = one side")),
    "RECTANGULAR": (("RPAT_QUAD", "Quadrant Array", "X and Y, each one toward + or - from the original"),
                    ("RPAT_CENTER", "Centered Array", "The original in the middle, copies on both sides in X and Y"),
                    ("RPAT_POINTS", "Points Array", "Between two points: along the segment or filling a polygon"),
                    ("RPAT_PATH", "Path Array", "Along several lines / arcs / circles / splines, turning with the path"),
                    ("RPAT_FILL", "Fill Array", "Fills a closed area with a grid of copies")),
    "CIRCULAR": (("CPAT_POINT", "Point Center Array", "Around a center point you click"),
                 ("CPAT_OBJECT", "Object Center Array", "The object itself is the center: copies in a ring around it"),
                 ("CPAT_CIRCLE", "Circle Array", "On a circle you pick"),
                 ("CPAT_ELLIPSE", "Ellipse Array", "On an ellipse you pick"),
                 ("CPAT_ARC", "Arc Array", "On an arc you pick, ends included"),
                 ("CPAT_SPLINE", "Spline Array", "On a spline you pick (Fit or Control Point), ends included")),
    "FILLET": (("FILLET", "Fillet", "Round a corner with an arc"),
               ("CHAMFER", "Chamfer", "Cut a corner with a straight line")),
    "UNFILLET": (("UNFILLET", "Unfillet", "Remove a fillet"),
                 ("UNCHAMFER", "Unchamfer", "Remove a chamfer")),
    "ARC": (("ARC_3PT", "Arc", "Three point: start, end, then bulge"),
            ("ARC_CENTER", "Arc", "Center point: center, start, sweep"),
            ("ARC_TANGENT", "Tangent Arc", "Click a line/arc end, then the object it ends tangent to"),
            ("ARC_DYNAMIC", "Dynamic Arc", "Starts tangent at a line/arc end and follows the cursor")),
    "SLOT": (("SLOT_C2C", "Center to Center Slot", "Two end centers, then width"),
             ("SLOT_OVERALL", "Overall Slot", "Overall length, then width"),
             ("SLOT_CENTER", "Center Point Slot", "Center, end center, then width"),
             ("SLOT_ARC3", "Three Point Arc Slot", "Start, end, arc point, then width"),
             ("SLOT_ARC_CENTER", "Center Point Arc Slot", "Arc center, start, sweep, then width")),
    "TRIM": (("TRIM_CUT", "Trim", "Cut away the piece (click it, or drag across several)"),
             ("TRIM_CN", "Trim Construction", "Turn the piece into construction instead of deleting it")),
    "DIMENSION": (("DIM_SMART", "Smart Dimension", "The type comes from what you click"),
                  ("DIM_HORIZONTAL", "Horizontal Dimension", "Horizontal distance (two points or a line)"),
                  ("DIM_VERTICAL", "Vertical Dimension", "Vertical distance (two points or a line)"),
                  ("DIM_ALIGNED", "Aligned Dimension", "True distance / length of a line"),
                  ("DIM_ANGLE", "Angle Dimension", "Between two lines, or the angle of an arc"),
                  ("DIM_RADIUS", "Radius Dimension", "Circle, arc, ellipse or spline"),
                  ("DIM_DIAMETER", "Diameter Dimension", "Circle, arc, ellipse or spline"),
                  ("DIM_ARCLEN", "Arc Length", "Length along an arc or spline")),
    "RECTANGLE": (("RECT_2PT", "Rectangle", "Two point"),
                  ("RECT_CENTER", "Rectangle", "Center point"),
                  ("RECT_3PT", "Rectangle", "Three point"),
                  ("RECT_3PT_CENTER", "Rectangle", "Three point center")),
}
DEFAULT_SUB = {k: v[0][0] for k, v in SUBTOOLS.items()}

# Restricciones: id, texto, qué hay que elegir (en orden), marca dibujada en el viewport.
CONSTRAINTS = (
    ("COINCIDENT", "Coincident", ({"point"}, {"point"}), "o"),
    ("TANGENT", "Tangent", ({"line", "circle", "ellipse", "spline"}, {"line", "circle", "ellipse", "spline"}), "T"),
    ("CONCENTRIC", "Concentric", ({"circle", "ellipse"}, {"circle", "ellipse"}), "(o)"),
    ("FIX", "Lock", ({"point", "line", "circle", "ellipse", "spline"},), "L"),
    ("PARALLEL", "Parallel", ({"line"}, {"line"}), "//"),
    ("PERPENDICULAR", "Perpendicular", ({"line"}, {"line"}), "_|"),
    ("HORIZONTAL", "Horizontal", ({"line", "ellipse", "point"},), "H"),
    ("VERTICAL", "Vertical", ({"line", "ellipse", "point"},), "V"),
    ("COLLINEAR", "Collinear", ({"line"}, {"line"}), "CL"),
    ("EQUAL", "Equal", ({"line", "circle", "ellipse"}, {"line", "circle", "ellipse"}), "="),
    ("MIDPOINT", "Midpoint", ({"point"}, {"line"}), "M"),
    ("ONCIRCLE", "Point on circle", ({"point"}, {"circle", "ellipse"}), "O"),
    ("ONLINE", "Point on line / spline", ({"point"}, {"line", "spline"}), "-o-"),
    ("FILLET_C", "Fillet", ({"circle"}, {"circle"}), "F"),
    ("POLYGON_C", "Regular Polygon", ({"line"},), "P"),
)
CONS_INFO = {c[0]: c for c in CONSTRAINTS}
# Herramientas cuyo primer tramo (clic 1 -> clic 2) siente la 'tensión' horizontal/vertical y la guarda como restricción.
AXIS_TOOLS = ("ELLIPSE", "RECT_3PT", "RECT_3PT_CENTER", "SLOT_C2C", "SLOT_CENTER", "SLOT_OVERALL")
# Restricciones especiales que solo se ven con 'Select Special Constraints' (y se pueden borrar desde ahí).
SPECIAL_KINDS = ("MIRROR_C", "CLONE_C", "RECT_C")
DIM_KINDS = ("DISTANCE", "DISTX", "DISTY", "LENGTH", "RADIUS", "DIAMETER", "ANGLE", "FILLET_C", "CHAMFER_C", "ELLIPSE_A", "ELLIPSE_B", "SPLINE_LEN",
             "ARC_LEN", "ARC_ANGLE", "OFFSET_C", "LINE_DIST")
ANGLE_KINDS = ("ANGLE", "ARC_ANGLE")                # cotas que se escriben en grados
DIM_LABEL = {"LENGTH": "Length", "RADIUS": "Radius", "DIAMETER": "Diameter", "DISTANCE": "Distance", "FILLET_C": "Fillet radius",
             "CHAMFER_C": "Chamfer", "DISTX": "Horizontal", "DISTY": "Vertical", "ANGLE": "Angle", "ELLIPSE_A": "Ellipse axis A",
             "ELLIPSE_B": "Ellipse axis B", "SPLINE_LEN": "Spline length", "ARC_LEN": "Arc length", "ARC_ANGLE": "Arc angle",
             "OFFSET_C": "Offset distance", "LINE_DIST": "Distance between lines"}

# Segunda fila de la cinta: (título del grupo, [(id, texto)]). Los ids de CONSTRAINTS se completan en layout.
SIDE_GROUPS = (                                    # barra vertical a la izquierda
    ("MODIFY", (("TRIM", "Trim"), ("MOVE", "Move"), ("ROTATE", "Rotate"), ("SCALE", "Scale"), ("FILLET", "Fillet"), ("UNFILLET", "Unfillet"), ("OFFSET", "Offset"), ("CONSTRUCTION", "Construction"))),
    ("PATTERN", (("MIRROR", "Mirror"), ("MIRROR_SYNC", "Synchronization"), ("RECTANGULAR", "Rect. Pattern"), ("CIRCULAR", "Circ. Pattern"), ("EDIT_ARRAY", "Edit Array"))),
)
RIBBON_GROUPS = (
    ("CONSTRAINTS", tuple((c[0], c[1]) for c in CONSTRAINTS)),
    ("INSPECT", (("DIMENSION", "Sketch Dimension"),)),
    ("REFERENCE", (("PROJECT", "Project"),)),
    ("SELECT", (("SELECT", "Select"), ("SELECT_CONS", "Select Constraints"), ("SELECT_DIMS", "Select Dimensions"), ("SELECT_SPEC", "Select Special Constraints"))),
)                                  # Finish Sketch ya no está en la cinta: solo en el menú radial (clic derecho)
ACTIONS = {"CONSTRUCTION"}
IMPLEMENTED = {"LINE", "RECTANGLE", "CIRCLE", "ARC", "SLOT", "POLYGON", "SPLINE", "POINT", "TRIM", "MOVE", "ROTATE", "SCALE", "DIMENSION",
               "SELECT", "SELECT_CONS", "SELECT_DIMS", "SELECT_SPEC", "PROJECT", "CONSTRUCTION", "MIRROR_SYNC", "RECTANGULAR", "CIRCULAR", "EDIT_ARRAY", "FILLET", "UNFILLET", "OFFSET", "MIRROR", "FINISH"} | {c[0] for c in CONSTRAINTS}

# Anillo de planos (aparece al empezar un sketch desde Ctrl+Y): (eje de architect.set_plane, nombre, descripción).
PLANE_RING = (("XY", "Plane XY", "Flat, on the ground"), ("XZ", "Plane XZ", "Standing, facing front"),
              ("YZ", "Plane YZ", "Standing, facing side"), ("VIEW", "View", "Facing the screen"),
              ("FACE", "Pick Face", "Click a face of a model"), ("EDGE", "Pick Edge", "Click edges: the plane leans on them"),
              ("VERT", "Pick Vertex", "Click a vertex: plane between its faces"),
              ("EDGE_R", "Pick Edge Rigid", "Edge, fixed at 45 degrees"), ("VERT_R", "Pick Vertex Rigid", "Vertex, fixed at 45 degrees"),
              ("MULTI_U", "Unfold", "Curved faces, unrolled flat"), ("MULTI_P", "Project", "Curved faces, projected flat"))

# Menú radial (clic derecho): un anillo. Sentido horario desde arriba. Solo lo que no tiene ya un comando o atajo:
# terminar el sketch, el modo del sketch, la cota y las restricciones clásicas (Line, Rectangle, Select, Undo, Delete... se usan
# desde la cinta y con el teclado).
PIE = (("FINISH", "Finish Sketch"), ("SKETCH_MODE", "Sketch Mode"), ("DIMENSION", "Sketch Dimension"),
       ("COINCIDENT", "Coincident"), ("HORIZONTAL", "Horizontal"), ("VERTICAL", "Vertical"), ("PARALLEL", "Parallel"),
       ("PERPENDICULAR", "Perpendicular"), ("COLLINEAR", "Collinear"), ("TANGENT", "Tangent"), ("EQUAL", "Equal"), ("CONCENTRIC", "Concentric"),
       ("MIDPOINT", "Midpoint"), ("FIX", "Lock"),
       ("SEARCH", "Search Tool"), ("SELECT_MENU", "Select"), ("THEMES", "Themes"))
PIE_DESC = {
    "FINISH": "Close the sketch and choose how it leaves", "SKETCH_MODE": "Discrete or continuous sketch",
    "DIMENSION": "Give a length, radius or angle", "COINCIDENT": "Join two points", "HORIZONTAL": "Make a line horizontal (or line up two points)",
    "VERTICAL": "Make a line vertical (or line up two points)", "PARALLEL": "Two lines in the same direction", "PERPENDICULAR": "Two lines at 90\u00b0", "COLLINEAR": "Two lines on the same line",
    "TANGENT": "Smooth contact between curves", "EQUAL": "Same length or radius", "CONCENTRIC": "Share the same center",
    "MIDPOINT": "Point at the middle of a line", "FIX": "Lock a shape in place",
    "SEARCH": "Type to find any tool", "SELECT_MENU": "Pick the kind of selection", "THEMES": "Change the colors"}
PIE_SELECT = (("SELECT", "Select"), ("SELECT_CONS", "Select Constraints"), ("SELECT_DIMS", "Select Dimensions"), ("SELECT_SPEC", "Select Special"))
PIE_SELECT_DESC = {"SELECT": "Shapes and points", "SELECT_CONS": "Normal constraints only", "SELECT_DIMS": "Dimensions only", "SELECT_SPEC": "Mirror, array, fillet and rectangle marks"}
PIE_INNER = 86          # radio interior del anillo (px)
PIE_OUTER = 158         # radio exterior del anillo (px)

FIELD_LABEL = {"length": "Length", "angle": "Angle", "radius": "Radius",
               "width": "Width", "distance": "Distance", "height": "Height", "value": "Value", "segments": "Segments", "sweep": "Angle", "sides": "Sides", "dx": "X", "dy": "Y", "factor": "Scale"}

# Texto corto bajo los íconos de la segunda fila de la cinta.
SHORT = {"TRIM": "Trim", "MOVE": "Move", "ROTATE": "Rotate", "SCALE": "Scale", "FILLET": "Fillet", "UNFILLET": "Unfillet", "CHAMFER": "Chamfer", "UNCHAMFER": "Unchamfer", "OFFSET": "Offset", "MIRROR": "Mirror", "MIRROR_SYNC": "Sync",
         "RECTANGULAR": "Rect.", "CIRCULAR": "Circ.", "EDIT_ARRAY": "Edit", "DIMENSION": "Dim.", "SELECT": "Select", "SELECT_CONS": "Cons.", "SELECT_DIMS": "Dims.", "SELECT_SPEC": "Spec.", "PROJECT": "Project", "CONSTRUCTION": "Constr."}


NO_TOOL_PREVIEW = ('PROJECT', 'MIRROR_SYNC', 'FILLET', 'UNFILLET', 'MIRROR', 'SELECT', 'SELECT_CONS', 'SELECT_DIMS', 'SELECT_SPEC', 'CONSTRAIN', 'DIMENSION', 'TRIM', 'RECTANGULAR', 'CIRCULAR', 'EDIT_ARRAY')
