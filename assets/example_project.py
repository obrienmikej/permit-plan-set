"""EXAMPLE (fictional hall bath). Copy this file into the project folder and replace every value.
Shows each block the engine offers. Keep only the sheets the real project needs.
Run: python3 example_project.py [outdir]"""
import os, sys
sys.path.insert(0, os.path.expanduser(os.environ.get('PLANSET', '~/.claude/skills/permit-plan-set/scripts')))
from planset import *

# ---- 1. Facts (single source; every sheet reads from here) ------------------
W, D, CEIL = 114, 84, 96                         # room, inches, measured inside face to inside face
T = (6, 4.5, 4.5, 4.5)                           # wall thickness: rear, right, front, left
NAMES = dict(rear='EXTERIOR', right='BEDROOM 2', front='HALL', left='BEDROOM 1')
WIN = (46, 24)                                   # window: from left wall, width
DOOR = (43, 34)                                  # new door rough opening: from left wall, width
OLD = (47, 28)                                   # existing door opening
SHOWER = (0, 0, 34, 60)                          # x, y, width, depth
TOILET = (48, 1, 18, 28)
VAN = (92, 14, 22, 48)
PROJECT = dict(
    title='Hall Bath Remodel', subtitle='Owner-builder submittal to Example County Building',
    footer=['100 Example St, Sample City ST 00000', 'APN 000-000-00', 'Owner-builder: A. Owner'],
    rows=[('Address', '100 Example St, Sample City ST 00000'), ('APN', '000-000-00'), ('Owner-builder', 'A. Owner'),
          ('Phone / email', '000-000-0000  \u00b7  owner@example.com'), ('Building', 'Single-family residence; interior remodel, main level'),
          ('Codes', 'IRC, UPC, UMC and NEC editions adopted by Example County'), ('Est. valuation', '$18,000 (labor and materials)')])
SHEETS = ['Cover sheet & location plan', 'Demolition & construction plan', 'Electrical, plumbing & venting',
          'Vanity-wall elevation & schedule', 'Clearances & framing detail', 'Plumbing isometric', 'Original house plan (reference)']
ps = PlanSet(PROJECT, SHEETS)

# ---- 2. Cover ---------------------------------------------------------------
s, y = ps.cover(SHEETS[0],
    scope='Interior remodel of the main-level hall bath. Remove the tub and the linen closet; install a tiled shower, a new vanity and a '
          'relocated toilet. Widen the hall door to 32". Relocate the exhaust fan and lights. No change to exterior walls or window. Details on sheets 2-6.',
    notes=['Owner-builder. The owner supervises the work directly; all plumbing, electrical and mechanical work by state-licensed contractors.',
           'The closet walls and the hall wall are not load-bearing, per the original house plans (sheet 7).',
           'Header at the widened door in the non-bearing hall wall: single flat 2x4, nonstructural (framing detail, sheet 5).',
           'Exhaust fan ducted to the existing roof vent.',
           'Electrical work including GFCI and AFCI protection as required.',
           'Existing smoke alarms in each bedroom and the hall; existing carbon monoxide alarm in the hall. All verified working, and added where required, before final inspection.',
           'Field-verify all dimensions before work.'])
s.location_plan(L, y - 220, 280, 180, 'Main level',
    rooms=[('Bedroom 1', 0, 0, 150, 140), ('Bath', 150, 0, 114, 84), ('Bedroom 2', 264, 0, 150, 140), ('Hall', 150, 84, 114, 56), ('Living room', 0, 140, 240, 150), ('Kitchen', 240, 140, 174, 150)],
    work=(150, 0, 264, 90), alarms=[('smoke', 75, 110), ('smoke', 339, 110), ('smoke', 180, 126), ('co', 235, 126)])

