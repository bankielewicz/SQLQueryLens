"""Draw the R1 (mvp-*) and R2 (r2-*) mockups in Blender. Simulated data only. This is not a capture of a working extension.

Run from the project root with a separate background process:
  blender --background --factory-startup --python docs/figures/source/mvp_mockups.py -- docs/figures
Add image names, such as r2-verify-pass, to render only those.
Coordinates are logical pixels with the origin at the top left. Images render at twice that size.
"""
import math
import statistics
import sys
from pathlib import Path

import bpy

OUT, *ONLY = sys.argv[sys.argv.index('--') + 1:]
OUT = Path(OUT).resolve()
FONT_DIR = 'C:/Windows/Fonts/'
FONTS = {'ui': ('segoeui.ttf', 0.700), 'semi': ('seguisb.ttf', 0.700), 'bold': ('segoeuib.ttf', 0.700), 'mono': ('consola.ttf', 0.638)}
UNIT = 0.01  # Blender units per logical pixel

LIGHT = dict(
    window='#EEF1F6', menu='#E4E8F0', editor='#FFFFFF', gutter='#6B7785', text='#1B2430', muted='#556272',
    pane='#FFFFFF', title='#D5DEEC', strip='#F3F6FA', line='#C9D2DE', accent='#1457B8', accent_text='#FFFFFF',
    select='#E3EDFB', focus='#CFE0F8', warn='#9A4A00', ok='#0B7265', card='#F3F6FA', button='#FFFFFF',
    kw='#0A3FBF', fn='#A02C8C', cm='#2D7A35', st='#A3261B', tag='#E4EAF2', tag_warn='#FBE9D9', edge=None,
    bad='#A3261B', tag_ok='#DCF1ED', tag_bad='#FBE3E0')
DARK = dict(
    window='#1B1D21', menu='#24272D', editor='#1E2025', gutter='#8A94A3', text='#E8ECF2', muted='#AEB8C6',
    pane='#23262C', title='#2F3745', strip='#292D35', line='#434A56', accent='#6FA8FF', accent_text='#10151D',
    select='#2A3548', focus='#2C4163', warn='#FFB070', ok='#5FD0BE', card='#2B2F37', button='#2B2F37',
    kw='#7FB2FF', fn='#E59BD8', cm='#7CC886', st='#F19A8E', tag='#363C47', tag_warn='#4A3828', edge=None,
    bad='#F7A196', tag_ok='#1E3F3B', tag_bad='#4D2A28')
# Fills carry no meaning in high contrast, so every filled shape also gets an edge.
CONTRAST = dict(
    window='#000000', menu='#000000', editor='#000000', gutter='#FFFFFF', text='#FFFFFF', muted='#FFFFFF',
    pane='#000000', title='#000000', strip='#000000', line='#FFFFFF', accent='#1AEBFF', accent_text='#000000',
    select='#2B2B2B', focus='#003A66', warn='#FFFF00', ok='#3FF23F', card='#000000', button='#000000',
    kw='#1AEBFF', fn='#FFA6FF', cm='#3FF23F', st='#FFB3A0', tag='#000000', tag_warn='#000000', edge='#FFFFFF',
    bad='#FFB3A0', tag_ok='#000000', tag_bad='#000000')


def linear(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb] + [1.0]


def material(color):
    mat = bpy.data.materials.get(color)
    if mat is None:
        mat = bpy.data.materials.new(color)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        nodes.clear()
        emit, out = nodes.new('ShaderNodeEmission'), nodes.new('ShaderNodeOutputMaterial')
        emit.inputs['Color'].default_value = linear(color)
        mat.node_tree.links.new(emit.outputs['Emission'], out.inputs['Surface'])
    return mat


class Canvas:
    def __init__(self, name, width, height, theme):
        self.w, self.h, self.t, self.depth = width, height, theme, 0
        scene = self.scene = bpy.data.scenes.new(name)
        camera = bpy.data.objects.new(name + ' camera', bpy.data.cameras.new(name))
        camera.data.type = 'ORTHO'
        camera.data.ortho_scale = max(width, height) * UNIT
        camera.data.clip_end = 100
        camera.location = (width * UNIT / 2, -height * UNIT / 2, 50)
        scene.collection.objects.link(camera)
        scene.camera = camera
        r = scene.render
        r.engine = 'BLENDER_EEVEE'
        r.resolution_x, r.resolution_y, r.resolution_percentage = width * 2, height * 2, 100
        r.filter_size = 1.1
        r.dither_intensity = 0
        # Without the render date in the file, the same drawing always gives the same bytes.
        for stamp in r.bl_rna.properties.keys():
            if stamp.startswith('use_stamp_'):
                setattr(r, stamp, False)
        r.image_settings.file_format, r.image_settings.color_mode = 'PNG', 'RGB'
        scene.eevee.taa_render_samples = 32
        scene.view_settings.view_transform = 'Standard'
        scene.display_settings.display_device = 'sRGB'
        self.rect(0, 0, width, height, 'window')

    def color(self, name):
        return self.t.get(name, name)

    def link(self, obj, x, y):
        self.depth += 1
        obj.location = (x * UNIT, -y * UNIT, self.depth * 0.002)
        self.scene.collection.objects.link(obj)
        return obj

    def mesh(self, points, color, x=0, y=0):
        data = bpy.data.meshes.new('shape')
        data.from_pydata([(px * UNIT, -py * UNIT, 0) for px, py in points], [], [list(range(len(points)))])
        data.materials.append(material(self.color(color)))
        return self.link(bpy.data.objects.new('shape', data), x, y)

    def rect(self, x, y, w, h, color, radius=0, border=None):
        if border:
            self.rect(x, y, w, h, border, radius)
            return self.rect(x + 1, y + 1, w - 2, h - 2, color, max(radius - 1, 0))
        if not radius:
            return self.mesh([(0, 0), (w, 0), (w, h), (0, h)], color, x, y)
        points = []
        for cx, cy, start in ((w - radius, radius, -90), (w - radius, h - radius, 0), (radius, h - radius, 90), (radius, radius, 180)):
            points += [(cx + radius * math.cos(math.radians(start + a)), cy + radius * math.sin(math.radians(start + a))) for a in range(0, 91, 15)]
        return self.mesh(points, color, x, y)

    def stroke(self, x1, y1, x2, y2, color, width=1.5):
        length = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / length * width / 2, (x2 - x1) / length * width / 2
        self.mesh([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)

    def text(self, x, y, value, size=13, color='text', font='ui', align='LEFT'):
        """Draw text with its capital letters centered on y. Returns the width in logical pixels."""
        file, cap = FONTS[font]
        curve = bpy.data.curves.new('text', 'FONT')
        curve.body, curve.align_x = value, align
        curve.font = bpy.data.fonts.load(FONT_DIR + file, check_existing=True)
        curve.size = size * UNIT * SCALE[font]
        curve.materials.append(material(self.color(color)))
        obj = self.link(bpy.data.objects.new(value[:40] or 'text', curve), x, y + size * cap / 2)
        return width_of(value, size, font)

    def code(self, x, y, parts, size=14):
        """Draw monospaced code from (text, color) parts."""
        for value, color in parts:
            if value.strip():
                lead = len(value) - len(value.lstrip())
                self.text(x + lead * size * MONO, y, value.strip(), size, color, 'mono')
            x += len(value) * size * MONO

    def tag(self, x, y, value, color='text', fill='tag', size=11):
        w = width_of(value, size, 'semi') + 14
        self.rect(x, y - 9, w, 18, fill, 4, self.t['edge'])
        self.text(x + 7, y, value, size, color, 'semi')
        return w

    def cite(self, x, y, value, size=13, align='LEFT'):
        """Draw text that opens its evidence. The underline keeps it recognizable without color."""
        w = width_of(value, size, 'semi')
        x -= w if align == 'RIGHT' else 0
        self.text(x, y, value, size, 'accent', 'semi')
        self.rect(x, y + size * 0.62, w, 1, 'accent')
        return w

    def field(self, x, y, w, hint):
        self.rect(x, y - 12, w, 24, 'pane', 3, 'line')
        for i in range(12):
            a, b = math.radians(i * 30), math.radians(i * 30 + 30)
            self.stroke(x + 13 + 4 * math.cos(a), y - 1 + 4 * math.sin(a), x + 13 + 4 * math.cos(b), y - 1 + 4 * math.sin(b), 'muted', 1.4)
        self.stroke(x + 16, y + 2, x + 20, y + 6, 'muted', 1.6)
        self.text(x + 28, y, hint, 12, 'muted')

    def icon(self, kind, x, y, color='muted'):
        """Draw a plain 16-pixel operator symbol. These are not Microsoft's plan icons."""
        if kind == 'hash':
            for d in (4.5, 11.5):
                self.stroke(x + d + 1, y - 7, x + d - 1, y + 7, color, 1.6)
                self.stroke(x + 1, y - 8 + d, x + 15, y - 8 + d, color, 1.6)
            return
        self.rect(x, y - 7, 16, 14, color, 2)
        self.rect(x + 1.4, y - 2.6, 13.2, 8.2, 'pane')
        if kind == 'scan':
            self.stroke(x + 3, y + 1.5, x + 10, y + 1.5, color, 1.6)
            self.mesh([(x + 9, y - 1.4), (x + 13, y + 1.5), (x + 9, y + 4.4)], color)
        else:
            self.rect(x + 7.4, y - 2.6, 1.2, 8.2, color)

    def status(self, kind, x, y, r=8):
        """Draw a round status mark. The symbol differs for each status, so color is never the only sign."""
        self.rect(x - r, y - r, r * 2, r * 2, {'ok': 'ok', 'bad': 'bad'}.get(kind, 'warn'), r)
        k, w = r / 8, max(r / 4.5, 1.6)
        for x1, y1, x2, y2 in {'ok': ((-3.6, 0.2, -1, 2.9), (-1.4, 2.9, 3.6, -2.8)), 'bad': ((-3, -3, 3, 3), (-3, 3, 3, -3)),
                               'same': ((-3.6, 0, 3.6, 0),), 'open': ((0, -4, 0, 0.8), (0, 2.6, 0, 4.2))}[kind]:
            self.stroke(x + x1 * k, y + y1 * k, x + x2 * k, y + y2 * k, 'pane', w)

    def button(self, x, y, value, primary=False, h=28):
        w = width_of(value, 12.5, 'semi') + 26
        self.rect(x, y - h / 2, w, h, 'accent' if primary else 'button', 4, None if primary else 'line')
        self.text(x + 13, y, value, 12.5, 'accent_text' if primary else 'text', 'semi')
        return w


SCALE, MONO = {}, 0.0


def measure(value, font, size=1.0):
    curve = bpy.data.curves.new('measure', 'FONT')
    curve.body, curve.size = value, size
    curve.font = bpy.data.fonts.load(FONT_DIR + FONTS[font][0], check_existing=True)
    obj = bpy.data.objects.new('measure', curve)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    size_xy = obj.dimensions.x, obj.dimensions.y
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)
    return size_xy


