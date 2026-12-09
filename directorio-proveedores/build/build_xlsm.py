#!/usr/bin/env python3
"""
Genera Directorio_Proveedores.xlsm (interfaz + base de datos + proyecto VBA).

Uso:  python3 build_xlsm.py [ruta_salida.xlsm] [--demo]
  --demo  rellena la base con datos de ejemplo (solo para pruebas/capturas)
"""
import os
import re
import shutil
import sys
import tempfile
import zipfile

import xlsxwriter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vba_project import build_vba_project  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VBA_DIR = os.path.join(ROOT, 'vba')

# ---- Paleta ----
NAVY, NAVY2 = '#0A2342', '#12305A'
BLUE = '#1F5FAE'
TURQ, TURQ_D, TURQ_L = '#17B8A6', '#0E9F8E', '#CDF3EE'
BG, WHITE, INPUT_BG = '#E8EEF5', '#FFFFFF', '#F3F7FC'
GRAY, LINE = '#5B6B7C', '#D5DEE9'
RED, SLATE = '#B8433A', '#5B7186'
FONT = 'Segoe UI'

MAX_PROV = 50
DB_FIRST, DB_LAST = 4, 4 + MAX_PROV - 1          # filas 4..53
COUNT_F = "COUNTA('BASE DE DATOS'!$A$%d:$A$%d)" % (DB_FIRST, DB_LAST)

# (texto, fila 0-idx, col 0-idx, color, macro)
BUTTONS = [
    ('AGREGAR',     12, 1, TURQ_D, 'AgregarProveedor'),
    ('EDITAR',      12, 2, BLUE,   'EditarProveedor'),
    ('ELIMINAR',    12, 3, RED,    'EliminarProveedor'),
    ('BUSCAR',      20, 1, BLUE,   'BuscarProveedor'),
    ('ORDENAR A-Z', 20, 2, NAVY,   'OrdenarProveedores'),
    ('LIMPIAR',     20, 3, SLATE,  'LimpiarPantalla'),
]

DEMO = [('Distribuidora Andina S.A.', '0991234567'), ('Ferretería El Tornillo', '022345678'),
        ('Comercial Pacífico', '+593 98 765 4321'), ('Alimentos del Valle', '0987001122'),
        ('Papelería Central', '042233445')]


def read_vba(name):
    with open(os.path.join(VBA_DIR, name), encoding='utf-8') as f:
        return f.read()


