#!/usr/bin/env python3
"""Genera Proveedores_Imprimible.xlsx: una sola hoja de tabla lista para imprimir."""
import sys, xlsxwriter
NAVY, LINE, ZEBRA = '#0A2342', '#9AA8B8', '#F1F5F9'
BANCOS = ['Banco Industrial (BI)', 'Banrural', 'Banco G&T Continental', 'BAC Credomatic',
          'BAM (Banco Agromercantil)', 'Bantrab']
TIPOS = ['Ahorro', 'Monetaria', 'Plazo Fijo']
DEMO = [('Papelería Central', '042233445', 'Banrural', 'Monetaria', '0123456789'),
        ('Alimentos del Valle', '0987001122', 'Bantrab', 'Ahorro', '3301234'),
        ('Comercial Pacífico', '+502 5555 4321', 'BAC Credomatic', 'Ahorro', '900123456')]
ROWS = 50

import unicodedata
def _clave(n):
    d = unicodedata.normalize('NFD', n.casefold())
    return ''.join(c for c in d if unicodedata.category(c) != 'Mn')

def build(path, demo=False, datos=None):
    ROWS = max(50, len(datos) + 6) if datos else 50
    datos = sorted(datos, key=lambda x: _clave(x[0])) if datos else None
    wb = xlsxwriter.Workbook(path)
    ws = wb.add_worksheet('Proveedores')
    F = lambda **k: wb.add_format({'font_name': 'Arial', 'font_size': 11, 'valign': 'vcenter', **k})
    ws.set_column('A:A', 5); ws.set_column('B:B', 30); ws.set_column('C:C', 17)
    ws.set_column('D:D', 26); ws.set_column('E:E', 24); ws.set_column('F:F', 16); ws.set_column('G:G', 20)
    ws.set_row(0, 30); ws.set_row(2, 32)
    ws.merge_range('A1:G1', 'LISTA DE PROVEEDORES', F(bold=True, font_size=18, font_color=NAVY, align='left'))
    ws.merge_range('A2:G2', 'Asesor, empresa, banco y cuenta  ·  Ordenada de la A a la Z',
                   F(font_size=9, italic=True, font_color='#5B6B7C'))
    h = F(bold=True, font_color='#FFFFFF', bg_color=NAVY, border=1, border_color=NAVY, align='center', text_wrap=True)
    for col, t in zip('ABCDEFG', ['N°', 'NOMBRE DEL ASESOR', 'TELÉFONO', 'EMPRESA', 'BANCO', 'TIPO DE CUENTA', 'NÚMERO DE CUENTA']):
        ws.write('%s3' % col, t, h)
    for i in range(ROWS):
        r = 4 + i
        ws.set_row(r - 1, 22)
        z = ZEBRA if i % 2 else '#FFFFFF'
        b = dict(border=1, border_color=LINE, bg_color=z)
        ws.write_formula('A%d' % r, '=IF(B%d="","",ROW()-3)' % r, F(**dict(b, align='center', font_color='#5B6B7C')), (i + 1 if (datos and i < len(datos)) or (demo and not datos and i < len(DEMO)) else ''))
        vals = (datos[i][0], datos[i][1], None, None, None, None) if datos and i < len(datos) else ((DEMO[i][0], DEMO[i][1], None) + tuple(DEMO[i][2:]) if demo and i < len(DEMO) else [None] * 6)
        for col, v, extra in zip('BCDEFG', vals, [{}] * 6):
            fm = F(**dict(b, num_format='@', indent=1))
            if v is None: ws.write_blank('%s%d' % (col, r), None, fm)
            else: ws.write_string('%s%d' % (col, r), v, fm)
    last = 3 + ROWS
    ws.data_validation('E4:E%d' % last, {'validate': 'list', 'source': BANCOS, 'error_type': 'information',
                                         'error_title': 'Banco', 'error_message': 'Banco no está en la lista; se permite.'})
    ws.data_validation('F4:F%d' % last, {'validate': 'list', 'source': TIPOS, 'error_type': 'information',
                                         'error_title': 'Tipo de cuenta', 'error_message': 'Tipo no está en la lista; se permite.'})
    ws.autofilter('A3:G%d' % last)
    ws.freeze_panes(3, 0)
    # impresión
    ws.set_paper(1); ws.set_landscape(); ws.fit_to_pages(1, 0)
    ws.set_margins(left=0.5, right=0.5, top=0.6, bottom=0.7)
    ws.center_horizontally(); ws.repeat_rows(2); ws.print_area('A1:G%d' % last)
    ws.set_footer('&L&8Lista de proveedores&C&8Página &P de &N&R&8&D')
    wb.close()

if __name__ == '__main__':
    out = next((a for a in sys.argv[1:] if not a.startswith('--')), 'Proveedores_Imprimible.xlsx')
    sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
    from datos_proveedores import DATOS
    build(out, '--demo' in sys.argv, None if '--vacio' in sys.argv else DATOS); print('Generado:', out)