def width_of(value, size, font):
    # A pair of bars keeps leading and trailing spaces in the measurement.
    bars = measure('||', font)[0]
    return (measure('|' + value + '|', font)[0] - bars) * SCALE[font] * size


def calibrate():
    """Match Blender text size to pixel font size from the known capital height."""
    global MONO
    for font, (_, cap) in FONTS.items():
        SCALE[font] = cap / measure('H', font)[1]
    MONO = (measure('|' + 'x' * 100 + '|', 'mono')[0] - measure('||', 'mono')[0]) * SCALE['mono'] / 100


SCRIPT = [
    [('-- Daily sales by store. The refresh calls this for each daily slice.', 'cm')],
    [('-- Thursday: replaced the date range with DATEDIFF.', 'cm')],
    [('CREATE OR ALTER PROCEDURE ', 'kw'), ('dbo.DailySales', 'text')],
    [('    @Day ', 'text'), ('date', 'kw')],
    [('AS', 'kw')],
    [('BEGIN', 'kw')],
    [('    SET NOCOUNT ON', 'kw'), (';', 'text')],
    [],
    [('    IF ', 'kw'), ('@Day ', 'text'), ('IS NULL', 'kw')],
    [('    BEGIN', 'kw')],
    [('        THROW ', 'kw'), ('50001, ', 'text'), ("N'@Day is required.'", 'st'), (', 1;', 'text')],
    [('    END', 'kw'), (';', 'text')],
    [],
    [('    SELECT ', 'kw'), ('StoreID, ', 'text'), ('SUM', 'fn'), ('(Amount) ', 'text'), ('AS ', 'kw'), ('Sales', 'text')],
    [('    FROM ', 'kw'), ('dbo.Orders', 'text')],
    [('    WHERE ', 'kw'), ('DATEDIFF', 'fn'), ('(day, OrderDate, @Day) = 0', 'text')],
    [('    GROUP BY ', 'kw'), ('StoreID;', 'text')],
    [('END', 'kw'), (';', 'text')],
]


REPORT = [
    [('-- Find one customer by code.', 'cm')],
    [('SELECT ', 'kw'), ('CustomerID, CustomerName', 'text')],
    [('FROM ', 'kw'), ('dbo.Customers', 'text')],
    [('WHERE ', 'kw'), ('CustomerCode = @CustomerCode;', 'text')],
    [],
    [('-- Find stores by the end of their name.', 'cm')],
    [('SELECT ', 'kw'), ('StoreID, StoreName', 'text')],
    [('FROM ', 'kw'), ('dbo.Stores', 'text')],
    [('WHERE ', 'kw'), ('StoreName ', 'text'), ('LIKE ', 'kw'), ("N'%'", 'st'), (' + @NameEnd;', 'text')],
]
OFFLINE = 'No SQL connection is open'


def pane_header(c, x, y, w):
    c.rect(x, y, w, 28, 'title')
    c.rect(x, y + 27, w, 1, 'line')
    if c.t['edge']:
        c.rect(x, y, w, 1, 'line')
    n = c.text(x + 12, y + 14, 'Query Analyzer', 13, 'text', 'semi')
    c.rect(x + 28 + n, y + 12, w - n - 128, 1, 'line')
    c.rect(x + 28 + n, y + 16, w - n - 128, 1, 'line')
    r = x + w
    c.mesh([(r - 80, y + 12), (r - 70, y + 12), (r - 75, y + 17)], 'text')
    c.rect(r - 51, y + 8, 7, 7, 'text')
    c.rect(r - 49.5, y + 9.5, 4, 5.5, 'title')
    c.stroke(r - 53, y + 15.5, r - 42, y + 15.5, 'text')
    c.stroke(r - 47.5, y + 15, r - 47.5, y + 21, 'text')
    c.stroke(r - 22, y + 10, r - 13, y + 19, 'text')
    c.stroke(r - 13, y + 10, r - 22, y + 19, 'text')


def window(c, title, lines, first, height, width=1600, selected=(), current=None, others=(), status='Disconnected'):
    """Draw the SSMS frame and an editor. Rows of code start at 80."""
    x = 14
    for item in ('File', 'Edit', 'View', 'Query', 'Tools', 'Extensions', 'Window', 'Help'):
        x += c.text(x, 16, item, 12.5) + 20
    c.text(1586, 16, 'SQL Server Management Studio', 12.5, 'muted', align='RIGHT')
    c.rect(0, 32, 1600, 30, 'menu')
    n = width_of(title, 12.5, 'semi') + 52
    c.rect(8, 34, n, 28, 'editor')
    c.rect(8, 34, n, 2, 'accent')
    c.text(20, 49, title, 12.5, 'text', 'semi')
    c.stroke(n - 12, 45, n - 5, 52, 'muted')
    c.stroke(n - 5, 45, n - 12, 52, 'muted')
    for other in others:
        n += c.text(n + 24, 49, other, 12.5, 'muted') + 28
    c.rect(0, 62, width, height, 'editor')
    if c.t['edge']:
        c.rect(0, 61, width, 1, 'line')
    for i, parts in enumerate(lines):
        y, number = 80 + i * 19, first + i
        if number in selected:
            c.rect(56, y - 9.5, width - 56, 19, 'focus' if number == current else 'select')
        if number == current:
            c.rect(52, y - 9.5, 4, 19, 'accent')
        c.text(40, y, str(number), 13, 'gutter', 'mono', 'RIGHT')
        c.code(64, y, parts)
    foot = c.h - 24
    c.rect(0, foot, 1600, 24, 'menu')
    if c.t['edge']:
        c.rect(0, foot, 1600, 1, 'line')
    c.text(12, foot + 12, status, 12)
    c.text(1588, foot + 12, 'Draft mockup with simulated data', 12, 'muted', align='RIGHT')


def pane(c, y, facts, tabs, active, mode='Offline', note=OFFLINE, actions=('Open plan…', 'Paste plan XML')):
    """Draw the full-width pane frame, context strip and tabs. Returns the top of the page body."""
    c.rect(0, y, 1600, c.h - 24 - y, 'pane')
    pane_header(c, 0, y, 1600)
    c.rect(0, y + 28, 1600, 34, 'strip')
    mid, x = y + 45, 12
    x += c.tag(x, mid, mode, 'ok') + 14
    for label, value in facts:
        x += c.text(x, mid, label, 12, 'muted') + 6
        x += c.text(x, mid, value, 12, 'text', 'semi') + 22
    c.text(1588, mid, note, 12, 'muted', align='RIGHT')
    c.rect(0, y + 62, 1600, 1, 'line')
    x = 16
    for i, name in enumerate(tabs):
        n = c.text(x, y + 82, name, 13.5, 'accent' if i == active else 'muted', 'semi')
        if i == active:
            c.rect(x, y + 98, n, 3, 'accent')
        x += n + 28
    x = 1588
    for action in reversed(actions):
        x -= width_of(action, 12.5, 'semi') + 26
        c.button(x, y + 82, action)
        x -= 10
    c.rect(0, y + 101, 1600, 1, 'line')
    return y + 102


def source_tag(c, x, y, source):
    missing = source == 'Missing'
    return c.tag(x, y, source, 'warn' if missing else 'text', 'tag_warn' if missing else 'tag')


def range_test(c, x, y, w):
    """The half-open date range, shown as the next test and never as a verified fix."""
    c.rect(x, y, w, 50, 'pane', 4, 'line')
    c.code(x + 12, y + 16, [('WHERE ', 'kw'), ('OrderDate >= @Day', 'text')], 13)
    c.code(x + 12, y + 35, [('  AND ', 'kw'), ('OrderDate < ', 'text'), ('DATEADD', 'fn'), ('(day, 1, @Day)', 'text')], 13)


