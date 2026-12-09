#!/usr/bin/env python3
"""Genera Directorio_Proveedores_Buscador.xlsx (sin macros): registro + directorio alfabetico con buscador."""
import sys, xlsxwriter

NAVY, BLUE, TURQ, TURQ_D, TURQ_L = '#0A2342', '#1F5FAE', '#17B8A6', '#0E9F8E', '#CDF3EE'
BG, WHITE, INPUT_BG, GRAY, LINE = '#E8EEF5', '#FFFFFF', '#F3F7FC', '#5B6B7C', '#D5DEE9'
FONT, N = 'Segoe UI', 50
DEMO = [('Papelería Central', '042233445'), ('Distribuidora Andina S.A.', '0991234567'),
        ('Comercial Pacífico', '+593 98 765 4321'), ('Alimentos del Valle', '0987001122'),
        ('Ferretería El Tornillo', '022345678'), ('Álvaro Peña Suministros', '0911222333')]

def build(path, demo=False, term=''):
    wb = xlsxwriter.Workbook(path)
    wb.set_properties({'title': 'Directorio de Proveedores', 'author': 'Directorio de Proveedores'})
    di = wb.add_worksheet('DIRECTORIO'); rg = wb.add_worksheet('REGISTRO')
    di.set_tab_color(TURQ); rg.set_tab_color(NAVY)
    F = lambda **k: wb.add_format({'font_name': FONT, 'font_size': 10, 'valign': 'vcenter', **k})
    bg = F(bg_color=BG)

    # ---------------- REGISTRO (donde se escriben los datos) ----------------
    rg.hide_gridlines(2)
    rg.set_column('A:A', 48); rg.set_column('B:B', 28); rg.set_column('C:C', 3, bg)
    rg.set_column('D:D', 8, F(font_color='#FFFFFF'), {'hidden': True})
    rg.set_row(0, 34)
    rg.merge_range('A1:B1', 'REGISTRO DE PROVEEDORES', F(bg_color=NAVY, font_color=WHITE, bold=True, font_size=16, indent=1))
    rg.merge_range('A2:B2', 'Escriba aquí los datos, en cualquier orden. El DIRECTORIO los ordena solo de la A a la Z.',
                   F(bg_color=TURQ_L, italic=True, font_size=9, font_color=NAVY, indent=1))
    rg.write('A3', 'Proveedores registrados:', F(bold=True, font_color=GRAY, indent=1))
    rg.write_formula('B3', '=COUNTA($A$5:$A$54)&" / %d"' % N, F(bold=True, font_color=TURQ_D), '0 / %d' % N)
    hd = dict(bg_color=BLUE, font_color=WHITE, bold=True, indent=1)
    rg.write('A4', 'NOMBRE DEL PROVEEDOR', F(**hd)); rg.write('B4', 'TELÉFONO', F(**hd))
    for i in range(N):
        r = 5 + i
        fm = F(num_format='@', border=1, border_color=LINE, indent=1, locked=False,
               bg_color='#F2F6FB' if i % 2 else WHITE)
        if demo and i < len(DEMO):
            rg.write_string('A%d' % r, DEMO[i][0], fm); rg.write_string('B%d' % r, DEMO[i][1], fm)
        else:
            rg.write_blank('A%d' % r, None, fm); rg.write_blank('B%d' % r, None, fm)
        rg.write_formula('D%d' % r, '=IF(A%d="","",COUNTIF($A$5:$A$54,"<"&A%d)+COUNTIF($A$5:A%d,A%d))' % (r, r, r, r), None, '')
    rg.data_validation('A5:A54', {'validate': 'custom', 'value': '=COUNTIF($A$5:$A$54,A5)=1',
        'error_title': 'Proveedor duplicado', 'error_message': 'Ese proveedor ya está registrado.',
        'error_type': 'stop'})
    rg.conditional_format('A5:A54', {'type': 'formula', 'criteria': '=AND(A5<>"",COUNTIF($A$5:$A$54,A5)>1)',
                                     'format': wb.add_format({'bg_color': '#F8D7D3', 'font_color': '#9C2B20'})})
    rg.freeze_panes(4, 0)
    rg.protect('', {'select_locked_cells': True, 'select_unlocked_cells': True})

    # ---------------- DIRECTORIO (ordenado + buscador) ----------------
    di.hide_gridlines(2); di.hide_row_col_headers()
    for col, w in (('A', 2.5), ('B', 7), ('C', 50), ('D', 26), ('E', 2.5)):
        di.set_column('%s:%s' % (col, col), w, bg)
    di.set_column('F:I', 10, F(font_color='#FFFFFF', bg_color=BG), {'hidden': True})
    di.set_column('J:XFD', 9, bg)
    for r, h in {1: 10, 2: 40, 3: 22, 4: 6, 5: 16, 6: 20, 7: 36, 8: 24, 9: 8, 10: 24}.items():
        di.set_row(r - 1, h)
    navy = F(bg_color=NAVY)
    for r in (0, 1, 2):
        for c in range(0, 5): di.write_blank(r, c, None, navy)
    for c in range(0, 5): di.write_blank(3, c, None, F(bg_color=TURQ))
    di.merge_range('B2:D2', 'DIRECTORIO DE PROVEEDORES', F(bg_color=NAVY, font_color=WHITE, bold=True, font_size=24, indent=1))
    di.merge_range('B3:D3', 'Orden alfabético automático  ·  Buscador en tiempo real', F(bg_color=NAVY, font_color='#7FE3D6', indent=1))

    di.merge_range('B6:D6', 'BUSCAR PROVEEDOR  (escriba el nombre, parte del nombre o del teléfono)',
                   F(bg_color=BG, bold=True, font_size=9, font_color=GRAY))
    di.merge_range('B7:D7', term, F(bg_color=WHITE, font_size=16, font_color=NAVY, border=2, border_color=TURQ,
                                    indent=1, num_format='@', locked=False))
    di.merge_range('B8:D8', '', F(bg_color=BG, bold=True, font_size=10, font_color=BLUE))
    di.write_formula('B8', '=IF($I$9=0,"✖  No existe ningún proveedor con esos datos.",'
                           'IF($B$7="","Mostrando todos los proveedores: "&$I$9,'
                           '"✔  Coincidencias encontradas: "&$I$9))',
                     F(bg_color=BG, bold=True, font_color=BLUE), '')
    th = dict(bg_color=NAVY, font_color=WHITE, bold=True, font_size=10)
    di.write('B10', 'N°', F(**dict(th, align='center'))); di.write('C10', 'NOMBRE DEL PROVEEDOR', F(**dict(th, indent=1)))
    di.write('D10', 'NÚMERO DE TELÉFONO', F(**dict(th, indent=1)))
    di.write('I9', 0)  # se reemplaza por fórmula
    di.write_formula('I9', '=MAX($I$11:$I$60)', None, 0)
    for k in range(1, N + 1):
        r = 10 + k
        z = '#F2F6FB' if k % 2 == 0 else WHITE
        base = dict(bg_color=z, font_size=11, font_color=NAVY, bottom=1, bottom_color=LINE)
        di.set_row(r - 1, 22)
        # auxiliares: nombre y telefono en orden alfabetico + marca de coincidencia
        di.write_formula('F%d' % r, '=IFERROR(INDEX(REGISTRO!$A$5:$A$54,MATCH(%d,REGISTRO!$D$5:$D$54,0)),"")' % k, None, '')
        di.write_formula('G%d' % r, '=IF(F%d="","",IFERROR(INDEX(REGISTRO!$B$5:$B$54,MATCH(%d,REGISTRO!$D$5:$D$54,0))&"",""))' % (r, k), None, '')
        di.write_formula('I%d' % r, '=IF(F{r}="","",IF(OR($B$7="",ISNUMBER(SEARCH($B$7,F{r})),ISNUMBER(SEARCH($B$7,G{r}))),MAX($I$10:I{p})+1,""))'.format(r=r, p=r - 1), None, '')
        di.write_formula('B%d' % r, '=IF(ROWS($B$11:B%d)<=$I$9,ROWS($B$11:B%d),"")' % (r, r), F(**dict(base, align='center', font_color=GRAY, num_format='0')), '')
        di.write_formula('C%d' % r, '=IF(B%d="","",INDEX($F$11:$F$60,MATCH(B%d,$I$11:$I$60,0)))' % (r, r), F(**dict(base, indent=1)), '')
        di.write_formula('D%d' % r, '=IF(B%d="","",INDEX($G$11:$G$60,MATCH(B%d,$I$11:$I$60,0)))' % (r, r), F(**dict(base, indent=1, num_format='@')), '')
    di.write('I10', 0)
    di.conditional_format('B11:D60', {'type': 'formula', 'criteria': '=$B11<>""', 'format': wb.add_format({'bottom': 1, 'bottom_color': LINE})})
    di.freeze_panes(10, 0)
    di.set_selection('B7'); di.activate()
    di.protect('', {'select_locked_cells': True, 'select_unlocked_cells': True})
    di.set_landscape(); di.fit_to_pages(1, 0); di.print_area('A1:E60')
    wb.close()

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else 'Directorio_Proveedores_Buscador.xlsx'
    build(out, demo='--demo' in sys.argv, term=next((a[7:] for a in sys.argv if a.startswith('--term=')), ''))
    print('Generado:', out)