# ---- 3. Demolition and construction ----------------------------------------
s = ps.sheet(SHEETS[1])
sc = fit_scale(W + 12, D + 12, 300, 225)
p = s.plan(92, 474, W, D, sc, '1  DEMOLITION PLAN', T, names=NAMES)
p.opening('rear', *WIN, 'window')
p.opening('front', OLD[0] - 4, OLD[1] + 6, 'demo')
p.door(OLD[0] + OLD[1], D, OLD[1], 180, 90, 'demo')
p.box(0, 0, 60, 32, 'EXIST. TUB', 'demo'); p.box(66, 0, 15, 27, None, 'demo'); p.box(0, 56, 19, 28, None, 'demo')
p.wall(84, 0, 88.5, 30, 'demo'); p.wall(88.5, 26, W, 30, 'demo')
p.symbol('light', 57, 50); p.symbol('fan', 36, 44)
for t, a, b in (('D1', 97, 38), ('D2', 30, 25), ('D3', 73.5, 14), ('D4', 9, 70), ('D5', 42, 70), ('D6', 68, 50), ('D7', 24, 44), ('D8', 101, 62)): p.tag(t, a, b)
p.text('CLOSET', 101, 14, 6, align='c', col='gray')
q = s.plan(470, 474, W, D, sc, '2  CONSTRUCTION PLAN', T, names=NAMES)
q.opening('rear', *WIN, 'window'); q.opening('front', *DOOR)
q.door(DOOR[0] + DOOR[1] - 1, D, 32, 180, 90)
q.box(*SHOWER, ['SHOWER', 'tile, 34" x 60"']); q.box(*TOILET, 'WC'); q.box(*VAN, ['VANITY', '48"'])
for t, a, b in (('C1', 60, 68), ('C2', 17, 46), ('C3', 57, 38), ('C4', 84, 38), ('C5', 40, 70)): q.tag(t, a, b)
q.dim_h(0, DOOR[0], D + 14, side=-1); q.dim_h(DOOR[0], DOOR[0] + DOOR[1], D + 14, '{} R.O.', side=-1); q.dim_h(DOOR[0] + DOOR[1], W, D + 14, side=-1)
s.notes('DEMOLITION NOTES', [
    ('D1', 'Remove linen closet walls and door. Not load-bearing, per original house plans (sheet 7).'),
    ('D2', 'Remove tub and surround.'), ('D3', 'Relocate toilet (C3).'), ('D4', 'Remove existing vanity.'),
    ('D5', 'Remove door and frame; widen the opening in the hall wall (C1).'), ('D6', 'Relocate ceiling light (sheet 3).'),
    ('D7', 'Relocate exhaust fan; duct to existing roof vent (sheet 3, V1).'),
    ('D8', 'Remove existing flooring. Verify and reroute any wiring or plumbing in the removed walls.')], L, 206, 340, 'demo')
y = s.notes('CONSTRUCTION NOTES', [
    ('C1', '32" prehung door, in-swing, hinged on the right jamb. Header per general note 3; framing detail on sheet 5.'),
    ('C2', 'Tiled shower with waterproof membrane and curb.'), ('C3', 'Relocated toilet, see sheet 3.'),
    ('C4', '48" vanity, fastened to studs or added blocking, see sheet 4.'), ('C5', 'New tile floor; patch floor, walls and ceiling at removed walls.')], R, 206, 340, 'new')
s.legend([('wall', 'Existing wall to remain'), ('demo', 'Existing item to be removed or relocated')], L, 70, 'WALL LEGEND', 11)
s.scale_bar(560, 56, sc, label='GRAPHIC SCALE, BOTH PLANS')

# ---- 4. Electrical, plumbing, venting --------------------------------------
s = ps.sheet(SHEETS[2])
sc = fit_scale(W + 12, D + 12, 480, 310)
p = s.plan(235, 500, W, D, sc, None, T, names=NAMES)
p.opening('rear', *WIN, 'window'); p.opening('front', *DOOR); p.door(DOOR[0] + DOOR[1] - 1, D, 32, 180, 90, 'existing')
p.box(*SHOWER, None, 'exist'); p.box(*TOILET, None, 'exist'); p.box(*VAN, None, 'exist')
p.symbol('light', 17, 30, 'WET-RATED'); p.symbol('light', 72, 44); p.symbol('fan', 46, 44); p.symbol('outlet', 107, 20, 'GFCI'); p.symbol('switch', 37, 78)
p.path([(20.5, 32), (42, 43)], 'elec', (2, 2), .8); p.path([(50, 44), (68, 44)], 'elec', (2, 2), .8); p.path([(45, 48), (38, 74)], 'elec', (2, 2), .8)
p.path([(46, 40.5), (46, 34), (40, 34), (40, 4)], 'fan'); p.text('4" duct up to roof vent (V1)', 49, 35, 6.4, col='fan')
p.path([(57, 14), (57, 7), (101, 7), (101, 38)], 'plumb'); p.text('supply + drain below floor (P1)', 67.5, 11, 6.4, col='plumb')
s.scale_bar(L, 520, sc, 3, 'PLAN SCALE')
s.notes('PLUMBING NOTES', [('P1', 'Relocate existing supply and drain to the new toilet and vanity, routed in interior walls and below the floor.'),
    ('P2', 'Shower: 2" trap and drain; pressure-balanced or thermostatic valve.'), ('P3', 'Each new trap vented to the existing vent stack.')], L, 176, 225, 'plumb')
s.notes('ELECTRICAL NOTES', [('E1', 'Devices as shown: 1 GFCI receptacle, 2 ceiling lights, exhaust fan.'),
    ('E2', '20A bathroom circuit serves bathroom receptacles only. Lights and fan on the lighting circuit.'), ('E3', 'Switches for lights and fan at the door (2-gang).')], 285, 176, 225, 'elec')
y = s.notes('VENTING NOTES', [('V1', 'Relocate exhaust fan; extend the 4" metal duct to the existing roof vent with backdraft damper.')], 530, 176, 225, 'vent')
s.legend([('light', 'Ceiling light'), ('fan', 'Exhaust fan'), ('outlet', 'Receptacle, GFCI'), ('switch', 'Switches: lights + fan')], 530, y - 12)