def review(name, theme):
    c = Canvas(name, 1600, 940, theme)
    window(c, 'DailySales.sql', SCRIPT, 1, 358, selected=range(14, 18), current=16)
    body = pane(c, 424, (('Script', 'DailySales.sql, lines 14–17'), ('Plan', 'DailySales.sqlplan'), ('Kind', 'Actual'),
                         ('Opened', '21 Dec 2026 09:40 UTC−05:00'), ('Captured', 'Time not recorded')),
                ('Query plan', 'Findings (1)'), 0)

    # Search and view controls act on the grid and the graph together.
    c.field(16, body + 20, 330, 'Find an operator, table or index')
    x = 624 - (width_of('Fit', 12.5, 'semi') + 26)
    c.button(x, body + 20, 'Fit', h=24)
    x -= width_of('+', 12.5, 'semi') + 34
    c.button(x, body + 20, '+', h=24)
    c.text(x - 28, body + 20, '100%', 12, 'text', 'semi', 'CENTER')
    c.button(x - 56 - width_of('−', 12.5, 'semi') - 26, body + 20, '−', h=24)

    top = body + 40
    c.rect(0, top, 640, 26, 'strip')
    c.rect(0, top, 640, 1, 'line')
    c.text(16, top + 13, 'Operator', 12, 'muted', 'semi')
    for right, label in ((392, 'Rows returned'), (510, 'Rows read'), (624, 'Estimated')):
        c.text(right, top + 13, label, 12, 'muted', 'semi', 'RIGHT')
    rows = (('SELECT', '', 0, '100', 'n/a', '100', 'select'), ('Hash Match', 'Aggregate', 1, '100', 'n/a', '100', 'hash'),
            ('Index Scan', 'IX_Orders_OrderDate', 2, '8,100', '2,400,000', '7,900', 'scan'))
    for i, (op, detail, level, out, read, est, icon) in enumerate(rows):
        y = top + 26 + i * 29
        on = i == 2
        if on:
            c.rect(0, y, 640, 29, 'focus')
            c.rect(0, y, 4, 29, 'accent')
        x = 32 + level * 18
        if not on:
            c.mesh([(x - 14, y + 12), (x - 4, y + 12), (x - 9, y + 18)], 'muted')
        c.icon(icon, x, y + 14.5, 'accent' if on else 'muted')
        n = c.text(x + 23, y + 14.5, op, 13, 'text', 'semi')
        c.text(x + n + 31, y + 14.5, detail, 12, 'muted')
        c.text(392, y + 14.5, out, 13, align='RIGHT')
        c.text(510, y + 14.5, read, 13, 'warn' if on else 'muted', 'bold' if on else 'ui', 'RIGHT')
        c.text(624, y + 14.5, est, 13, 'muted', align='RIGHT')
        c.rect(0, y + 28.5, 640, 1, 'line')

    # Arrow width grows with the rows an operator returns, and the number is always printed.
    g = top + 128
    for x, w, head, sub, icon, on in ((16, 118, 'SELECT', 'Result', 'select', False), (218, 138, 'Hash Match', 'Aggregate', 'hash', False),
                                      (440, 184, 'Index Scan', '2,400,000 rows read', 'scan', True)):
        c.rect(x, g + 24, w, 78, 'focus' if on else 'pane', 5, 'accent' if on else 'line')
        c.icon(icon, x + w / 2 - 8, g + 42, 'accent' if on else 'muted')
        c.text(x + w / 2, g + 65, head, 13, 'text', 'semi', 'CENTER')
        c.text(x + w / 2, g + 85, sub, 12, 'warn' if on else 'muted', 'semi' if on else 'ui', 'CENTER')
    for left, right, rows_out, thick in ((134, 218, '100 rows', 1.5), (356, 440, '8,100 rows', 6)):
        head = 5 + thick * 0.8
        c.stroke(right - 5, g + 63, left + 16, g + 63, 'muted', thick)
        c.mesh([(left + 5, g + 63), (left + 17, g + 63 - head), (left + 17, g + 63 + head)], 'muted')
        c.text((left + right) / 2 + 2, g + 43, rows_out, 12, 'muted', align='CENTER')
    c.text(16, g + 132, 'Arrows show rows returned. Wider arrows carry more rows.', 12, 'muted')
    c.text(16, g + 152, 'n/a means the measure does not apply to that operator.', 12, 'muted')
    c.rect(640, body, 1, 916 - body, 'line')

    # Operator details. Every value names its source and scope.
    x = 660
    c.icon('scan', x, body + 22, 'accent')
    n = c.text(x + 24, body + 22, 'Index Scan', 15, 'text', 'semi')
    c.text(x + 36 + n, body + 22, 'Node 1, all threads', 12, 'muted')
    c.text(x, body + 44, 'dbo.Orders, IX_Orders_OrderDate', 12.5, 'muted')
    for i, (label, value, source) in enumerate((('Rows read', '2,400,000', 'Actual'), ('Rows returned', '8,100', 'Actual'),
                                                ('Estimated rows', '7,900', 'Estimate'), ('Executions', '1', 'Actual'),
                                                ('Logical reads', 'Not captured', 'Missing'))):
        y = body + 72 + i * 26
        c.text(x, y, label, 13, 'muted')
        c.text(x + 256, y, value, 13, 'muted' if source == 'Missing' else 'text', 'ui' if source == 'Missing' else 'semi', 'RIGHT')
        source_tag(c, x + 274, y, source)
        c.rect(x, y + 12.5, 344, 1, 'line')
    c.text(x, body + 214, 'Rows returned compared with rows read', 12, 'muted', 'semi')
    c.rect(x, body + 226, 344, 16, 'tag_warn', 0, 'warn')
    c.rect(x, body + 226, max(344 * 8100 / 2400000, 2), 16, 'accent')
    c.text(x, body + 258, '0.34% of the rows read were returned.', 13)
    c.text(x, body + 290, 'Residual predicate', 12, 'muted', 'semi')
    c.rect(x, body + 303, 344, 32, 'strip', 4, c.t['edge'])
    c.text(x + 10, body + 319, 'DATEDIFF(day, OrderDate, @Day) = 0', 13, 'text', 'mono')
    c.rect(1024, body, 1, 916 - body, 'line')

    # The finding carries every part that ADV-01 requires.
    x = 1044
    c.rect(x, body + 12, 540, 366, 'card', 5, c.t['edge'])
    c.rect(x, body + 12, 4, 366, 'warn')
    x += 20
    c.text(x, body + 35, 'DATEDIFF on OrderDate prevents an index seek', 15, 'text', 'semi')
    n = x
    for value in ('PRED-01', 'Line 16', 'dbo.Orders', 'High confidence'):
        n += c.tag(n, body + 60, value) + 8
    c.text(x, body + 90, 'The filter runs on every row because the column is inside a function.', 13)
    c.text(x, body + 117, 'Evidence', 12, 'muted', 'semi')
    n = x
    for value in ('2,400,000 rows read', '8,100 rows returned', 'Residual predicate'):
        n += c.cite(n, body + 136, value) + 22
    c.text(x, body + 167, 'Next test', 12, 'muted', 'semi')
    range_test(c, x, body + 180, 500)
    n = c.tag(x, body + 252, 'Not verified', 'warn', 'tag_warn')
    c.text(x + n + 10, body + 252, 'The effect on results and speed is unknown.', 13)
    c.text(x, body + 281, 'Risk', 12, 'muted', 'semi')
    c.text(x, body + 300, 'A wrong boundary drops or repeats rows. Check midnight and NULL.', 13)
    n = c.button(x, body + 348, 'Go to line 16', True)
    c.button(x + n + 10, body + 348, 'Show evidence')
    return c


