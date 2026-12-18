#include "pc/ui.hpp"
#include <algorithm>
#include <cctype>
#include <cmath>
namespace pc {
namespace {
struct Tool { const char *label, *command; int fields; const char *prompts[6]; bool background; };
const Tool common[] = {
    {"FUNCTIONS / SYMBOLS", "functions",0,{},false},
    {"VARIABLES / STORE / RECALL", "variables",0,{},false},
    {"UNDO", "edit undo",0,{},false}, {"REDO", "edit redo",0,{},false},
    {"LEAVE NESTED GROUP", "edit out",0,{},false},
    {"SAVE SESSION", "save session",0,{},false},
    {"PRIME FACTORIZATION", "factor current",0,{},false},
    {"UNIT CONVERTER", "unit converter",0,{},false},
    {"VECTOR CALCULATOR", "vector",0,{},false},
    {"RESULT FORMAT MENU", "format menu",0,{},false},
    {"KEY HELP / SHORTCUTS", "help",0,{},false},
    {"GET STARTED / WIZARD", "wizard",0,{},false},
};
const Tool graph[] = {
    {"TRACE (LEFT/RIGHT MOVES)", "trace",1,{"X COORDINATE"},false},
    {"TABLE", "table",3,{"START X","STEP","ROWS (1..12)"},false},
    {"SET AXIS RANGES", "viewport",4,{"X MIN","X MAX","Y MIN","Y MAX"},false},
    {"RESET VIEW", "viewport reset",0,{},false},
    {"GRID ON", "grid on",0,{},false}, {"GRID OFF", "grid off",0,{},false},
    {"PAN MODE", "pan mode",0,{},false},
    {"SAVE SESSION", "save session",0,{},false},
    {"SLOT TYPE NEXT (Y/r/X/PARAM/INEQ)", "graph type next",0,{},false},
    {"SET SLOT TYPE (0..11)", "graph type",1,{"TYPE INDEX 0..11"},false},
    {"LINEAR EQ TEMPLATE ax+by+c=0", "graph template linear",3,{"A","B (NONZERO)","C"},false},
    {"POINT-SLOPE TEMPLATE y-y1=m(x-x1)", "graph template point",3,{"X1","Y1","SLOPE M"},false},
    {"SPLIT TABLE WITH GRAPH ON", "graph split on",0,{},false},
    {"SPLIT TABLE WITH GRAPH OFF", "graph split off",0,{},false},
    {"INEQUALITY FILL: UNION", "graph ineq union",0,{},false},
    {"INEQUALITY FILL: INTERSECTION", "graph ineq intersection",0,{},false},
    {"GRAPH SOLVE: ROOT", "graph solve root",0,{},true},
    {"GRAPH SOLVE: MAXIMUM", "graph solve max",0,{},true},
    {"GRAPH SOLVE: MINIMUM", "graph solve min",0,{},true},
    {"GRAPH SOLVE: INTERSECTION", "graph solve intersect",0,{},true},
    {"GRAPH SOLVE: INTEGRAL", "graph solve integral",2,{"LOWER X","UPPER X"},true},
    {"GRAPH SOLVE: Y-INTERCEPT", "graph solve yint",0,{},true},
    {"GRAPH SOLVE: X FOR GIVEN Y", "graph solve xcal",1,{"Y VALUE"},true},
    {"MODIFY COEFFICIENT (A..Z = VALUE)", "graph modify",2,{"ALPHA VARIABLE (A..Z)","VALUE"},false},
    {"SKETCH: CLEAR", "graph sketch clear",0,{},false},
    {"SKETCH: TANGENT AT X", "graph sketch tangent",2,{"X","FUNCTION SLOT 1..20"},false},
    {"SKETCH: POINT", "graph sketch point",2,{"X","Y"},false},
    {"SKETCH: LINE", "graph sketch line",4,{"X1","Y1","X2","Y2"},false},
    {"SKETCH: CIRCLE", "graph sketch circle",3,{"CENTER X","CENTER Y","RADIUS"},false},
    {"SKETCH: VERTICAL LINE", "graph sketch vline",1,{"X"},false},
    {"SKETCH: HORIZONTAL LINE", "graph sketch hline",1,{"Y"},false},
    {"SKETCH: TEXT", "graph sketch text",3,{"X","Y","TEXT TO DRAW"},false},
    {"TABLE: STORE COLUMN IN LIST", "table store",2,{"FUNCTION SLOT 1..20","DESTINATION LIST 2..6"},false},
    {"PARAMETER SWEEP FROM LIST (SLOT VAR LIST)", "graph plist",3,{"SLOT 1..20","VAR A..Z","LIST 1..26"},false},
    {"SET GRAPH LINE STYLE (SLOT 0..3)", "graph style",2,{"SLOT 1..20","0 SOLID/1 DASH/2 DOT/3 THICK"},false},
    {"SET GRAPH COLOR (SLOT 0..7/NAME)", "graph color",2,{"SLOT 1..20","BLUE/RED/GREEN/MAGENTA/ORANGE/CYAN/YELLOW/GRAY"},false},
    {"GRAPH-LINK ON", "graph link on",0,{},false},
    {"GRAPH-LINK OFF", "graph link off",0,{},false},
    {"SWITCH ACTIVE WINDOW (GRAPH/TABLE)", "graph active",1,{"GRAPH OR TABLE"},false},
    {"BUILT-IN: y=Ax+B (SLOT A B)", "graph preset line",3,{"SLOT 1..20","A","B"},false},
    {"BUILT-IN: y=Ax^2+Bx+C", "graph preset quadratic",4,{"SLOT 1..20","A","B","C"},false},
    {"BUILT-IN: y=A(x-B)^2+C", "graph preset vertex",4,{"SLOT 1..20","A","B","C"},false},
    {"BUILT-IN: y=Ax^3+Bx^2+Cx+D", "graph preset cubic",5,{"SLOT 1..20","A","B","C","D"},false},
    {"BUILT-IN: y=Asin(Bx+C)", "graph preset sin",4,{"SLOT 1..20","A","B","C"},false},
    {"BUILT-IN: y=Acos(Bx+C)", "graph preset cos",4,{"SLOT 1..20","A","B","C"},false},
    {"BUILT-IN: y=Atan(Bx+C)", "graph preset tan",4,{"SLOT 1..20","A","B","C"},false},
    {"TABLE ROW ADD (X)", "table row add",1,{"X VALUE"},false},
    {"TABLE ROW INSERT (ROW X)", "table row insert",2,{"ROW 1..N+1","X VALUE"},false},
    {"TABLE ROW DELETE (ROW)", "table row delete",1,{"ROW 1..N"},false},
    {"TABLE ROW EDIT X (ROW X)", "table row edit",2,{"ROW 1..N","NEW X"},false},
    {"TABLE DELETE ALL ROWS", "table delete",0,{},false},
};
const Tool equations[] = {
    {"SIMPLIFY ENTRY", "simplify",1,{"EXPRESSION"},true},
    {"DIFFERENTIATE ENTRY", "diff",1,{"EXPRESSION"},true},
    {"SYMBOLIC INTEGRAL", "integrate",1,{"EXPRESSION"},true},
    {"BRACKETED ROOT", "root",3,{"LOWER X","UPPER X","EXPRESSION"},true},
    {"DEFINITE INTEGRAL", "integral",3,{"LOWER X","UPPER X","EXPRESSION"},true},
    {"NUMERICAL DERIVATIVE", "derivative",2,{"X","EXPRESSION"},true},
    {"UNIMODAL MINIMUM", "minimum",3,{"LOWER X","UPPER X","EXPRESSION"},true},
    {"UNIMODAL MAXIMUM", "maximum",3,{"LOWER X","UPPER X","EXPRESSION"},true},
    {"LINEAR / QUADRATIC", "quadratic",3,{"A (0 FOR LINEAR)","B","C"},true},
    {"NEXT EQUATION ROOT", "solution next",0,{},false},
    {"STORE SELECTED REAL ROOT", "solution store",1,{"ALPHA VARIABLE (A..Z)"},false},
    {"SOLVE 2x2 SYSTEM (aX+bY=c; dX+eY=f)", "simul2",6,{"a","b","c","d","e","f"},true},
    {"POLYNOMIAL ROOTS ax^3+bx^2+cx+d", "poly3",4,{"a (x^3)","b (x^2)","c (x)","d (const)"},true},
    {"SOLVER VARIABLE (A..Z)", "eq var",1,{"A..Z"},false},
    {"AUTO-DETECT SOLVER VARIABLE", "eq var auto",0,{},false},
    {"SOLVER BOUNDS (LO HI)", "eq bounds",2,{"LOWER","UPPER"},false},
    {"SOLVER INITIAL GUESS", "eq guess",1,{"GUESS"},false},
};
const Tool matrices[] = {
    {"NEW MATRIX", "matrix new",2,{"ROWS (1..8)","COLUMNS (1..8)"},false},
    {"INVERSE", "matrix inverse",0,{},true},
    {"TRANSPOSE", "matrix transpose",0,{},true},
    {"DETERMINANT", "matrix determinant",0,{},true},
    {"SAVE CURRENT AS OPERAND B", "matrix save operand",0,{},false},
    {"LOAD OPERAND B", "matrix load operand",0,{},false},
    {"CURRENT + B", "matrix add",0,{},true},
    {"CURRENT - B", "matrix subtract",0,{},true},
    {"CURRENT * B", "matrix multiply",0,{},true},
    {"SOLVE CURRENT * X = B", "matrix solve",0,{},true},
};
const Tool stats[] = {
    {"SUMMARISE", "stats",0,{},true},
    {"EDIT SAMPLE", "data set",2,{"SAMPLE INDEX (1 BASED)","NEW VALUE"},false},
    {"DELETE SAMPLE", "data delete",1,{"SAMPLE INDEX (1 BASED)"},false},
    {"CLEAR DATA (CONFIRM =)", "data clear confirm",1,{"TYPE 1 TO CONFIRM"},false},
    {"Z-TEST (TWO-TAILED, MU0)", "ztest",1,{"HYPOTHESIZED MEAN MU0"},true},
    {"t-TEST (TWO-TAILED, MU0)", "ttest",1,{"HYPOTHESIZED MEAN MU0"},true},
    {"CONFIDENCE INTERVAL Z %", "cint",1,{"CONFIDENCE LEVEL (e.g. 95)"},true},
    {"2-VARIABLE REGRESSION (LIST1/LIST2)", "stats 2var 0",0,{},true},
    {"2-SAMPLE Z-TEST (LIST1/LIST2)", "ztest2",0,{},true},
    {"2-SAMPLE t-TEST POOLED (LIST1/LIST2)", "ttest2",0,{},true},
    {"2-PROPORTION Z-TEST", "zprop",4,{"X1","N1","X2","N2"},true},
    {"2-SAMPLE F-TEST (LIST1/LIST2)", "ftest",0,{},true},
    {"CHI-SQUARE GOF (L1 OBS / L2 EXP)", "chigof",0,{},true},
    {"ONE-WAY ANOVA (LISTS 1..K)", "anova1",1,{"NUMBER OF LISTS (2..6)"},true},
    {"t CONFIDENCE INTERVAL %", "tint",1,{"CONFIDENCE LEVEL (e.g. 95)"},true},
    {"LINEAR REGRESSION t (LIST1/LIST2)", "linttest",0,{},true},
    {"LIST FILE (1..6)", "stats file",1,{"LIST FILE 1..6"},false},
    {"SET LIST SUB-NAME", "stats subname",2,{"LIST NUMBER 1..26","SUB-NAME TEXT"},false},
    {"STATISTICS GRAPH TYPE (0..8)", "stats graph",1,{"GRAPH TYPE INDEX 0..8"},true},
    {"2-VAR REGRESSION MODEL (0..10)", "stats 2var",1,{"MODEL INDEX 0..10"},true},
    {"SAVE REGRESSION AS FUNCTION (1..4)", "stats savefunc",1,{"FUNCTION SLOT 1..4"},false},
    {"SAVE RESIDUALS IN LIST (2..26)", "stats residual",1,{"DESTINATION LIST 2..26"},false},
    {"TWO-WAY ANOVA (LIST1, A B N)", "anova2",3,{"FACTOR A LEVELS","FACTOR B LEVELS","REPLICATES"},true},
    {"SELECT GRAPH SETUP (1..3)", "stats gsetup",1,{"NUMBER 1..3"},false},
    {"SET GRAPH SETUP TYPE (0..8)", "stats gsetup",2,{"NUMBER 1..3","NUMBER 0..8 OR 9 KEEP"},true},
    {"SORT LIST (1..26 ASC/DESC)", "list sort",2,{"LIST NUMBER 1..26","TEXT: ORDER ASC OR DESC"},false},
    {"SET LIST COLOR", "stats color",2,{"LIST NUMBER 1..26","TEXT: COLOR NAME OR 0..9"},false},
    {"SELECT ACTIVE LIST (1..26)", "list select",1,{"LIST NUMBER 1..26"},false},
    {"FILL LIST WITH SEQUENCE (1..999)", "list seq",4,{"LIST NUMBER 1..26","COUNT 1..999","START","STEP"},false},
    {"SCROLL LIST TO ROW (1..999)", "stats row",1,{"FIRST ROW 1..999"},false},
    {"COPY/TRANSFER LIST (SRC DST)", "list copy",2,{"SOURCE LIST 1..26","DEST LIST 1..26"},false},
    {"MOVE LIST (SRC DST)", "list move",2,{"SOURCE LIST 1..26","DEST LIST 1..26"},false},
    {"SWAP LISTS (A B)", "list swap",2,{"LIST A 1..26","LIST B 1..26"},false},
    {"SET X LIST (1..26)", "stats xlist",1,{"LIST NUMBER 1..26"},false},
    {"SET Y LIST (1..26)", "stats ylist",1,{"LIST NUMBER 1..26"},false},
};
const Tool vector_tools[] = {
    {"DOT PRODUCT  A . B", "vector dot",0,{},false},
    {"CROSS PRODUCT  A x B", "vector cross",0,{},false},
    {"NORM  |A| / |B|", "vector norm",0,{},false},
    {"ANGLE BETWEEN A AND B", "vector angle",0,{},false},
};
const Tool spreadsheet_tools[] = {
    {"FORMAT CELL / RANGE (COLOR PICKER)", "sheet format menu",0,{},false},
    {"CSV EXPORT TO BUFFER", "sheet csv export",0,{},false},
    {"CSV SAVE AS (NAME)", "sheet csv save",1,{"FILE NAME (e.g. DATA.CSV)"},false},
    {"CSV LOAD FROM STORAGE", "sheet csv load",1,{"FILE NAME (e.g. DATA.CSV)"},false},
    {"COPY CELL / SELECTION", "sheet copy",0,{},false},
    {"CUT CELL / SELECTION", "sheet cut",0,{},false},
    {"SET SELECTION RANGE", "sheet range",1,{"RANGE (A1:B3 OR Z999)"},false},
    {"PASTE BLOCK AT CURRENT CELL", "sheet paste",0,{},false},
    {"CYCLE CELL FILL COLOR", "sheet format next",0,{},false},
    {"CYCLE CELL ALIGNMENT", "sheet format align",0,{},false},
    {"CYCLE NUMBER FORMAT", "sheet format number",0,{},false},
    {"FILL RANGE VALUE/FORMULA", "sheet fill",2,{"RANGE (A1:B3)","VALUE OR FORMULA"},false},
    {"SEQUENCE FILL RANGE", "sheet sequence",3,{"RANGE (A1:A5)","START","STEP"},false},
    {"SAVE SHEET AS (NAME)", "sheet saveas",1,{"FILE NAME (e.g. WORK.SHEET)"},false},
    {"OPEN SHEET FROM STORAGE", "sheet open",1,{"FILE NAME (e.g. WORK.SHEET)"},false},
    {"RECALCULATE SHEET", "sheet recalc",0,{},false},
    {"INSERT ROW ABOVE", "sheet insertrow",1,{"ROW NUMBER 1..999"},false},
    {"DELETE ROW", "sheet deleterow",1,{"ROW NUMBER 1..999"},false},
    {"INSERT COLUMN LEFT", "sheet insertcol",1,{"TEXT: COLUMN A..Z OR 1..26"},false},
    {"DELETE COLUMN", "sheet deletecol",1,{"TEXT: COLUMN A..Z OR 1..26"},false},
    {"SORT RANGE (ASC/DESC)", "sheet sort",2,{"RANGE (A1:A5)","TEXT: ORDER ASC OR DESC"},false},
    {"TOGGLE FORMULA/VALUE VIEW", "sheet show toggle",0,{},false},
    {"STORE CELL IN VARIABLE", "sheet store",2,{"CELL (A1)","ALPHA VARIABLE (A..Z)"},false},
    {"RECALL VARIABLE INTO CELL", "sheet recall",2,{"ALPHA VARIABLE (A..Z)","CELL (A1)"},false},
    {"GRAB CELL REFERENCE", "sheet grab",1,{"CELL (A1)"},false},
    {"RESET CELL/SELECTION FORMAT", "sheet format reset",0,{},false},
    {"TOGGLE AUTO RECALCULATION", "sheet autorecalc toggle",0,{},false},
    {"TOGGLE CURSOR MOVE AFTER EDIT", "sheet cursormove toggle",0,{},false},
};
const Tool conic_tools[] = {
    {"GRAPH SOLVE (FOCUS/VERTEX/RADIUS...)", "conic solve",0,{},false},
    {"RESET VIEW WINDOW", "viewport reset",0,{},false},
};
const Tool distribution_tools[] = {
    {"COMPUTE PDF/PMF + CDF", "dist compute",0,{},false},
    {"STORE PROBABILITIES IN LIST", "dist store",4,{"LIST 1..26","START X","STEP","COUNT 1..200"},false},
};
const Tool recursion_tools[] = {
    {"SHOW SEQUENCE GRAPH", "rec graph",0,{},false},
    {"GRAPH MODE: POINTS", "rec mode points",0,{},false},
    {"GRAPH MODE: JOINED", "rec mode joined",0,{},false},
    {"GRAPH MODE: WEB / PHASE", "rec mode web",0,{},false},
    {"SUM DISPLAY ON", "rec sum on",0,{},false},
    {"SUM DISPLAY OFF", "rec sum off",0,{},false},
};
const Tool python_tools[] = {
    {"RUN SCRIPT", "python run",0,{},false},
    {"NEW SCRIPT", "python new",0,{},false},
    {"SAVE AS (NAME)", "python save",1,{"FILE NAME (e.g. MODULE.PY)"},false},
    {"OPEN FROM STORAGE", "python open",1,{"FILE NAME (e.g. MODULE.PY)"},false},
    {"DELETE STORED FILE", "python delete",1,{"FILE NAME (e.g. MODULE.PY)"},false},
    {"IMPORT CALC VARIABLE A", "python var get",1,{"ALPHA VARIABLE (A..Z)"},false},
    {"RESET DEMO SCRIPT", "python reset",0,{},false},
};
const Tool geometry_tools[] = {
    {"ADD POINT", "geom point",2,{"X","Y"},false},
    {"ADD SEGMENT", "geom segment",4,{"X1","Y1","X2","Y2"},false},
    {"ADD LINE", "geom line",4,{"X1","Y1","X2","Y2"},false},
    {"ADD RAY", "geom ray",4,{"X1","Y1","X2","Y2"},false},
    {"ADD VECTOR", "geom vector",4,{"X1","Y1","X2","Y2"},false},
    {"ADD CIRCLE (CX CY R)", "geom circle",3,{"CENTER X","CENTER Y","RADIUS"},false},
    {"ADD REGULAR POLYGON", "geom regularpolygon",4,{"CENTER X","CENTER Y","RADIUS","SIDES (3..12)"},false},
    {"CONSTRUCT MIDPOINT", "geom midpoint",0,{},false},
    {"CONSTRUCT PERP BISECTOR", "geom perpbisector",0,{},false},
    {"CONSTRUCT PARALLEL AT POINT", "geom parallel",2,{"POINT X","POINT Y"},false},
    {"CONSTRUCT PERPENDICULAR AT POINT", "geom perpendicular",2,{"POINT X","POINT Y"},false},
    {"CONSTRUCT INTERSECTION", "geom intersection",2,{"OBJECT A #","OBJECT B #"},false},
    {"TRANSLATE SELECTED", "geom translate",2,{"DX","DY"},false},
    {"REFLECT SELECTED (X/Y/O)", "geom reflect",1,{"ALPHA VARIABLE: AXIS X/Y/O"},false},
    {"ROTATE SELECTED (DEG CX CY)", "geom rotate",3,{"DEGREES","CENTER X","CENTER Y"},false},
    {"DILATE SELECTED (K CX CY)", "geom dilate",3,{"FACTOR","CENTER X","CENTER Y"},false},
    {"DELETE SELECTED OBJECT", "geom delete",0,{},false},
    {"CLEAR CANVAS", "geom clear",0,{},false},
    {"RESET TEMPLATE", "geom reset",0,{},false},
    {"MEASURE SELECTED", "geom measure",0,{},false},
    {"GEOMETRY KEY HELP", "geom key help",0,{},false},
    {"MOVE POINTER (X Y)", "geom cursor",2,{"X","Y"},false},
    {"POINTER CLICK (SELECT / ADD POINT)", "geom click",0,{},false},
    {"MOVE SELECTED VERTEX (N X Y)", "geom movevertex",3,{"VERTEX 1..8","X","Y"},false},
    {"SET LABEL", "geom label",1,{"TEXT: LABEL (MAX 16)"},false},
    {"HIDE SELECTED", "geom hide",0,{},false},
    {"SHOW SELECTED", "geom show",0,{},false},
    {"CYCLE OBJECT COLOR", "geom style next",0,{},false},
    {"LOCK SELECTED (CONSTRAINT)", "geom lock",0,{},false},
    {"UNLOCK SELECTED", "geom unlock",0,{},false},
    {"UNDO", "geom undo",0,{},false},
    {"REDO", "geom redo",0,{},false},
    {"DRAG STROKE / MOVE OBJECT (X1 Y1 X2 Y2)", "geom drag",4,{"X1","Y1","X2","Y2"},false},
    {"SET EXPRESSION LABEL (X/Y/S/VARS)", "geom expr",1,{"TEXT: EXPRESSION MAX 32"},false},
    {"SET SLIDER (MIN MAX VALUE STEP)", "geom slider",4,{"MIN","MAX","VALUE","STEP"},false},
    {"SLIDER INCREMENT", "geom slider move 1",0,{},false},
    {"SLIDER DECREMENT", "geom slider move -1",0,{},false},
    {"SLIDER OFF", "geom slider off",0,{},false},
    {"ADD STROKE (X1 Y1 ...)", "geom stroke",1,{"TEXT: X1 Y1 X2 Y2 ... UP TO 16 POINTS"},false},
    {"ADD CUBIC BEZIER (8 NUMBERS)", "geom bezier",1,{"TEXT: X0 Y0 X1 Y1 X2 Y2 X3 Y3"},false},
    {"ANIMATE SELECTED (DX DY STEPS)", "geom animate",3,{"DX","DY","STEPS 1..64"},false},
    {"TRACK: ADD OBJECT TRACK (OBJECT STEPS DX DY)", "geom track add",4,{"OBJECT 1..16","STEPS 1..64","DX","DY"},false},
    {"TRACK: ADD/UPDATE KEYFRAME (TRACK FRAME DX DY)", "geom track key",4,{"TRACK 1..4","FRAME 0..64","DX","DY"},false},
    {"TRACK: SET EASING (TRACK LINEAR/IN/OUT/INOUT/STEP)", "geom track easing",2,{"TRACK 1..4","TEXT: LINEAR, IN, OUT, INOUT, STEP"},false},
    {"TRACK: SHOW KEYFRAME TABLE (TRACK)", "geom track table",1,{"TRACK 1..4"},false},
    {"TRACK: CLEAR ALL TRACKS", "geom track clear",0,{},false},
    {"ANIMATION TICK", "geom anim tick",0,{},false},
    {"ANIMATION STOP", "geom anim stop",0,{},false},
    {"TIMELINE PAUSE", "geom anim pause",0,{},false},
    {"TIMELINE RESUME", "geom anim resume",0,{},false},
    {"TIMELINE LOOP ON/OFF", "geom anim loop",1,{"TEXT: ON OR OFF"},false},
    {"TIMELINE SPEED (1..8)", "geom anim speed",1,{"SPEED 1..8"},false},
    {"TIMELINE SEEK FRAME (0..64)", "geom anim seek",1,{"FRAME 0..64"},false},
    {"BACKGROUND: GRID", "geom bg grid",0,{},false},
    {"BACKGROUND: OFF", "geom bg off",0,{},false},
    {"BACKGROUND: IMAGE", "geom bg image",0,{},false},
    {"BACKGROUND: IMAGE + GRID", "geom bg imagegrid",0,{},false},
    {"BACKGROUND TONE (LIGHT/MEDIUM/DARK)", "geom bg tone",1,{"TEXT: LIGHT OR MEDIUM OR DARK"},false},
    {"BACKGROUND: CROP (X0 Y0 X1 Y1)", "geom bg crop",4,{"X0 0..1","Y0 0..1","X1 0..1","Y1 0..1"},false},
    {"BACKGROUND: CROP RESET", "geom bg crop reset",0,{},false},
    {"BACKGROUND: ROTATE (0/90/180/270)", "geom bg rotate",1,{"ROTATION DEGREES"},false},
    {"BACKGROUND: ARBITRARY ANGLE (-360..360)", "geom bg angle",1,{"ANGLE DEGREES"},false},
    {"BACKGROUND: SCALE X Y (0.125..8)", "geom bg scale",2,{"SCALE X 0.125..8","SCALE Y 0.125..8"},false},
    {"BACKGROUND: SHEAR X Y (-1..1)", "geom bg shear",2,{"SHEAR X -1..1","SHEAR Y -1..1"},false},
    {"BACKGROUND: PAN X Y (-1..1)", "geom bg pan",2,{"PAN X -1..1","PAN Y -1..1"},false},
    {"BACKGROUND: FLIP (H/V/BOTH/RESET)", "geom bg flip",1,{"TEXT: AXIS H,V,BOTH,RESET"},false},
    {"BACKGROUND: TRANSFORM RESET", "geom bg transform reset",0,{},false},
    {"IMPORT BACKGROUND IMAGE (PPM/BMP/PNG/JPEG)", "geom bg import",1,{"FILE NAME (e.g. BG.IMG)"},false},
    {"CLEAR BACKGROUND IMAGE", "geom bg clear",0,{},false},
};
const Tool graph3d_tools[] = {
    {"TEMPLATE (FUNCTION/SPHERE/CONE/SADDLE/CYLINDER/PLANE)", "graph3d template",1,{"TEXT: TEMPLATE 0..5 OR NAME"},false},
    {"VIEW: ISOMETRIC", "graph3d view iso",0,{},false},
    {"VIEW: FRONT", "graph3d view front",0,{},false},
    {"VIEW: TOP", "graph3d view top",0,{},false},
    {"VIEW: SIDE", "graph3d view side",0,{},false},
    {"ORBIT YAW/PITCH DEGREES", "graph3d orbit",2,{"YAW DEGREES","PITCH DEGREES"},false},
    {"AUTO ROTATE ON/OFF", "graph3d auto",1,{"TEXT: ON OR OFF"},false},
    {"CROSS-SECTION AXIS (Z/X/Y/OFF)", "graph3d section",2,{"TEXT: Z OR X OR Y OR OFF","COORDINATE"},false},
    {"TRACE POINT (X Y / OFF)", "graph3d trace",2,{"TEXT: X OR OFF","Y"},false},
    {"SURFACE INTERSECTION (A B)", "graph3d intersect",2,{"SURFACE A 0..5","SURFACE B 0..5"},false},
    {"INTERSECT FUNCTION WITH EXPRESSION", "graph3d intersect fn",1,{"TEXT: EXPRESSION IN X,Y"},false},
    {"IMPLICIT SURFACE INTERSECTION F(X,Y,Z)=0", "graph3d intersect imp",1,{"TEXT: EXPRESSION IN X,Y,Z"},false},
    {"RENDER STYLE (WIRE/SHADE/BOTH)", "graph3d style",1,{"TEXT: WIRE OR SHADE OR BOTH"},false},
    {"LIGHTING PRESET (STUDIO/HEADLIGHT/DIRECTIONAL/AMBIENT/RIM)", "graph3d light",1,{"TEXT: LIGHT PRESET"},false},
    {"SHADOW ON/OFF", "graph3d shadow",1,{"TEXT: ON OR OFF"},false},
    {"SELF-SHADOW (RAY-MARCHED) ON/OFF", "graph3d selfshadow",1,{"TEXT: ON OR OFF"},false},
    {"TEXTURE (NONE/CHECKER/STRIPES/BANDS/RINGS)", "graph3d texture",1,{"TEXT: TEXTURE NAME"},false},
    {"OPACITY (10..100%)", "graph3d alpha",1,{"OPACITY 10..100"},false},
    {"AUTO ROTATE TICK", "graph3d tick",0,{},false},
};
const Tool dyna_tools[] = {
    {"AUTO PLAY", "dyna play",0,{},false},
    {"AUTO STOP", "dyna stop",0,{},false},
    {"AUTO TICK", "dyna tick",0,{},false},
    {"LOOP ON/OFF", "dyna loop",1,{"TEXT: ON OR OFF"},false},
    {"SPEED (1..4)", "dyna speed",1,{"SPEED 1..4"},false},
};
const Tool financial_tools[] = {
    {"SOLVE", "finance solve",0,{},false},
    {"SOLVE FOR UNKNOWN (FIELD TARGET)", "finance solvefor",2,{"FIELD 0..3","TARGET RESULT"},false},
    {"AMORTIZATION TABLE", "finance table",0,{},false},
    {"BOND MEMO", "finance bond memo",0,{},false},
    {"COUPON DAYS (PAYMENTS PER YEAR)", "finance coupon days",1,{"PAYMENTS PER YEAR"},false},
};
const Tool probsim_tools[] = {
    {"RUN ALL TRIALS", "probsim run",0,{},false},
    {"TICK SIMULATION", "probsim tick",0,{},false},
    {"SET SEED", "probsim seed",1,{"TEXT: SEED INTEGER"},false},
    {"REFRESH RATE (1..10)", "probsim refresh",1,{"REFRESH 1..10"},false},
    {"RESET COIN BIAS (0..1)", "probsim bias",1,{"BIAS 0..1"},false},
    {"OUTCOMES (2..12)", "probsim outcomes",1,{"OUTCOMES"},false},
};
const Tool database_tools[] = {
    {"SEARCH ELEMENTS / CONSTANTS", "db search",1,{"TEXT: SEARCH QUERY"},false},
    {"CLEAR SEARCH FILTER", "db search clear",0,{},false},
    {"NEXT MATCH", "db next 1",0,{},false},
    {"PIN SELECTED TO MY DRAWER", "db pin",0,{},false},
    {"UNPIN SELECTED / DRAWER ITEM", "db unpin",0,{},false},
    {"MY DRAWER", "db drawer",0,{},false},
    {"EDIT ELEMENT ATOMIC WEIGHT", "db weight",1,{"WEIGHT"},false},
    {"RESET ELEMENT WEIGHT", "db weight reset",0,{},false},
    {"EDIT CONSTANT VALUE", "db const set",1,{"VALUE"},false},
    {"RESET CONSTANT VALUE", "db const reset",0,{},false},
    {"EXPORT ELEMENTS TO SPREADSHEET", "db export elements",0,{},false},
    {"EXPORT CONSTANTS TO SPREADSHEET", "db export constants",0,{},false},
    {"FILTER ELEMENT CATEGORY (NEXT/PREV/ALL/NAME)", "db category",1,{"NEXT/PREV/ALL OR CATEGORY NAME"},false},
    {"TOGGLE PERIODIC ELEMENT ZOOM", "db zoom",0,{},false},
    {"ELEMENT CATEGORY BLURB", "db blurb",0,{},false},
    {"HIGHLIGHT ELEMENT SERIES (NEXT/PREV/ALL/NAME)", "db series",1,{"NEXT/PREV/ALL OR CATEGORY NAME"},false},
    {"TOGGLE MASS BRACKET DISPLAY", "db bracket",0,{},false},
};
const Tool *tools(Page p, int &count) {
    const Tool *base=nullptr;int n=0;
    if(p==Page::Dyna) {base=dyna_tools;n=sizeof(dyna_tools)/sizeof(*dyna_tools);}
    if(p==Page::Financial) {base=financial_tools;n=sizeof(financial_tools)/sizeof(*financial_tools);}
    if(p==Page::ProbSim) {base=probsim_tools;n=sizeof(probsim_tools)/sizeof(*probsim_tools);}
    if(p==Page::Database) {base=database_tools;n=sizeof(database_tools)/sizeof(*database_tools);}
    if(p==Page::Graph) {base=graph;n=sizeof(graph)/sizeof(*graph);}
    if(p==Page::Equations) {base=equations;n=sizeof(equations)/sizeof(*equations);}
    if(p==Page::Matrices) {base=matrices;n=sizeof(matrices)/sizeof(*matrices);}
    if(p==Page::Statistics) {base=stats;n=sizeof(stats)/sizeof(*stats);}
    if(p==Page::Vector) {base=vector_tools;n=sizeof(vector_tools)/sizeof(*vector_tools);}
    if(p==Page::Spreadsheet) {base=spreadsheet_tools;n=sizeof(spreadsheet_tools)/sizeof(*spreadsheet_tools);}
    if(p==Page::Conic) {base=conic_tools;n=sizeof(conic_tools)/sizeof(*conic_tools);}
    if(p==Page::Distribution) {base=distribution_tools;n=sizeof(distribution_tools)/sizeof(*distribution_tools);}
    if(p==Page::Graph3D) {base=graph3d_tools;n=sizeof(graph3d_tools)/sizeof(*graph3d_tools);}
    if(p==Page::Recursion) {base=recursion_tools;n=sizeof(recursion_tools)/sizeof(*recursion_tools);}
    if(p==Page::Geometry) {base=geometry_tools;n=sizeof(geometry_tools)/sizeof(*geometry_tools);}
    if(p==Page::Python) {base=python_tools;n=sizeof(python_tools)/sizeof(*python_tools);}
    static thread_local std::array<Tool,100> menu;
    for(int i=0;i<n;++i)menu[i]=base[i];
    count=n;
    for(auto &tool:common)menu[count++]=tool;
    return menu.data();
}
}
void Application::remember_edit() {
    if (undo_count_==undo_.size()) {std::move(undo_.begin()+1,undo_.end(),undo_.begin());--undo_count_;}
    undo_[undo_count_++]={expr_,cursor_,anchor_};
    redo_={};redo_count_=0;
}
Result Application::evaluate(std::string_view source) const {return calc_.evaluate(source,env_);}
std::string Application::exact_source(std::string_view source) const {
    std::string expanded;
    for(std::size_t i=0;i<source.size();) {
        if(std::isalpha(static_cast<unsigned char>(source[i]))) {
            auto end=i+1;while(end<source.size() && std::isalnum(static_cast<unsigned char>(source[end])))++end;
            char c=source[i];
            if(end==i+1 && c>='A' && c<='Z' && !exact_variables_[c-'A'].empty())expanded+="("+exact_variables_[c-'A']+")";
            else expanded+=source.substr(i,end-i);
            i=end;
        } else expanded+=source[i++];
        if(expanded.size()>256)return std::string(257,' ');
    }
    return expanded;
}
void Application::store_answer(int index) {
    if (index<0 || index>=26) return;
    env_.variables[index]=env_.ans;
    exact_variables_[index].clear();
    // Store the expression's exact rational only when it denotes the current ANS.
    auto value=evaluate(expr_);
    Expression e;
    if (value && value.value==env_.ans && e.parse(exact_source(expr_))) {
        auto exact=evaluate_exact(e);
        if (exact.supported) {auto numeric=calc_.evaluate(exact.text,env_);if(numeric){exact_variables_[index]=exact.text;env_.variables[index]=numeric.value;}}
    }
    graph_dirty_=true;
    message_=std::string(1,char('A'+index))+" stored";
}
bool Application::context_key(const std::string &a) {
    if (page_ == Page::Camera || page_ == Page::Photos) {
        if (a == ":HOME" || a == ":APPS") {
            photo_delete_pending_ = false;
            photo_delete_id_ = 0;
            clear_photo_preview();
            page_ = a == ":HOME" ? Page::Home : Page::Apps;
            return true;
        }
        if (restricted_) {
            photo_delete_pending_ = false;
            photo_delete_id_ = 0;
            clear_photo_preview();
            message_ = "Camera and photos blocked in restricted mode";
            return true;
        }
        if (page_ == Page::Camera) {
            if (a == ":UP" || a == ":DOWN")
                camera_selected_ = (camera_selected_ + (a == ":UP" ? 3 : 1)) % 4;
            else if ((a == ":EQUALS" || a == ":OK")) {
                static constexpr const char *commands[] = {
                    "camera extend", "camera retract", "camera stop", "camera capture"};
                camera_selected_ = std::clamp(camera_selected_, 0, 3);
                pending_job_ = commands[camera_selected_];
                message_ = "Camera request queued / hardware qualification required";
            } else if (a == ":CLEAR") {
                pending_job_ = "camera stop";
                message_ = "Camera stop requested";
            }
            return true;
        }
        const auto count = std::min(photo_catalog_.count, photo_catalog_.entries.size());
        if (count) photo_selected_ = std::min(photo_selected_, count - 1);
        else photo_selected_ = 0;
        if (photo_viewing_) {
            // Closing a preview must never become a delete confirmation.
            if (a == ":BACK" || a == ":DELETE" || a == ":EXACT") {
                clear_photo_preview();
                photo_delete_pending_ = false;
                photo_delete_id_ = 0;
                message_ = "Photo catalog";
                return true;
            }
            if (a == ":UP" || a == ":DOWN" || a == ":CLEAR") clear_photo_preview();
            else return true;
        }
        if (photo_delete_pending_) {
            photo_delete_pending_ = false;
            const auto confirmed_id = photo_delete_id_;
            photo_delete_id_ = 0;
            if ((a == ":EQUALS" || a == ":OK") && count && !photo_busy_ &&
                confirmed_id == photo_catalog_.entries[photo_selected_].id) {
                pending_job_ = "photo delete confirm " + std::to_string(confirmed_id);
                message_ = "Photo deletion requested";
                return true;
            }
            message_ = "Photo deletion cancelled";
            // Navigation continues, but any different key cancels confirmation.
            if (a != ":UP" && a != ":DOWN" && a != ":CLEAR") return true;
        }
        if (a == ":UP" || a == ":DOWN") {
            if (count) photo_selected_ = (photo_selected_ + (a == ":UP" ? count - 1 : 1)) % count;
        } else if (a == ":CLEAR") {
            pending_job_ = "photo list";
            message_ = "Photo catalog refresh requested";
        } else if ((a == ":BACK" || a == ":DELETE") && count) {
            if (photo_busy_) message_ = "Photo storage busy / wait before deleting";
            else {
                photo_delete_pending_ = true;
                photo_delete_id_ = photo_catalog_.entries[photo_selected_].id;
                message_ = "DELETE SELECTED? = confirms / another key cancels";
            }
        } else if ((a == ":EQUALS" || a == ":OK") && count) {
            if (photo_busy_) message_ = "Photo storage busy";
            else {
                pending_job_ = "photo verify " + std::to_string(photo_catalog_.entries[photo_selected_].id);
                message_ = "Photo integrity check requested";
            }
        } else if (a == ":EXACT" && count) {
            if (photo_busy_) message_ = "Photo storage busy";
            else {
                clear_photo_preview();
                pending_job_ = "photo view " + std::to_string(photo_catalog_.entries[photo_selected_].id);
                message_ = "Photo preview requested / AC cancels";
            }
        }
        return true;
    }
    if (page_==Page::Settings) {
        if (a == ":HOME") {
            exam_armed_ = false;
            page_ = Page::Home;
            modal_open_ = false;
            return true;
        }
        if (a == ":BACK") {
            exam_armed_ = false;
            modal_open_ = false;
            page_ = modal_background_;
            return true;
        }
        if (show_option_numbers_ && a.size() == 1) {
            int direct = -1;
            const char ch = a[0];
            if (ch >= '1' && ch <= '9') direct = ch - '1';
            else if (std::isalpha(static_cast<unsigned char>(ch)))
                direct = 9 + (std::toupper(static_cast<unsigned char>(ch)) - 'A');
            if (direct >= 0 && direct < settings_count_) {
                settings_selected_ = direct;
                return true;
            }
        }
        if (a == ":UP" || a == ":DOWN")
            settings_selected_ = (settings_selected_ + (a == ":UP" ? settings_count_ - 1 : 1)) % settings_count_;
        if (a == ":UP" || a == ":DOWN") return true;
        int delta=a==":LEFT"?-1:1;
        if (a==":LEFT" || a==":RIGHT" || (a==":EQUALS"||a==":OK")) {
            switch(settings_selected_) {
            case appearance_setting_:
                if (last_type_ != KeyType::Repeat) {
                    dark_theme_=!dark_theme_;
                    message_=dark_theme_ ? "Appearance: Dark" : "Appearance: Light";
                    if(!restricted_) pending_job_="save session";
                }
                break;
            case 0: cycle_angle(delta);break;
            case 1: number_format_=NumberFormat((int(number_format_)+3+delta)%3);break;
            case 2: precision_=(precision_-1+17+delta)%17+1;break;
            case 3: if (!exam_guard_) exact_mode_=!exact_mode_;break;
            case 4: pending_job_="save session";message_="Session save requested";break;
            case 5:
                if((a==":EQUALS"||a==":OK")) {
                    precision_=12;number_format_=NumberFormat::General;
                    env_.degrees=false;env_.gradian=false;exact_mode_=false;
                    format_view_=0;show_option_numbers_=true;format_key_menu_=false;
                    complex_mode_=0;brightness_=70;auto_power_off_=10;backlight_=30;battery_type_=0;dark_theme_=true;
                    country_="International";language_="EN";wizard_done_=false;
                    graph_dirty_=true;message_="Settings reset";
                }
                break;
            case exam_setting_:
                if (a != ":EQUALS" && a != ":OK") break;
                if (exam_confirmed_) {
                    message_ = "Exam lock survives restart";
                } else if (last_type_ != KeyType::Repeat) {
                    if (exam_armed_) {
                        exam_armed_ = false;
                        pending_job_ = "exam";
                    } else {
                        exam_armed_ = true;
                        message_ = "Existing work will be hidden. Press OK or = again to lock.";
                    }
                }
                break;
            case 7:
                auto_power_off_ = auto_power_off_ == 10 ? 60 : 10;
                message_ = "Auto power off (simulated)";
                break;
            case 8:
                backlight_ = backlight_ == 30 ? 60 : backlight_ == 60 ? 180 : 30;
                message_ = "Backlight duration (simulated)";
                break;
            case 9:
                brightness_ = std::clamp(brightness_ + delta * 10, 10, 100);
                message_ = "Display brightness (host preview)";
                break;
            case 10:
                complex_mode_ = (complex_mode_ + 3 + delta) % 3;
                message_ = complex_mode_ == 0 ? "Complex: Real" : complex_mode_ == 1 ? "Complex: a+bi" : "Complex: polar";
                break;
            case 11:
                format_key_menu_ = !format_key_menu_;
                message_ = format_key_menu_ ? "FORMAT key: Menu" : "FORMAT key: Toggle";
                break;
            case 12:
                show_option_numbers_ = !show_option_numbers_;
                message_ = show_option_numbers_ ? "Option numbers: On" : "Option numbers: Off";
                break;
            case 13: {
                static constexpr const char *countries[] = {"International", "Portugal", "United Kingdom", "United States"};
                int cur = 0;
                for (int i = 0; i < 4; ++i) if (country_ == countries[i]) cur = i;
                country_ = countries[(cur + 4 + delta) % 4];
                message_ = "Country: " + country_;
                break;
            }
            case 14: {
                static constexpr const char *langs[] = {"EN", "ES", "FR", "IT", "PT", "NL"};
                int cur = 0;
                for (int i = 0; i < 6; ++i) if (language_ == langs[i]) cur = i;
                language_ = langs[(cur + 6 + delta) % 6];
                message_ = "Language: " + language_;
                break;
            }
            case 15:
                battery_type_ = battery_type_ ? 0 : 1;
                message_ = battery_type_ ? "Battery type: Ni-MH (simulated)" : "Battery type: Alkaline (simulated)";
                break;
            case 6:
                if (a == ":EQUALS" || a == ":OK") {
                    wizard_active_ = true; wizard_step_ = 0; wizard_selected_ = 0;
                    open_modal(Page::GetStarted);
                }
                break;
            }
        }
        return true;
    }
    if (page_==Page::Variables) {
        if(a==":UP" || a==":DOWN") variable_selected_=(variable_selected_+(a==":UP"?25:1))%26;
        else if(a==":HOME") {store_pending_=false;modal_open_=false;page_=Page::Home;}
        else if(a==":BACK") {store_pending_=false;modal_open_=false;page_=modal_background_;}
        else if(a==":STORE") {store_pending_=true;message_="= STORE ANS / BACK CANCEL";}
        else if((a==":EQUALS"||a==":OK")) {
            if(store_pending_) {store_answer(variable_selected_);store_pending_=false;}
            else {insert(std::string(1,char('A'+variable_selected_)));modal_open_=false;page_=Page::Home;}
        } else if(a.size()==1 && a[0]>='A' && a[0]<='Z') variable_selected_=a[0]-'A';
        return true;
    }
    if(page_!=Page::Tools) return false;
    int count;const auto *list=tools(tools_origin_,count);
    tool_selected_=std::clamp(tool_selected_,0,count-1);
    auto &tool=list[tool_selected_];
    if(a==":HOME") {modal_open_=false;page_=tools_origin_;tool_field_=-1;return true;}
    if(tool_field_<0 && a==":BACK") {modal_open_=false;page_=tools_origin_;return true;}
    if(tool_field_<0) {
        if(a==":UP" || a==":DOWN") tool_selected_=(tool_selected_+(a==":UP"?count-1:1))%count;
        if(show_option_numbers_ && a.size()==1) {
            int direct=-1; const char ch=a[0];
            if(ch>='1' && ch<='9') direct=ch-'1';
            else if(std::isalpha(static_cast<unsigned char>(ch))) direct=9+(std::toupper(static_cast<unsigned char>(ch))-'A');
            if(direct>=0 && direct<count) {tool_selected_=direct;return true;}
        }
        if(a!=":EQUALS" && a!=":OK") return true;
        if(tool.fields) {
            tool_field_=0;tool_fields_={};tool_entry_=tool.prompts[0]==std::string("EXPRESSION")?expr_:"";
            return true;
        }
    } else {
        if(a==":CLEAR") tool_entry_.clear();
        else if(a==":BACK") {if(!tool_entry_.empty())tool_entry_.pop_back();}
        else if((a==":EQUALS"||a==":OK")) {
            if(tool_entry_.empty()) {message_="A value is required";return true;}
            auto prompt=std::string(tool.prompts[tool_field_]);
            const bool rawText=prompt=="EXPRESSION"||prompt.find("ALPHA VARIABLE")!=std::string::npos||
                                prompt.find("SUB-NAME")!=std::string::npos||
                                prompt.rfind("TEXT",0)==0||
                                prompt.rfind("CELL",0)==0||
                                prompt.rfind("FILE",0)==0||prompt.rfind("RANGE",0)==0||
                                prompt.rfind("VALUE OR FORMULA",0)==0||prompt.rfind("FORMULA",0)==0;
            if(!rawText) {
                auto value=evaluate(tool_entry_);
                if(!value) {message_=math_error_name(value.error);return true;}
                tool_fields_[tool_field_]=format_number(value.value,17);
            } else tool_fields_[tool_field_]=tool_entry_;
            if(++tool_field_<tool.fields) {tool_entry_=tool.prompts[tool_field_]==std::string("EXPRESSION")?expr_:"";return true;}
        } else if(!a.empty() && a[0]!=':' && tool_entry_.size()+a.size()<=256) tool_entry_+=a;
        if(a!=":EQUALS" && a!=":OK")return true;
    }
    std::string cmd=tool.command;
    if(cmd=="data clear confirm") {
        if(tool_fields_[0]!="1") {message_="Clear cancelled";page_=tools_origin_;tool_field_=-1;return true;}
    } else for(int i=0;i<tool.fields;++i) cmd+=" "+tool_fields_[i];
    page_=tools_origin_;tool_field_=-1;
    if(cmd=="variables") {open_modal(Page::Variables);return true;}
    if(cmd=="pan mode") {trace_mode_=false;return true;}
    if(cmd.rfind("trace ",0)==0) trace_mode_=true;
    if(tool.background || cmd=="save session") {pending_job_=cmd;message_="Queued / AC cancels";}
    else command(cmd);
    return true;
}
void Application::render_context(Framebuffer &f) {
    constexpr uint16_t ink=0x10e5,accent=0x25b8,muted=0x5b4e;
    if(page_==Page::Variables) {
        int begin=std::max(0,variable_selected_-3);
        for(int i=begin;i<26 && i<begin+7;++i) {
            int y=100+(i-begin)*40;
            if(i==variable_selected_)f.rect(18,y-6,760,32,0xdedb);
            f.text(28,y,std::string(1,char('A'+i))+" = "+(exact_variables_[i].empty()?format_number(env_.variables[i]):exact_variables_[i]),ink,2,false);
        }
        f.text(24,405,store_pending_?"= STORE ANS / HOME CANCEL":"= INSERT / STO THEN = STORE ANS",accent,2,false);
        return;
    }
    int count;auto list=tools(tools_origin_,count);auto &tool=list[tool_selected_];
    if(tool_field_>=0) {
        f.text(24,100,tool.label,accent,2,false);
        f.text(24,155,tool.prompts[std::min(tool_field_,tool.fields-1)],ink,2,false);
        f.text(24,205,tool_entry_.substr(tool_entry_.size()>54?tool_entry_.size()-54:0)+"_",ink,2,false);
        f.text(24,350,"= NEXT / RUN    AC CLEAR FIELD    HOME CANCEL",muted,1);
        f.text(24,390,message_.substr(0,100),muted,1,false);
    } else {
        int begin=std::max(0,tool_selected_-3);
        for(int i=begin;i<count && i<begin+8;++i) {
            int y=100+(i-begin)*36;
            if(i==tool_selected_) f.rect(18,y-6,760,30,0xdedb);
            f.text(28,y,list[i].label,ink,2,false);
        }
        f.text(24,410,"UP/DOWN CHOOSE / = OPEN / HOME RETURN",muted,1);
    }
}
int tool_count_for(Page p) { int n = 0; tools(p, n); return n; }
const char* tool_label_for(Page p, int index) {
    int n = 0; const Tool *t = tools(p, n);
    return index >= 0 && index < n ? t[index].label : "";
}
const char* tool_prompt_for(Page p, int index, int field) {
    int n = 0; const Tool *t = tools(p, n);
    if (index < 0 || index >= n || field < 0 || field >= t[index].fields) return "";
    return t[index].prompts[field];
}

void Application::complete_job(const Application &other) {
    tool_output_=other.tool_output_;tool_conditions_=other.tool_conditions_;
    matrix_=other.matrix_;matrix_cell_=0;equation_result_=other.equation_result_;solution_selected_=other.solution_selected_;
}
} // namespace pc