def build(out_path, demo=False):
    tmp = tempfile.mkdtemp()
    try:
        vba_bin = os.path.join(tmp, 'vbaProject.bin')
        with open(vba_bin, 'wb') as f:
            f.write(build_vba_project([
                dict(name='ThisWorkbook', kind='workbook', code=read_vba('ThisWorkbook.cls')),
                dict(name='shSistema', kind='sheet', code=read_vba('shSistema.cls')),
                dict(name='shBaseDatos', kind='sheet', code=read_vba('shBaseDatos.cls')),
                dict(name='modDirectorio', kind='std', code=read_vba('modDirectorio.bas')),
            ]))
        raw = os.path.join(tmp, 'raw.xlsm')
        make_workbook(raw, vba_bin, demo)
        patch_shapes(raw, out_path)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def make_workbook(path, vba_bin, demo):
    wb = xlsxwriter.Workbook(path)
    wb.set_properties({'title': 'Directorio de Proveedores',
                       'subject': 'Sistema de gestión de proveedores',
                       'author': 'Directorio de Proveedores',
                       'comments': 'Sistema con macros VBA. Capacidad: %d proveedores.' % MAX_PROV})
    wb.add_vba_project(vba_bin)
    wb.set_vba_name('ThisWorkbook')

    ws = wb.add_worksheet('SISTEMA')
    db = wb.add_worksheet('BASE DE DATOS')
    ws.set_vba_name('shSistema')
    db.set_vba_name('shBaseDatos')
    ws.set_tab_color(NAVY)
    db.set_tab_color(TURQ)

    def F(**kw):
        base = {'font_name': FONT, 'font_size': 10, 'valign': 'vcenter'}
        base.update(kw)
        return wb.add_format(base)

    # ------------------------------------------------------------ SISTEMA
    ws.hide_gridlines(2)
    ws.hide_row_col_headers()
    ws.set_zoom(100)
    ws.activate()

    widths = {'A': 2.5, 'B': 19, 'C': 19, 'D': 19, 'E': 2.5, 'F': 8, 'G': 40, 'H': 21, 'I': 2.5}
    bg = F(bg_color=BG)
    for col, w in widths.items():
        ws.set_column('%s:%s' % (col, col), w, bg)
    ws.set_column('J:XFD', 9, bg)
    heights = {1: 10, 2: 38, 3: 22, 4: 5, 5: 14, 6: 26, 7: 20, 8: 34, 9: 20, 10: 34, 11: 34,
               12: 10, 29: 10, 30: 18}
    for r in range(13, 29):
        heights[r] = 22
    for r, h in heights.items():
        ws.set_row(r - 1, h)

    navy = F(bg_color=NAVY)
    for r in (1, 2, 3):
        for c in range(0, 9):
            ws.write_blank(r - 1, c, None, navy)
    stripe = F(bg_color=TURQ)
    for c in range(0, 9):
        ws.write_blank(3, c, None, stripe)

    ws.merge_range('B2:G2', 'DIRECTORIO DE PROVEEDORES',
                   F(bg_color=NAVY, font_size=24, bold=True, font_color=WHITE, indent=1))
    ws.merge_range('B3:G3', 'Sistema de gestión  ·  Agregar  ·  Buscar  ·  Editar  ·  Eliminar  ·  Ordenar',
                   F(bg_color=NAVY, font_size=10, font_color='#7FE3D6', indent=1))
    cnt = F(bg_color=NAVY, font_size=22, bold=True, font_color='#5FE0D0', align='right', indent=1)
    ws.write_formula('H2', '=%s&" / %d"' % (COUNT_F, MAX_PROV), cnt,
                     '%d / %d' % (len(DEMO) if demo else 0, MAX_PROV))
    ws.write('H3', 'PROVEEDORES REGISTRADOS',
             F(bg_color=NAVY, font_size=7.5, bold=True, font_color='#7FE3D6', align='right', indent=1))

    white = F(bg_color=WHITE)
    for r in range(6, 28):
        for c in (1, 2, 3, 5, 6, 7):
            ws.write_blank(r, c, None, white)

    head = F(bg_color=BLUE, font_color=WHITE, bold=True, font_size=11, indent=1)
    ws.merge_range('B6:D6', 'GESTIÓN DE PROVEEDORES', head)
    ws.merge_range('F6:H6', 'RESULTADO DE LA BÚSQUEDA', head)
    ws.merge_range('B16:D16', 'BUSCADOR DE PROVEEDORES', head)
    ws.merge_range('B24:D24', 'ESTADO DEL DIRECTORIO', head)

    label = F(bg_color=WHITE, font_size=8, bold=True, font_color=GRAY, indent=1, valign='bottom')
    inp = dict(bg_color=INPUT_BG, font_size=13, font_color=NAVY, border=1, border_color='#9DB7D5',
               indent=1, num_format='@', locked=False)
    ws.merge_range('B7:D7', 'NOMBRE DEL PROVEEDOR', label)
    ws.merge_range('B8:D8', '', F(**inp))
    ws.merge_range('B9:D9', 'NÚMERO DE TELÉFONO', label)
    ws.merge_range('B10:D10', '', F(**inp))
    ws.merge_range('B11:D11', 2 if demo else 0, F(bg_color=WHITE, font_size=9, italic=True, font_color=BLUE,
                                   align='center', text_wrap=True,
                                   num_format='"Registro seleccionado:  N° "0;;"Ningún registro seleccionado"'))
    ws.merge_range('B17:D17', 'NOMBRE COMPLETO O PARTE DEL NOMBRE', label)
    ws.merge_range('B18:D19', '', F(**dict(inp, locked=False)))

    # tarjeta de resultado
    big_name = F(bg_color=WHITE, font_size=19, bold=True, font_color=NAVY, indent=1)
    big_tel = F(bg_color=WHITE, font_size=19, bold=True, font_color=TURQ_D, indent=1, num_format='@')
    ws.merge_range('F7:H7', 'NOMBRE DEL PROVEEDOR', label)
    ws.merge_range('F8:H8', DEMO[1][0] if demo else '—', big_name)
    ws.merge_range('F9:H9', 'NÚMERO DE TELÉFONO', label)
    ws.merge_range('F10:H10', DEMO[1][1] if demo else '—', big_tel)
    ws.merge_range('F11:H11', 'Listo. Escriba un nombre en el buscador o complete el formulario.',
                   F(bg_color=WHITE, font_size=9, bold=True, font_color=BLUE, indent=1, text_wrap=True))

    # tabla de resultados
    th_c = F(bg_color=NAVY, font_color=WHITE, bold=True, font_size=9, align='center')
    th_l = F(bg_color=NAVY, font_color=WHITE, bold=True, font_size=9, indent=1)
    ws.write('F13', 'N°', th_c)
    ws.write('G13', 'NOMBRE DEL PROVEEDOR', th_l)
    ws.write('H13', 'TELÉFONO', th_l)
    for r in range(14, 29):
        zebra = '#F2F6FB' if r % 2 == 0 else WHITE
        base = dict(bg_color=zebra, font_size=11, font_color=NAVY, bottom=1, bottom_color=LINE)
        fF = F(**dict(base, align='center', num_format='0', font_color=GRAY))
        fG = F(**dict(base, indent=1))
        fH = F(**dict(base, indent=1, num_format='@'))
        k = r - 14
        if demo and k < len(DEMO):
            ws.write_number('F%d' % r, k + 1, fF)
            ws.write_string('G%d' % r, DEMO[k][0], fG)
            ws.write_string('H%d' % r, DEMO[k][1], fH)
        else:
            ws.write_blank('F%d' % r, None, fF)
            ws.write_blank('G%d' % r, None, fG)
            ws.write_blank('H%d' % r, None, fH)
    ws.conditional_format('F14:H28', {
        'type': 'formula', 'criteria': '=AND($F14<>"",$F14=$B$11)',
        'format': wb.add_format({'bg_color': TURQ_L, 'bold': True, 'font_color': NAVY})})

    # estado del directorio
    ws.merge_range('B25:D26', '', F(bg_color=WHITE, font_size=26, bold=True, font_color=NAVY, align='center'))
    ws.write_formula('B25', '=%s&" / %d"' % (COUNT_F, MAX_PROV),
                     F(bg_color=WHITE, font_size=26, bold=True, font_color=NAVY, align='center'),
                     '%d / %d' % (len(DEMO) if demo else 0, MAX_PROV))
    ws.merge_range('B27:D27', '', F(bg_color='#DDE6F0', num_format=';;;'))
    ws.write_formula('B27', '=%s' % COUNT_F, F(bg_color='#DDE6F0', num_format=';;;'), len(DEMO) if demo else 0)
    ws.conditional_format('B27:D27', {'type': 'data_bar', 'bar_color': TURQ, 'bar_solid': True,
                                      'min_type': 'num', 'min_value': 0,
                                      'max_type': 'num', 'max_value': MAX_PROV,
                                      'bar_border_color': TURQ, 'bar_no_border': False})
    ws.merge_range('B28:D28', '', F(bg_color=WHITE, font_size=9, font_color=GRAY, align='center'))
    ws.write_formula('B28', '="Espacios disponibles: "&(%d-%s)' % (MAX_PROV, COUNT_F),
                     F(bg_color=WHITE, font_size=9, font_color=GRAY, align='center'),
                     'Espacios disponibles: %d' % (MAX_PROV - (len(DEMO) if demo else 0)))

    ws.merge_range('B30:H30', 'Los datos se guardan automáticamente en la hoja BASE DE DATOS.  '
                              'Capacidad máxima: %d proveedores.' % MAX_PROV,
                   F(bg_color=BG, font_size=8, italic=True, font_color=GRAY, align='center'))

    # botones (formas con macro; el atributo macro se completa en patch_shapes)
    for text, row, col, color, _macro in BUTTONS:
        ws.insert_textbox(row, col, text, {
            'width': 130, 'height': 44, 'x_offset': 4, 'y_offset': 5,
            'font': {'name': FONT, 'size': 10, 'bold': True, 'color': '#FFFFFF'},
            'align': {'vertical': 'middle', 'horizontal': 'center'},
            'fill': {'color': color}, 'line': {'none': True}, 'object_position': 2})
    ws.set_selection('B8')
    ws.set_landscape()
    ws.set_paper(9)
    ws.print_area('A1:I30')
    ws.fit_to_pages(1, 1)
    ws.center_horizontally()

    # ------------------------------------------------------- BASE DE DATOS
    db.hide_gridlines(2)
    db.set_column('A:A', 52)
    db.set_column('B:B', 30)
    db.set_row(0, 34)
    db.set_row(1, 20)
    db.set_row(2, 24)
    db.merge_range('A1:B1', 'BASE DE DATOS  ·  PROVEEDORES',
                   F(bg_color=NAVY, font_size=16, bold=True, font_color=WHITE, indent=1))
    db.merge_range('A2:B2', 'Tabla administrada por el sistema (máx. %d registros). '
                            'Evite editarla manualmente.' % MAX_PROV,
                   F(bg_color=TURQ_L, font_size=9, italic=True, font_color=NAVY, indent=1))
    hdr = dict(bg_color=BLUE, font_color=WHITE, bold=True, font_size=10, indent=1)
    db.write('A3', 'NOMBRE DEL PROVEEDOR', F(**hdr))
    db.write('B3', 'NÚMERO DE TELÉFONO', F(**hdr))
    for i in range(MAX_PROV):
        r = DB_FIRST + i
        zebra = '#F2F6FB' if i % 2 else WHITE
        fm = F(bg_color=zebra, num_format='@', font_size=10, font_color=NAVY, indent=1,
               border=1, border_color=LINE)
        if demo and i < len(DEMO):
            db.write_string('A%d' % r, DEMO[i][0], fm)
            db.write_string('B%d' % r, DEMO[i][1], fm)
        else:
            db.write_blank('A%d' % r, None, fm)
            db.write_blank('B%d' % r, None, fm)
    db.freeze_panes(3, 0)
    wb.close()