def findings(name, theme):
    c = Canvas(name, 1600, 940, theme)
    window(c, 'StoreReport.sql', REPORT, 26, 190, selected=(29,), current=29)
    body = pane(c, 256, (('Script', 'StoreReport.sql, whole file'), ('Plan', 'StoreReport.sqlplan'), ('Kind', 'Actual'),
                         ('Opened', '21 Dec 2026 10:15 UTC−05:00'), ('Captured', 'Time not recorded')),
                ('Query plan', 'Findings (3)'), 1)

    c.text(16, body + 22, 'Sort by', 12, 'muted')
    n = width_of('Sort by', 12, 'ui') + 26
    c.rect(n, body + 10, 118, 24, 'pane', 3, 'line')
    c.text(n + 10, body + 22, 'Rows read', 12.5, 'text', 'semi')
    c.mesh([(n + 98, body + 19), (n + 108, body + 19), (n + 103, body + 25)], 'text')
    c.text(684, body + 22, '3 findings in 3 statements', 12, 'muted', align='RIGHT')
    c.rect(0, body + 44, 700, 1, 'line')
    listed = (('DATEDIFF on OrderDate prevents an index seek', 'PRED-01', 'Line 16', 'High confidence', '2,400,000', 'rows read'),
              ('Type conversion on CustomerCode may prevent a seek', 'PRED-02', 'Line 29', 'Medium confidence', '310,000', 'rows read'),
              ('Leading wildcard on StoreName prevents a seek', 'PRED-03', 'Line 34', 'Low confidence', 'Not captured', 'no plan for this statement'))
    for i, (title, rule, line, sure, value, unit) in enumerate(listed):
        y, on = body + 45 + i * 78, i == 1
        if on:
            c.rect(0, y, 700, 77, 'focus')
            c.rect(0, y, 4, 77, 'accent')
        c.text(20, y + 24, title, 14, 'text', 'semi')
        x = 20
        for tag in (rule, line, sure):
            weak = tag == 'Low confidence'
            x += c.tag(x, y + 52, tag, 'warn' if weak else 'text', 'tag_warn' if weak else 'tag') + 8
        missing = value == 'Not captured'
        c.text(684, y + 24, value, 14, 'text', 'ui' if missing else 'bold', 'RIGHT')
        c.text(684, y + 52, unit, 12, 'text' if on else 'muted', align='RIGHT')
        c.rect(0, y + 77, 700, 1, 'line')
    y = body + 45 + 3 * 78 + 22
    c.text(20, y, 'Four predicate checks ran on every statement.', 13, 'muted')
    c.text(20, y + 21, 'A finding is a lead to test. It is not proof of a problem.', 13, 'muted')
    c.rect(700, body, 1, 916 - body, 'line')

    x = 724
    c.text(x, body + 26, 'Type conversion on CustomerCode may prevent a seek', 16, 'text', 'semi')
    n = x
    for value in ('PRED-02', 'Line 29', 'dbo.Customers', 'Medium confidence'):
        n += c.tag(n, body + 54, value) + 8
    c.text(x, body + 86, 'The plan converts CustomerCode to nvarchar(20) before it compares the value.', 13)
    c.text(x, body + 107, 'Converting the column can stop SQL Server from seeking its index.', 13)

    c.text(x, body + 138, 'Evidence', 12, 'muted', 'semi')
    c.text(x + 640, body + 138, 'Where', 12, 'muted', 'semi')
    c.rect(x, body + 151, 852, 1, 'line')
    for i, (label, value, where, source) in enumerate((('Plan warning', 'Conversion may affect the seek', 'Statement 2', 'Plan'),
                                                      ('Rows read', '310,000', 'Node 0, all threads', 'Actual'),
                                                      ('Rows returned', '1', 'Node 0, all threads', 'Actual'),
                                                      ('Declared column type', 'Not available offline', 'Needs a connection', 'Missing'))):
        y = body + 167 + i * 30
        c.text(x, y, label, 13, 'muted')
        if source == 'Missing':
            c.text(x + 200, y, value, 13, 'muted')
        else:
            c.cite(x + 200, y, value)
        source_tag(c, x + 520, y, source)
        c.text(x + 640, y, where, 13, 'muted')
        c.rect(x, y + 15, 852, 1, 'line')
    c.text(x, body + 296, 'Confidence is medium because the plan does not state the declared type of the column.', 13, 'muted')

    c.text(x, body + 330, 'Next test', 12, 'muted', 'semi')
    c.rect(x, body + 343, 852, 32, 'pane', 4, 'line')
    c.code(x + 12, body + 359, [('DECLARE ', 'kw'), ('@CustomerCode ', 'text'), ('varchar', 'kw'), ('(20);', 'text')], 13)
    n = c.tag(x, body + 397, 'Not verified', 'warn', 'tag_warn')
    c.text(x + n + 10, body + 397, 'Confirm the column type first. The effect on results and speed is unknown.', 13)
    c.text(x, body + 428, 'Risk', 12, 'muted', 'semi')
    c.text(x, body + 447, 'Characters outside the code page of the column change when the parameter is varchar.', 13)
    n = c.button(x, body + 500, 'Go to line 29', True)
    c.button(x + n + 10, body + 500, 'Show evidence')
    return c


def narrow(name, theme):
    """The pane docked beside the editor. The graph becomes a list and the inspector becomes a labeled tab."""
    c = Canvas(name, 1600, 940, theme)
    left, w = 1136, 464
    window(c, 'DailySales.sql', SCRIPT, 1, 854, left - 4, range(14, 18), 16)
    c.rect(left, 62, w, 854, 'pane')
    c.rect(left - 1, 62, 1, 854, 'line')
    pane_header(c, left, 62, w)
    c.rect(left, 90, w, 54, 'strip')
    x = left + 12
    n = c.tag(x, 106, 'Offline', 'ok')
    n += c.text(x + n + 12, 106, 'DailySales.sqlplan', 12, 'text', 'semi') + 26
    c.text(x + n, 106, 'Actual plan', 12, 'muted')
    c.text(x, 129, 'DailySales.sql, lines 14–17. Capture time not recorded.', 12, 'muted')
    c.rect(left, 144, w, 1, 'line')
    n = c.text(x + 4, 164, 'Query plan', 13.5, 'accent', 'semi')
    c.rect(x + 4, 180, n, 3, 'accent')
    c.text(x + n + 32, 164, 'Findings (1)', 13.5, 'muted', 'semi')
    c.button(1588 - width_of('Open plan…', 12.5, 'semi') - 26, 164, 'Open plan…', h=26)
    c.rect(left, 183, w, 1, 'line')
    c.field(x, 206, w - 24, 'Find an operator, table or index')
    c.rect(left, 228, w, 26, 'strip')
    c.rect(left, 228, w, 1, 'line')
    c.text(x + 4, 241, 'Operator', 12, 'muted', 'semi')
    c.text(1588, 241, 'Rows read', 12, 'muted', 'semi', 'RIGHT')
    for i, (op, detail, icon, read) in enumerate((('SELECT', '', 'select', 'n/a'), ('Hash Match', 'Aggregate', 'hash', 'n/a'),
                                                 ('Index Scan', 'IX_Orders_OrderDate', 'scan', '2,400,000'))):
        y, on, ox = 254 + i * 32, i == 2, x + 18 + i * 16
        if on:
            c.rect(left, y, w, 32, 'focus')
            c.rect(left, y, 4, 32, 'accent')
        else:
            c.mesh([(ox - 14, y + 13), (ox - 4, y + 13), (ox - 9, y + 19)], 'muted')
        c.icon(icon, ox, y + 16, 'accent' if on else 'muted')
        n = c.text(ox + 23, y + 16, op, 13, 'text', 'semi')
        c.text(ox + n + 31, y + 16, detail, 12, 'muted')
        c.text(1588, y + 16, read, 13, 'warn' if on else 'muted', 'bold' if on else 'ui', 'RIGHT')
        c.rect(left, y + 31.5, w, 1, 'line')

    y = 374
    n = c.text(x + 4, y, 'Finding', 13, 'accent', 'semi')
    c.rect(x + 4, y + 13, n, 3, 'accent')
    c.text(x + n + 30, y, 'Operator details', 13, 'muted', 'semi')
    c.rect(left, y + 16, w, 1, 'line')
    y += 30
    c.rect(x, y, w - 24, 420, 'card', 5, c.t['edge'])
    c.rect(x, y, 4, 420, 'warn')
    x += 18
    c.text(x, y + 24, 'DATEDIFF on OrderDate prevents an index seek', 14.5, 'text', 'semi')
    n = x
    for value in ('PRED-01', 'Line 16', 'High confidence'):
        n += c.tag(n, y + 50, value) + 8
    c.text(x, y + 80, 'The filter runs on every row because the column is', 13)
    c.text(x, y + 100, 'inside a function.', 13)
    c.text(x, y + 129, 'Evidence', 12, 'muted', 'semi')
    c.cite(x, y + 149, '2,400,000 rows read')
    c.cite(x + 190, y + 149, '8,100 rows returned')
    c.text(x, y + 180, 'Next test', 12, 'muted', 'semi')
    range_test(c, x, y + 193, w - 60)
    n = c.tag(x, y + 265, 'Not verified', 'warn', 'tag_warn')
    c.text(x + n + 10, y + 265, 'Effect on results and speed is unknown.', 13)
    c.text(x, y + 295, 'Risk', 12, 'muted', 'semi')
    c.text(x, y + 315, 'A wrong boundary drops or repeats rows.', 13)
    c.text(x, y + 335, 'Check midnight and NULL.', 13)
    n = c.button(x, y + 386, 'Go to line 16', True)
    c.button(x + n + 10, y + 386, 'Show evidence')
    c.text(1588, 890, OFFLINE, 12, 'muted', align='RIGHT')
    return c


class Sheet:
    """Pane states on one page, three to a row. Each panel names one situation and what the user can do next."""
    W, H = 508, 344

    def __init__(self, name, theme, rows=2):
        height = 36 + rows * (self.H + 28)
        self.c = Canvas(name, 1600, height, theme)
        self.c.text(1581, height - 16, 'Draft mockup with simulated data', 12, 'muted', align='RIGHT')

    def panel(self, index, caption, tags, mode='Offline'):
        c = self.c
        x, y = 19 + index % 3 * (self.W + 19), 14 + index // 3 * (self.H + 28)
        c.text(x, y + 9, f'{index + 1}  {caption}', 14, 'text', 'semi')
        y += 24
        c.rect(x, y, self.W, self.H - 14, 'pane', 0, 'line')
        pane_header(c, x + 1, y + 1, self.W - 2)
        c.rect(x + 1, y + 29, self.W - 2, 32, 'strip')
        n = x + 12 + c.tag(x + 12, y + 45, mode, 'text' if mode == 'Not connected' else 'ok') + 12
        for value, tone in tags:
            n += c.text(n, y + 45, value, 12, tone, 'semi' if tone != 'muted' else 'ui') + 14
        c.rect(x + 1, y + 61, self.W - 2, 1, 'line')
        return x + 20, y + 62

    def lines(self, x, y, *rows, color='muted'):
        for i, value in enumerate(rows):
            self.c.text(x, y + i * 21, value, 13, color)

    def message(self, index, caption, tags, title, rows, action, hint=(), second=None, mode='Offline'):
        x, y = self.panel(index, caption, tags, mode)
        self.c.text(x, y + 38, title, 17, 'text', 'semi')
        self.lines(x, y + 70, *rows)
        y += 82 + 21 * len(rows)
        self.lines(x, y, *hint, color='text')
        y += 21 * len(hint) + (24 if hint else 14)
        n = self.c.button(x, y, action, True)
        if second:
            self.c.button(x + n + 10, y, second)