# ---- 5. Elevation and schedule ---------------------------------------------
s = ps.sheet(SHEETS[3])
sc = fit_scale(D, CEIL, 330, 300)
e = s.elevation(120, 262, D, CEIL, sc, 'VANITY WALL ELEVATION')
a = VAN[1]
e.box(a, 0, 48, 34.5, ['VANITY', '48" x 22" x 34-1/2"'], 'new', HexColor('#eef7ee')); e.box(a, 34.5, 48, 36, None, 'ink', white)
e.box(a + 6, 42, 36, 74, 'MIRROR', 'gray', HexColor('#eef5fb')); e.symbol('light', a + 24, 80); e.symbol('outlet', 7, 44, 'GFCI')
e.height(0, 36, -8, '{} counter'); e.height(0, CEIL, D + 10, '{} ceiling', -1); e.width(a, a + 48, 90)
s.text('REAR (exterior) WALL', 120, 251, 6.4, col='gray'); s.text('FRONT (hall)', e.X(D), 251, 6.4, col='gray', align='r')
s.table('FIXTURE & DEVICE SCHEDULE', ['Item', 'Location', 'Height (AFF)*', 'Notes'], [
    ['Vanity receptacle', 'Right wall, beside vanity', '44"', '120V, GFCI; bathroom circuit'], ['Vanity light', 'Right wall, centered on vanity', '80"', 'Existing circuit'],
    ['Shower valve', 'Shower, rear wall', '48"', 'Pressure-balanced or thermostatic'], ['Shower light', 'Shower ceiling', 'Ceiling', 'Wet-location rated'],
    ['Door switches (2-gang)', 'Front wall, latch side', '48"', 'Lights, exhaust fan']], 86, 206, [140, 180, 90, 210])
s.text('*AFF = above finished floor.', 86, 100, 6.8, col='gray')

# ---- 6. Clearances and framing ---------------------------------------------
s = ps.sheet(SHEETS[4])
sc = fit_scale(W + 12, D + 12, 480, 340)
p = s.plan(110, 500, W, D, sc, None, T, names=NAMES)
p.opening('rear', *WIN, 'window'); p.opening('front', *DOOR); p.door(DOOR[0] + DOOR[1] - 1, D, 32, 180, 90, 'sweep')
p.box(*SHOWER, ['SHOWER', '34" x 60"'], 'equip'); p.box(*TOILET, ['WC'], 'equip'); p.box(*VAN, ['VANITY', '48" x 22"'], 'counter')
c = TOILET[0] + TOILET[2] / 2
p.dim_h(34, c, 33, '{} to center'); p.dim_h(c, VAN[0], 37, '{} to center', -1); p.dim_v(57, 29, D, '{} clear', -1); p.dim_h(76, VAN[0], 62, '{} clear')
p.dim_h(0, DOOR[0], D + 10, side=-1); p.dim_h(DOOR[0], DOOR[0] + DOOR[1], D + 10, '{} R.O.', -1); p.dim_h(DOOR[0] + DOOR[1], W, D + 10, side=-1)
s.notes('NOTES', [('1', 'Toilet centerline is 23" from the shower and 35" from the vanity; clear space in front is 55".'),
    ('2', 'Door: 32" prehung, in-swing. The leaf stays 16" clear of the vanity.'), ('3', 'This sheet governs fixture positions.')], L, 118, 400)
s.scale_bar(L, 52, sc)
s.framing_detail(500, 85, 190, DOOR[1], 82.5, CEIL)

# ---- 7. Isometric (many counties list this as a required item) ---------------
s = ps.sheet(SHEETS[5])
s.drain_isometric(30, 210, 'Vanity', 'RIGHT WALL (viewed from the bath)', drain='1-1/2"', vent='1-1/2"', trap_aff=16, inlet_aff=24, inlet='Tailpiece', below='BELOW FLOOR')
s.notes('NOTES', [('1', 'Trap arm sloped 1/4" per ft to the vent.'), ('2', 'Drain connects to the existing building drain with a wye and cleanout.'),
    ('3', 'Pipe materials match existing.'), ('4', 'Field-verify the existing drain and vent before rough-in.')], 570, 470, 190)

# ---- 8. Proof ---------------------------------------------------------------
s = ps.sheet(SHEETS[6], 'ORIGINAL HOUSE PLAN \u2014 REFERENCE')
s.reference('Supporting document for general notes 2 and 3: the closet walls and the hall wall are not load-bearing, as shown on the original house plans.', image=None, what='ORIGINAL MAIN-LEVEL PLAN SHEET')

ps.save(sys.argv[1] if len(sys.argv) > 1 else '.', 'Example_Hall_Bath_Permit_Plan_Set', source=os.path.abspath(__file__))