def patch_shapes(src, dst):
    """Convierte los cuadros de texto en botones redondeados con sombra y macro asignada."""
    macros = [b[4] for b in BUTTONS]
    zin = zipfile.ZipFile(src)
    zout = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        data = zin.read(item.filename)
        if re.fullmatch(r'xl/drawings/drawing\d+\.xml', item.filename):
            xml = data.decode('utf-8')
            parts = re.split(r'(<xdr:sp macro="" textlink="">)', xml)
            if (len(parts) - 1) // 2 != len(macros):
                raise RuntimeError('Cantidad de formas inesperada en %s' % item.filename)
            out = [parts[0]]
            for i, m in enumerate(macros):
                out.append('<xdr:sp macro="[0]!%s" textlink="">' % m)
                out.append(parts[2 + 2 * i])
            xml = ''.join(out)
            xml = xml.replace('<a:prstGeom prst="rect">', '<a:prstGeom prst="roundRect">')
            xml = xml.replace('<a:avLst/></a:prstGeom>',
                              '<a:avLst><a:gd name="adj" fmla="val 18000"/></a:avLst></a:prstGeom>')
            xml = xml.replace('</a:ln></xdr:spPr>',
                              '</a:ln><a:effectLst><a:outerShdw blurRad="50800" dist="25400" dir="5400000" '
                              'algn="t" rotWithShape="0"><a:srgbClr val="000000"><a:alpha val="30000"/>'
                              '</a:srgbClr></a:outerShdw></a:effectLst></xdr:spPr>')
            data = xml.encode('utf-8')
        zout.writestr(item, data)
    zout.close()
    zin.close()


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0] if args else os.path.join(ROOT, 'Directorio_Proveedores.xlsm')
    build(out, demo='--demo' in sys.argv)
    print('Generado:', out)