PLAN = ('DailySales.sqlplan', 'text')


def states(name, theme):
    sheet = Sheet(name, theme)
    c = sheet.c

    x, y = sheet.panel(0, 'Start', [('No script or plan yet', 'muted')])
    c.text(x, y + 38, 'Review a query and its plan', 17, 'text', 'semi')
    sheet.lines(x, y + 70, 'Select a statement in the editor, then add the plan you saved', 'from SSMS. Nothing is executed.')
    n = c.button(x, y + 132, 'Analyze selection', True)
    n += c.button(x + n + 10, y + 132, 'Open plan…') + 10
    c.button(x + n + 10, y + 132, 'Paste plan XML')
    c.text(x, y + 184, 'You can also paste SQL here if the editor selection is unavailable.', 13, 'muted')

    x, y = sheet.panel(1, 'More than one statement', [('StoreReport.sql', 'text'), ('Lines 14–34', 'muted')])
    c.text(x, y + 32, 'Your selection covers three statements', 17, 'text', 'semi')
    for i, (line, code) in enumerate((('14', 'SELECT StoreID, SUM(Amount) AS Sales'), ('27', 'SELECT CustomerID, CustomerName'),
                                      ('32', 'SELECT StoreID, StoreName'))):
        ry = y + 72 + i * 32
        if i == 1:
            c.rect(x - 8, ry - 15, 484, 30, 'focus', 3)
        c.rect(x, ry - 7, 14, 14, 'accent' if i == 1 else 'muted', 7)
        c.rect(x + 1.5, ry - 5.5, 11, 11, 'pane', 5.5)
        if i == 1:
            c.rect(x + 4, ry - 3, 6, 6, 'accent', 3)
        c.text(x + 26, ry, 'Line ' + line, 12.5, 'text', 'semi')
        c.text(x + 84, ry, code, 13, 'text', 'mono')
    n = c.button(x, y + 186, 'Analyze statement', True)
    c.button(x + n + 10, y + 186, 'Analyze all three')

    x, y = sheet.panel(2, 'Loading', [PLAN])
    c.text(x, y + 38, 'Reading the plan', 17, 'text', 'semi')
    c.rect(x, y + 64, 468, 8, 'tag', 4, c.t['edge'])
    c.rect(x + 150, y + 64, 120, 8, 'accent', 4)
    sheet.lines(x, y + 96, '3,120 operators received so far. 1.4 seconds elapsed.', 'You can keep typing in the editor.')
    c.button(x, y + 156, 'Cancel')

    sheet.message(3, 'Canceled', [PLAN, ('Canceled', 'warn')], 'You stopped this review',
                  ('It ran for 1.6 seconds. Incomplete results are not shown.',), 'Review again', second='Open another plan…')

    x, y = sheet.panel(4, 'Estimated plan only', [PLAN, ('Estimated plan', 'warn')])
    c.icon('scan', x, y + 28, 'accent')
    c.text(x + 24, y + 28, 'Index Scan', 15, 'text', 'semi')
    for i, (label, value, source) in enumerate((('Estimated rows', '7,900', 'Estimate'), ('Rows returned', 'Not captured', 'Missing'),
                                                ('Rows read', 'Not captured', 'Missing'))):
        ry, missing = y + 60 + i * 28, source == 'Missing'
        c.text(x, ry, label, 13, 'muted')
        c.text(x + 330, ry, value, 13, 'muted' if missing else 'text', 'ui' if missing else 'semi', 'RIGHT')
        source_tag(c, x + 350, ry, source)
        c.rect(x, ry + 14, 468, 1, 'line')
    sheet.lines(x, y + 160, 'An estimated plan has no actual row counts.', 'Medium confidence. Add an actual plan to confirm the finding.')
    c.button(x, y + 216, 'Open actual plan…', True)

    sheet.message(5, 'No findings', [PLAN, ('Actual plan', 'muted')], 'No rule matched this statement',
                  ('Four predicate checks ran on lines 14–17.', 'This does not prove that the query is fast or correct.'),
                  'Open query plan', ('A saved plan cannot show every cause, such as blocking.',))
    return c


def errors(name, theme):
    """Worker wording follows the stop, refuse and fault messages in docs/worker-protocol.md."""
    sheet = Sheet(name, theme)
    c = sheet.c

    x, y = sheet.panel(0, 'Stale after an edit', [('DailySales.sql', 'text'), ('Edited since review', 'warn')])
    c.rect(x - 8, y + 14, 484, 74, 'tag_warn', 5, c.t['edge'])
    c.text(x + 6, y + 36, 'The script changed at 09:52', 15, 'text', 'semi')
    c.text(x + 6, y + 62, 'These results describe the version reviewed at 09:40.', 13)
    c.text(x, y + 118, 'DATEDIFF on OrderDate prevents an index seek', 14, 'muted', 'semi')
    c.text(x, y + 142, 'Line 16 in the earlier version. Navigation is off until you review again.', 13, 'muted')
    n = c.button(x, y + 184, 'Review again', True)
    c.button(x + n + 10, y + 184, 'Keep earlier results')

    sheet.message(1, 'File too large', [('Warehouse.sqlplan', 'text'), ('Not opened', 'warn')], 'This plan is too large to open safely',
                  ('The file is 31 MiB. The limit is 20 MiB.', 'The file was not opened. Your current review is unchanged.'),
                  'Open another plan…', ('Save the plan for one statement and try again.',))
    sheet.message(2, 'Unreadable plan', [('Pasted plan', 'text'), ('Not opened', 'warn')], 'This plan XML is incomplete',
                  ('Reading stopped at line 812, column 14.', 'Your current review is unchanged.'),
                  'Paste again', ('Copy the whole plan, or save it as a file and open that.',), 'Open plan…')
    sheet.message(3, 'Time limit reached', [PLAN, ('Stopped', 'warn')], 'This review took too long',
                  ('It reached the 30-second limit and was stopped.', 'Incomplete results are not shown.'),
                  'Try again', ('A plan for one statement is faster to review.',))
    sheet.message(4, 'Versions do not match', [('Analysis unavailable', 'warn')], 'The analysis worker does not match',
                  ('This worker supports protocol 1. The host offered 2.', 'Install matching versions.'),
                  'Try again', ('Editing and running queries in SSMS still work.',))
    sheet.message(5, 'Worker stopped', [PLAN, ('Analysis interrupted', 'warn')], 'The analysis worker stopped unexpectedly',
                  ('No result was returned for this review.', 'Editing and running queries in SSMS still work.'),
                  'Restart analysis', ('If it stops again, open a smaller plan.',))
    return c


# R2, verified rewrites. The thresholds, names and measurements are simulated.
CURRENT = [[('SELECT ', 'kw'), ('StoreID, ', 'text'), ('SUM', 'fn'), ('(Amount) ', 'text'), ('AS ', 'kw'), ('Sales', 'text')],
           [('FROM ', 'kw'), ('dbo.Orders', 'text')],
           [('WHERE ', 'kw'), ('DATEDIFF', 'fn'), ('(day, OrderDate, @Day) = 0', 'text')],
           [('GROUP BY ', 'kw'), ('StoreID;', 'text')]]
HALF_OPEN = CURRENT[:2] + [[('WHERE ', 'kw'), ('OrderDate >= @Day', 'text')],
                           [('  AND ', 'kw'), ('OrderDate < ', 'text'), ('DATEADD', 'fn'), ('(day, 1, @Day)', 'text')], CURRENT[3]]
CLOSED = CURRENT[:2] + [[('WHERE ', 'kw'), ('OrderDate ', 'text'), ('BETWEEN ', 'kw'), ('@Day', 'text')],
                        [('  AND ', 'kw'), ('DATEADD', 'fn'), ('(day, 1, @Day)', 'text')], CURRENT[3]]
ORDER = ('A, B', 'B, A', 'A, B', 'B, A', 'A, B')
# Five measured runs per version on the common day: CPU ms, elapsed ms and logical reads in pages.
RUNS_A = ((718, 724, 720, 731, 715), (749, 761, 752, 768, 744), (13480,) * 5)
RUNS_B = ((121, 118, 120, 124, 119), (131, 126, 129, 137, 127), (52,) * 5)
GOAL = 0.20  # Placeholder. The product threshold is still undecided.
DAYS = (('Empty day', '26 Nov 2026', 0, 709, 1), ('Common day', '18 Dec 2026', 100, statistics.median(RUNS_A[0]), statistics.median(RUNS_B[0])),
        ('High-volume day', '27 Nov 2026', 100, 846, 174))
SAME, DIFFERENT = ('ok', 'Same'), ('bad', 'Different')
TESTED, NOT_TESTED, REMOVED = ('ok', 'Tested'), ('open', 'Not tested'), ('same', 'Removed')
# Edge cases for DailySales, from the approved list in docs/diagnostics/rewrite-checks.md: name, tested days, why it is suggested.
# A case without days was removed, because version B cannot add a day to 31 Dec 9999. PRD page 13 asks for a guard.
CASES = (('Empty day', '26 Nov', 'Always included'), ('First and last moment of the day', '27 Nov', 'Date filter'),
         ('Next midnight', '26, 27 Nov', 'Date filter'), ('NULL amount', '27 Nov', 'Amount allows NULL'),
         ('Duplicate orders', '27 Nov', 'Always included'), ('Last possible date', None, 'Version B adds a day'))
CASES_TESTED = sum(1 for _, days, _ in CASES if days)
CASES_REMOVED = len(CASES) - CASES_TESTED
REASON = 'DailySales will reject this date before the query runs.'


def change(a, b):
    """Describe the change without rounding a gain up."""
    share = abs(a - b) / a * 100
    return f'{math.floor(share)}% ' + ('lower' if b < a else 'higher')


def outcome(c, x, y, result, size=12.5):
    kind, words = result
    if kind:
        c.status(kind, x + 7, y, 7)
    c.text(x + (21 if kind else 0), y, words, size, 'text' if kind else 'muted', 'semi' if kind else 'ui')


def verify(name, theme, rewrite, verdict, summary, limit, results, selected):
    """The Verify page. Correct results come first. Timing is compared only after every result matches."""
    passed = verdict[0] == 'ok'
    c = Canvas(name, 1600, 1070, theme)
    window(c, 'DailySales-rewrite.sql', rewrite, 1, 116, others=('DailySales.sql',), status='Editor not connected')
    body = pane(c, 182, (('Target', 'sqllab-2022, SalesLab'), ('Login', 'bench_reader, read-only'), ('Data', 'Copy of 19 Dec 2026'),
                         ('Finished', '21 Dec 2026 14:32 UTC−05:00')), ('Query plan', 'Findings (1)', 'Verify'), 2,
                'Test lab', 'Test connection closed', ('Change test…', 'Run again…'))

    c.rect(16, body + 12, 1568, 90, 'tag_' + verdict[0], 5, verdict[0])
    c.rect(16, body + 12, 5, 90, verdict[0])
    c.status(verdict[0], 52, body + 57, 17)
    c.text(86, body + 38, verdict[1], 20, 'text', 'semi')
    c.text(86, body + 63, summary, 13.5)
    c.text(86, body + 84, limit, 12.5)
    n = width_of('View test record', 12.5, 'semi') + 26
    c.button(1568 - n, body + 57, 'View test record')

    # Both versions, then the conditions that make the comparison repeatable.
    top = body + 128
    for letter, title, source, lines, y in (('A', 'Current version', 'DailySales.sql, lines 14–17', CURRENT, top),
                                            ('B', 'Your rewrite', 'DailySales-rewrite.sql, lines 1–5', rewrite, top + 122)):
        c.tag(16, y, letter, size=12)
        n = c.text(48, y, title, 13.5, 'text', 'semi')
        c.text(60 + n, y, source, 12, 'muted')
        c.rect(16, y + 14, 492, 16 + len(lines) * 18, 'strip', 4, c.t['edge'] or 'line')
        for i, parts in enumerate(lines):
            c.code(30, y + 31 + i * 18, parts, 13)
    y = top + 270
    c.text(16, y, 'Test conditions', 13.5, 'text', 'semi')
    for i, (label, value) in enumerate((('Server', 'SQL Server 2022, compatibility level 160'), ('Isolation', 'Read committed, same settings for A and B'),
                                        ('Cache', 'Warm. No cache was cleared.'), ('Runs', '1 warm-up and 5 measured per version and day'),
                                        ('Limits', '30 seconds, 10,000 rows and 10 MiB per run'), ('Speed target', f'Median CPU time at least {GOAL:.0%} lower'))):
        c.text(16, y + 25 + i * 22, label, 12.5, 'muted')
        c.text(116, y + 25 + i * 22, value, 12.5)
    c.rect(532, body + 116, 1, c.h - 24 - body - 116, 'line')

    # Every tested day stands on its own. The days are never averaged together.
    x = 556
    heads = ((0, 'Tested day', 'LEFT'), (150, '@Day', 'LEFT'), (328, 'Rows A', 'RIGHT'), (396, 'Rows B', 'RIGHT'), (430, 'Results', 'LEFT'),
             (560, 'Pairs', 'LEFT'), (742, 'Median CPU, A', 'RIGHT'), (862, 'Median CPU, B', 'RIGHT'), (892, 'Change', 'LEFT'))
    c.rect(x - 12, top - 12, 1040, 26, 'strip')
    for dx, label, align in heads:
        c.text(x + dx, top + 1, label, 12, 'muted', 'semi', align)
    for i, ((day, date, rows, cpu_a, cpu_b), (rows_b, result)) in enumerate(zip(DAYS, results)):
        y, on = top + 29 + i * 30, i == selected
        if on:
            c.rect(x - 12, y - 15, 1040, 30, 'focus')
            c.rect(x - 12, y - 15, 4, 30, 'accent')
        c.text(x, y, day, 13, 'text', 'semi')
        c.text(x + 150, y, date, 13)
        c.text(x + 328, y, f'{rows:,}', 13, align='RIGHT')
        c.text(x + 396, y, f'{rows_b:,}', 13, align='RIGHT')
        outcome(c, x + 430, y, result, 13)
        c.text(x + 560, y, '5 of 5', 13)
        if passed:
            c.text(x + 742, y, f'{cpu_a:,} ms', 13, align='RIGHT')
            c.text(x + 862, y, f'{cpu_b:,} ms', 13, align='RIGHT')
            c.text(x + 892, y, change(cpu_a, cpu_b), 13, 'text', 'semi')
        else:
            c.text(x + 742, y, 'Not compared', 13, 'text' if on else 'muted', align='RIGHT')
            c.text(x + 862, y, 'Not compared', 13, 'text' if on else 'muted', align='RIGHT')
            c.text(x + 892, y, 'Not compared', 13, 'text' if on else 'muted')
        c.rect(x - 12, y + 14.5, 1040, 1, 'line')
    return c, x, top + 146


def checks(c, x, y, day, rows):
    c.text(x, y, '1  Are the results the same?', 14.5, 'text', 'semi')
    c.text(x, y + 22, day, 12.5, 'muted')
    for right, label in ((200, 'A'), (262, 'B')):
        c.text(x + right, y + 46, label, 12, 'muted', 'semi', 'RIGHT')
    c.rect(x, y + 57, 372, 1, 'line')
    for i, (label, a, b, result) in enumerate(rows):
        ry = y + 72 + i * 28
        c.text(x, ry, label, 13, 'muted')
        c.text(x + 200, ry, a, 13, align='RIGHT')
        c.text(x + 262, ry, b, 13, align='RIGHT')
        outcome(c, x + 282, ry, result)
        c.rect(x, ry + 14, 372, 1, 'line')
    return y + 72 + len(rows) * 28


def cases(c, x, y):
    """Which required cases the test data covered. A day's result cannot be split by case, so this never says Same or Different."""
    c.text(x, y, 'Edge cases for this query', 13.5, 'text', 'semi')
    c.text(x + 206, y, 'Tested on', 12, 'muted', 'semi')
    c.rect(x, y + 13, 372, 1, 'line')
    for i, (label, days, _) in enumerate(CASES):
        ry = y + 26 + i * 24
        c.text(x, ry, label, 13, 'muted')
        c.text(x + 206, ry, days or '', 13)
        outcome(c, x + 282, ry, TESTED if days else REMOVED)
        c.rect(x, ry + 12, 372, 1, 'line')
    c.text(x, y + 28 + len(CASES) * 24, 'Your reason: ' + REASON, 12.5, 'muted')


def runs(c, x, y, day):
    """One row per pair: both runs on one CPU scale beside the raw values, so the plot and table cannot disagree.

    A uses 'gutter' because 'muted' is too close to the accent. The marker shapes differ as well.
    """
    c.text(x, y, '2  Is the rewrite faster?', 14.5, 'text', 'semi')
    c.text(x, y + 22, day + '. Measured runs only.', 12.5, 'muted')
    left, width, most = 92, 226, 800
    at = lambda ms: x + left + ms / most * width
    columns = ((374, RUNS_A[0]), (422, RUNS_B[0]), (482, RUNS_A[1]), (530, RUNS_B[1]), (594, RUNS_A[2]), (632, RUNS_B[2]))
    for right, label in ((422, 'CPU, ms'), (530, 'Elapsed, ms'), (632, 'Reads, pages')):
        c.text(x + right, y + 44, label, 12, 'muted', 'semi', 'RIGHT')
    c.text(x, y + 62, 'Pair', 12, 'muted', 'semi')
    c.text(x + 36, y + 62, 'Order', 12, 'muted', 'semi')
    c.text(x + left, y + 44, 'CPU time, ms', 12, 'muted', 'semi')
    for i, (right, _) in enumerate(columns):
        c.text(x + right, y + 62, 'AB'[i % 2], 12, 'muted', 'semi', 'RIGHT')
    first, step = y + 86, 25
    for ms in range(0, most + 1, 200):
        c.text(at(ms), y + 62, str(ms), 11, 'muted', align='CENTER')
        c.rect(at(ms), y + 72, 1, step * 5 + 2, 'line')
    goal = statistics.median(RUNS_A[0]) * (1 - GOAL)
    for dash in range(int((step * 5 + 14) / 10)):
        c.stroke(at(goal), y + 72 + dash * 10, at(goal), y + 78 + dash * 10, 'muted', 1.5)
    c.rect(x, y + 72, 632, 1, 'line')
    for i, order in enumerate(ORDER):
        ry = first + i * step
        c.text(x + 2, ry, str(i + 1), 13)
        c.text(x + 36, ry, order, 13)
        a, b = at(RUNS_A[0][i]), at(RUNS_B[0][i])
        c.rect(a - 6.5, ry - 6.5, 13, 13, 'pane')
        c.rect(a - 4.5, ry - 4.5, 9, 9, 'gutter')
        c.rect(b - 7, ry - 7, 14, 14, 'pane', 7)
        c.rect(b - 5, ry - 5, 10, 10, 'accent', 5)
        for right, values in columns:
            c.text(x + right, ry, f'{values[i]:,}', 13, align='RIGHT')
    end = first + 5 * step
    c.text(at(goal) - 4, end + 6, f'Speed target {goal:.0f} ms', 12, 'text', align='CENTER')
    c.rect(x + 466, y - 4.5, 9, 9, 'gutter')
    c.text(x + 482, y, 'A, current', 12)
    c.rect(x + 556, y - 5, 10, 10, 'accent', 5)
    c.text(x + 573, y, 'B, rewrite', 12)
    c.rect(x, end + 16, 632, 1, 'line')
    for i, (label, value) in enumerate((('Median', statistics.median), ('Mean', statistics.mean), ('Lowest', min), ('Highest', max))):
        ry = end + 29 + i * 19
        c.text(x, ry, label, 12.5, 'text' if i == 0 else 'muted', 'semi')
        for right, values in columns:
            c.text(x + right, ry, f'{value(values):,.0f}', 12.5, 'text', 'semi' if i == 0 else 'ui', 'RIGHT')
    c.rect(x, end + 97, 632, 1, 'line')
    c.text(x, end + 113, 'Both versions wrote 0 pages and used a 1 MiB memory grant. Nothing spilled to disk.', 12.5)
    c.text(x, end + 132, 'The 95th percentile is not shown. It needs 100 complete runs, and there are 5 per version.', 12.5, 'muted')


def verified(name, theme):
    least = min(math.floor((a - b) / a * 100) for _, _, _, a, b in DAYS)
    c, x, y = verify(name, theme, HALF_OPEN, ('ok', f'Correct and faster on all {len(DAYS)} tested days'),
                     f'Results match on all 3 days, and all {CASES_TESTED} required edge cases were tested. Median CPU time is at least {least}% lower '
                     f'on each day. The target was {GOAL:.0%}, set before the runs.',
                     f'You removed {CASES_REMOVED} edge case. Other dates could still give different results. This does not predict how long the whole refresh will take.',
                     ((0, SAME), (100, SAME), (100, SAME)), 1)
    day = 'Common day, 18 Dec 2026'
    end = checks(c, x, y, day, (('Columns and types', '2', '2', SAME), ('Rows', '100', '100', SAME), ('NULL values', '0', '0', SAME),
                                ('Duplicate rows', '0', '0', SAME), ('Values', '200', '200', SAME), ('Row order', '', '', (None, 'Not compared'))))
    c.text(x, end + 6, 'Every value was compared. Nothing was cut off.', 12.5)
    c.text(x, end + 26, 'Order is ignored because the query has no ORDER BY.', 12.5, 'muted')
    cases(c, x, end + 58)
    c.rect(x + 384, y - 12, 1, c.h - 24 - y + 12, 'line')
    runs(c, x + 396, y, day)
    return c


def refused(name, theme):
    c, x, y = verify(name, theme, CLOSED, ('bad', 'Wrong result'),
                     'Your rewrite returns different data on 2 of 3 days. Do not use it.',
                     'Both days that differ have orders at the next midnight. The common day has none, so testing only that day would have missed the error.',
                     ((3, DIFFERENT), (100, SAME), (100, DIFFERENT)), 0)
    day = 'Empty day, 26 Nov 2026'
    end = checks(c, x, y, day, (('Columns and types', '2', '2', SAME), ('Rows', '0', '3', DIFFERENT), ('NULL values', '0', '0', SAME),
                                ('Duplicate rows', '0', '0', SAME), ('Values', '0', '6', DIFFERENT), ('Row order', '', '', (None, 'Not compared'))))
    c.text(x, end + 6, 'Every value was compared. Nothing was cut off.', 12.5)
    c.text(x, end + 26, 'Order is ignored because the query has no ORDER BY.', 12.5, 'muted')
    cases(c, x, end + 58)
    c.rect(x + 384, y - 12, 1, c.h - 24 - y + 12, 'line')
    x += 396
    c.text(x, y, 'What is different?', 14.5, 'text', 'semi')
    c.text(x, y + 22, day + '. 3 rows appear only in version B.', 12.5, 'muted')
    for dx, label, align in ((0, 'StoreID', 'LEFT'), (270, 'Sales, A', 'RIGHT'), (420, 'Sales, B', 'RIGHT'), (450, 'Difference', 'LEFT')):
        c.text(x + dx, y + 46, label, 12, 'muted', 'semi', align)
    c.rect(x, y + 57, 632, 1, 'line')
    for i, (store, value) in enumerate((('12', '84.50'), ('47', '312.00'), ('63', '45.25'))):
        ry = y + 72 + i * 28
        c.text(x, ry, store, 13)
        c.text(x + 270, ry, 'No row', 13, 'muted', align='RIGHT')
        c.text(x + 420, ry, value, 13, 'text', 'semi', 'RIGHT')
        outcome(c, x + 450, ry, ('bad', 'Extra row in B'))
        c.rect(x, ry + 14, 632, 1, 'line')
    c.text(x, y + 168, 'These values stay in memory. The audit record leaves them out.', 12.5, 'muted')
    c.text(x, y + 208, '2  Is the rewrite faster?', 14.5, 'text', 'semi')
    c.text(x, y + 233, 'Not compared on any day. A wrong result cannot count as faster.', 13)
    c.text(x, y + 254, 'All 30 measured runs are kept in the test record.', 13, 'muted')
    n = c.button(x, y + 292, 'Open your rewrite', True)
    c.button(x + n + 10, y + 292, 'Show the high-volume day')
    return c


def verify_states(name, theme):
    sheet = Sheet(name, theme, 4)
    c = sheet.c
    lab, script = ('sqllab-2022, SalesLab', 'text'), ('DailySales-rewrite.sql', 'text')

    def facts(x, y, rows, step=23):
        for i, (label, value) in enumerate(rows):
            c.text(x, y + i * step, label, 13, 'muted')
            c.text(x + 92, y + i * step, value, 13)

    def headline(x, y, kind, title):
        c.status(kind, x + 11, y + 34, 11)
        c.text(x + 32, y + 34, title, 17, 'text', 'semi')

    x, y = sheet.panel(0, 'Choose two versions', [('No test target yet', 'muted')], 'Not connected')
    c.text(x, y + 34, 'Compare your rewrite with the original', 17, 'text', 'semi')
    facts(x, y + 68, (('Version A', 'DailySales.sql, lines 14–17'), ('Version B', 'DailySales-rewrite.sql, lines 1–5'),
                      ('Days', '26 Nov, 27 Nov and 18 Dec 2026')))
    sheet.lines(x, y + 152, 'You write version B. Query Analyzer only tests it.', 'Include an empty day and a busy day.')
    c.button(x, y + 214, 'Choose test target…', True)

    x, y = sheet.panel(1, 'Confirm the edge cases', [lab], 'Test lab')
    c.text(x, y + 30, 'These cases must be tested', 17, 'text', 'semi')
    c.text(x, y + 56, 'Suggested from both versions. You confirm the list.', 13, 'muted')
    for i, (label, _, why) in enumerate(CASES):
        ry = y + 82 + i * 21
        c.rect(x, ry - 7, 14, 14, 'accent', 3)
        c.stroke(x + 3.4, ry + 0.2, x + 6, ry + 2.9, 'accent_text', 1.7)
        c.stroke(x + 5.6, ry + 2.9, x + 10.6, ry - 2.8, 'accent_text', 1.7)
        c.text(x + 24, ry, label, 13)
        c.text(x + 270, ry, why, 13, 'muted')
    c.text(x, y + 211, 'Clear a box to remove a case. You must give a reason.', 13, 'muted')
    n = c.button(x, y + 242, f'Confirm {len(CASES)} cases', True)
    c.button(x + n + 10, y + 242, 'Add a case…')

    x, y = sheet.panel(2, 'Remove an edge case', [lab], 'Test lab')
    c.text(x, y + 38, 'Remove “Last possible date”?', 17, 'text', 'semi')
    sheet.lines(x, y + 70, 'Version B adds a day, so it fails for 31 Dec 9999. Version A does not.')
    c.text(x, y + 104, 'Reason (required)', 13, 'text', 'semi')
    c.rect(x, y + 118, 468, 30, 'pane', 3, 'muted')
    c.text(x + 10, y + 133, REASON, 13)
    c.text(x, y + 170, 'The result will show the removed case and your reason.', 13, 'muted')
    n = c.button(x, y + 206, 'Remove case', True)
    c.button(x + n + 10, y + 206, 'Keep it')

    x, y = sheet.panel(3, 'Review before running', [lab], 'Test lab')
    c.text(x, y + 30, 'Nothing has run yet', 17, 'text', 'semi')
    facts(x, y + 57, (('Target', 'sqllab-2022, SalesLab. Approved test copy.'), ('Login', 'bench_reader, read-only'),
                      ('Edge cases', f'{CASES_TESTED} to test, {CASES_REMOVED} removed. One read-only row check each.'),
                      ('Runs', '36 in total: 6 warm-ups and 30 measured'), ('Order', 'Pairs alternate: A then B, B then A'),
                      ('Limits', '30 seconds, 10,000 rows and 10 MiB per run'),
                      ('Speed target', 'Median CPU time at least 20% lower')), 21)
    c.text(x, y + 207, 'No cache is cleared. Both versions only read data.', 13, 'muted')
    n = c.button(x, y + 240, f'Run {36 + CASES_TESTED} queries', True)
    c.button(x + n + 10, y + 240, 'Change test…')

    x, y = sheet.panel(4, 'Running', [lab, ('Pair 3 of 5', 'text')], 'Test lab')
    c.text(x, y + 38, 'Testing the common day', 17, 'text', 'semi')
    c.rect(x, y + 64, 468, 8, 'tag', 4, c.t['edge'])
    c.rect(x, y + 64, 234, 8, 'accent', 4)
    sheet.lines(x, y + 96, f'All {CASES_TESTED} edge cases have matching rows.', '18 of 36 runs finished. 8 seconds elapsed.', 'Pair 3 runs A then B. Pair 4 runs B then A.',
                'Limits: 30 seconds, 10,000 rows and 10 MiB per run.', 'You can keep typing in the editor.')
    c.button(x, y + 221, 'Stop')

    x, y = sheet.panel(5, 'Stop not confirmed', [lab, ('Server not confirmed', 'warn')], 'Test lab')
    headline(x, y, 'open', 'You stopped this test')
    sheet.lines(x, y + 70, 'No more runs will start.', 'The server has not confirmed that the last query ended.')
    c.text(x, y + 124, 'An incomplete test cannot approve a rewrite.', 13)
    n = c.button(x, y + 166, 'Check server again', True)
    c.button(x + n + 10, y + 166, 'Close test connection')

    x, y = sheet.panel(6, 'Correct, not faster', [lab, ('Finished', 'muted')], 'Test lab')
    headline(x, y, 'same', 'Correct, not faster')
    c.text(x, y + 66, f'Results match on all 3 tested days. All {CASES_TESTED} edge cases were tested.', 13, 'muted')
    for dx, label, align in ((0, 'Median CPU time', 'LEFT'), (230, 'A', 'RIGHT'), (320, 'B', 'RIGHT'), (350, 'Change', 'LEFT')):
        c.text(x + dx, y + 94, label, 12, 'muted', 'semi', align)
    for i, (day, a, b) in enumerate((('Empty day', 709, 701), ('Common day', 720, 689), ('High-volume day', 846, 855))):
        ry = y + 118 + i * 25
        c.rect(x, ry - 12.5, 468, 1, 'line')
        c.text(x, ry, day, 13)
        c.text(x + 230, ry, f'{a} ms', 13, align='RIGHT')
        c.text(x + 320, ry, f'{b} ms', 13, align='RIGHT')
        c.text(x + 350, ry, change(a, b), 13, 'text', 'semi')
    c.text(x, y + 196, 'The speed target was 20% lower.', 13, 'muted')
    c.button(x, y + 230, 'View test record')

    x, y = sheet.panel(7, 'Wrong result: duplicates', [lab, ('Wrong result', 'bad')], 'Test lab')
    headline(x, y, 'bad', 'Wrong result')
    c.text(x, y + 66, 'Your rewrite returns some rows twice. Do not use it.', 13, 'muted')
    for right, label in ((230, 'A'), (320, 'B')):
        c.text(x + right, y + 94, label, 12, 'muted', 'semi', 'RIGHT')
    for i, (label, a, b, result) in enumerate((('Unique rows', '1,240', '1,240', SAME), ('Duplicate rows', '0', '37', DIFFERENT), ('Total rows', '1,240', '1,277', DIFFERENT))):
        ry = y + 118 + i * 25
        c.rect(x, ry - 12.5, 468, 1, 'line')
        c.text(x, ry, label, 13)
        c.text(x + 230, ry, a, 13, align='RIGHT')
        c.text(x + 320, ry, b, 13, align='RIGHT')
        outcome(c, x + 350, ry, result, 13)
    c.text(x, y + 196, 'Speed is not compared.', 13, 'muted')
    c.button(x, y + 230, 'Show repeated rows', True)

    x, y = sheet.panel(8, 'Inconclusive: failed runs', [lab, ('2 failed pairs', 'warn')], 'Test lab')
    headline(x, y, 'open', 'Inconclusive')
    c.text(x, y + 66, 'Only 3 of 5 pairs finished on the common day.', 13, 'muted')
    for i, failed in enumerate((False, True, False, True, False)):
        cx = x + i * 94
        c.rect(cx, y + 84, 86, 46, 'strip', 4, 'line')
        c.text(cx + 10, y + 98, f'Pair {i + 1}', 12, 'muted', 'semi')
        c.status('bad' if failed else 'ok', cx + 16, y + 117, 6)
        c.text(cx + 28, y + 117, 'Timed out' if failed else 'Finished', 11)
    sheet.lines(x, y + 154, 'Version A went over the 30-second limit in pairs 2 and 4.', 'These count as failed runs. All 5 pairs are required.')
    n = c.button(x, y + 216, 'Run again…', True)
    c.button(x + n + 10, y + 216, 'Show failed runs')

    x, y = sheet.panel(9, 'Inconclusive: edge case not tested', [lab, ('1 case not tested', 'warn')], 'Test lab')
    headline(x, y, 'open', 'Inconclusive')
    c.text(x, y + 66, 'Results match on all 3 tested days, but 1 edge case was not tested.', 13, 'muted')
    for i, (label, result) in enumerate((('Next midnight', NOT_TESTED), (f'The other {CASES_TESTED - 1} cases', TESTED))):
        ry = y + 94 + i * 25
        c.rect(x, ry - 12.5, 468, 1, 'line')
        c.text(x, ry, label, 13)
        outcome(c, x + 350, ry, result, 13)
    c.rect(x, y + 131.5, 468, 1, 'line')
    sheet.lines(x, y + 154, 'No order in the test data falls on the midnight after a tested day.', 'A rewrite that also counts that midnight could still match here.')
    n = c.button(x, y + 216, 'Choose another day…', True)
    c.button(x + n + 10, y + 216, 'Show edge cases')

    sheet.message(10, 'Write blocked', [script, ('Blocked', 'warn')], 'This test cannot run',
                  ('Version B uses SELECT INTO on line 2, which creates a table.', 'Nothing was sent to the server.'),
                  'Go to line 2', ('Each version must be one query that only reads data.',), mode='Not connected')
    sheet.message(11, 'Target refused', [('sales-prod', 'text'), ('Not approved', 'warn')], 'This is not an approved test target',
                  ('Tests run only on isolated copies on the approved list.', 'No query was sent to this server.'),
                  'Choose test target…', ('Ask the owner of the test lab to add a target.',), mode='Not connected')
    return c


calibrate()
FIGURES = (('mvp-review-light', review, LIGHT), ('mvp-review-dark', review, DARK), ('mvp-review-contrast', review, CONTRAST),
           ('mvp-findings', findings, LIGHT), ('mvp-narrow', narrow, DARK), ('mvp-states', states, LIGHT), ('mvp-errors', errors, LIGHT),
           ('r2-verify-pass', verified, LIGHT), ('r2-verify-wrong', refused, DARK), ('r2-verify-states', verify_states, LIGHT))
for name, draw, theme in FIGURES:
    figure = draw(name, theme)
    figure.scene.render.filepath = str(OUT / (name + '.png'))
    if not ONLY or name in ONLY:
        bpy.ops.render.render(write_still=True, scene=figure.scene.name)
    figure.scene.render.filepath = f'//../{name}.png'
bpy.context.window.scene = bpy.data.scenes['mvp-review-light']
bpy.data.scenes.remove(bpy.data.scenes['Scene'])
bpy.context.preferences.filepaths.save_version = 0
# Blender also saves the last folder of its file browser, which would reveal the user name.
for area in (area for screen in bpy.data.screens for area in screen.areas):
    for space in area.spaces:
        if space.type == 'FILE_BROWSER' and space.params:
            # Filled first, because a shorter value leaves the end of the old one in the file.
            space.params.directory = b'/' * 1000
            space.params.directory = b'//'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'source' / 'mvp-mockups.blend'), compress=True, relative_remap=True)
