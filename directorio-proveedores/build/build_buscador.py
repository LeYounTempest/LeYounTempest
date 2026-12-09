#!/usr/bin/env python3
"""Genera Directorio_Proveedores_Buscador.xlsx (sin macros):
REGISTRO (datos + banco/cuenta) -> DIRECTORIO (A-Z + buscador) + LISTAS (bancos y tipos)."""
import sys, xlsxwriter

NAVY, BLUE, TURQ, TURQ_D, TURQ_L = '#0A2342', '#1F5FAE', '#17B8A6', '#0E9F8E', '#CDF3EE'
BG, WHITE, GRAY, LINE = '#E8EEF5', '#FFFFFF', '#5B6B7C', '#D5DEE9'
FONT, N = 'Segoe UI', 50
BANCOS = ['Banco Industrial (BI)', 'Banrural', 'Banco G&T Continental', 'BAC Credomatic',
          'BAM (Banco Agromercantil)', 'Bantrab']
TIPOS = ['Ahorro', 'Monetaria', 'Plazo Fijo']
DEMO = [('Papelería Central', '042233445', 'Banrural', 'Monetaria', '0123456789'),
        ('Distribuidora Andina S.A.', '0991234567', 'Banco Industrial (BI)', 'Monetaria', '0004512367'),
        ('Comercial Pacífico', '+502 5555 4321', 'BAC Credomatic', 'Ahorro', '900123456'),
        ('Alimentos del Valle', '0987001122', 'Bantrab', 'Ahorro', '3301234'),
        ('Ferretería El Tornillo', '022345678', 'BAM (Banco Agromercantil)', 'Plazo Fijo', '7701122')]


def build(path, demo=False, term=''):
    wb = xlsxwriter.Workbook(path)
    wb.set_properties({'title': 'Directorio de Proveedores', 'author': 'Directorio de Proveedores'})
    di = wb.add_worksheet('DIRECTORIO'); rg = wb.add_worksheet('REGISTRO'); ls = wb.add_worksheet('LISTAS')
    di.set_tab_color(TURQ); rg.set_tab_color(NAVY); ls.set_tab_color('#8FA3B8')
    F = lambda **k: wb.add_format({'font_name': FONT, 'font_size': 10, 'valign': 'vcenter', **k})
    bg = F(bg_color=BG)

    # ---------------- LISTAS ----------------
    ls.hide_gridlines(2); ls.set_column('A:A', 34); ls.set_column('B:B', 4); ls.set_column('C:C', 24)
    hd = dict(bg_color=BLUE, font_color=WHITE, bold=True, indent=1)
    ls.write('A1', 'BANCOS', F(**hd)); ls.write('C1', 'TIPOS DE CUENTA', F(**hd))
    cell = F(border=1, border_color=LINE, indent=1, locked=False)
    for i in range(20):
        ls.write('A%d' % (i + 2), BANCOS[i] if i < len(BANCOS) else '', cell)
        ls.write('C%d' % (i + 2), TIPOS[i] if i < len(TIPOS) else '', cell)
    ls.write('E1', 'Puede agregar más bancos o tipos en las celdas vacías: aparecerán en las listas del REGISTRO.',
             F(italic=True, font_color=GRAY, font_size=9))

    # ---------------- REGISTRO ----------------
    rg.hide_gridlines(2)
    for c, w in (('A', 40), ('B', 18), ('C', 28), ('D', 16), ('E', 24)):
        rg.set_column('%s:%s' % (c, c), w)
    rg.set_column('F:F', 3, bg)
    rg.set_column('G:G', 8, None, {'hidden': True})
    rg.set_row(0, 34)
    rg.merge_range('A1:E1', 'REGISTRO DE PROVEEDORES', F(bg_color=NAVY, font_color=WHITE, bold=True, font_size=16, indent=1))
    rg.merge_range('A2:E2', 'Escriba los datos en cualquier orden. Banco y tipo de cuenta se eligen de la lista desplegable.'
                   ' El DIRECTORIO los ordena solo de la A a la Z.',
                   F(bg_color=TURQ_L, italic=True, font_size=9, font_color=NAVY, indent=1))
    rg.write('A3', 'Proveedores registrados:', F(bold=True, font_color=GRAY, indent=1))
    rg.write_formula('B3', '=COUNTA($A$5:$A$54)&" / %d"' % N, F(bold=True, font_color=TURQ_D), '0 / %d' % N)
    for col, t in zip('ABCDE', ['NOMBRE DEL PROVEEDOR', 'TELÉFONO', 'BANCO', 'TIPO DE CUENTA', 'NÚMERO DE CUENTA']):
        rg.write('%s4' % col, t, F(**hd))
    for i in range(N):
        r = 5 + i
        fm = F(num_format='@', border=1, border_color=LINE, indent=1, locked=False,
               bg_color='#F2F6FB' if i % 2 else WHITE)
        vals = DEMO[i] if demo and i < len(DEMO) else [None] * 5
        for col, v in zip('ABCDE', vals):
            if v is None: rg.write_blank('%s%d' % (col, r), None, fm)
            else: rg.write_string('%s%d' % (col, r), v, fm)
        rg.write_formula('G%d' % r, '=IF(A{r}="","",COUNTIF($A$5:$A$54,"<"&A{r})+COUNTIF($A$5:A{r},A{r}))'.format(r=r), None, '')
    rg.data_validation('A5:A54', {'validate': 'custom', 'value': '=COUNTIF($A$5:$A$54,A5)=1',
        'error_title': 'Proveedor duplicado', 'error_message': 'Ese proveedor ya está registrado.'})
    rg.data_validation('C5:C54', {'validate': 'list', 'source': '=OFFSET(LISTAS!$A$2,0,0,MAX(1,COUNTA(LISTAS!$A$2:$A$21)),1)',
        'error_title': 'Banco', 'error_message': 'Elija un banco de la lista (puede agregar más en la hoja LISTAS).'})
    rg.data_validation('D5:D54', {'validate': 'list', 'source': '=OFFSET(LISTAS!$C$2,0,0,MAX(1,COUNTA(LISTAS!$C$2:$C$21)),1)',
        'error_title': 'Tipo de cuenta', 'error_message': 'Elija un tipo de la lista (puede agregar más en la hoja LISTAS).'})
    rg.data_validation('E5:E54', {'validate': 'custom', 'value': '=OR(E5="",COUNTIF($E$5:$E$54,E5)=1)',
        'error_title': 'Cuenta duplicada', 'error_message': 'Ese número de cuenta ya está registrado.'})
    red = wb.add_format({'bg_color': '#F8D7D3', 'font_color': '#9C2B20'})
    rg.conditional_format('A5:A54', {'type': 'formula', 'criteria': '=AND(A5<>"",COUNTIF($A$5:$A$54,A5)>1)', 'format': red})
    rg.conditional_format('E5:E54', {'type': 'formula', 'criteria': '=AND(E5<>"",COUNTIF($E$5:$E$54,E5)>1)', 'format': red})
    rg.freeze_panes(4, 0)
    rg.protect('', {'select_locked_cells': True, 'select_unlocked_cells': True})

    # ---------------- DIRECTORIO ----------------
    di.hide_gridlines(2); di.hide_row_col_headers()
    for col, w in (('A', 2.5), ('B', 6), ('C', 38), ('D', 18), ('E', 26), ('F', 15), ('G', 22), ('H', 2.5)):
        di.set_column('%s:%s' % (col, col), w, bg)
    di.set_column('I:I', 3, bg)
    di.set_column('J:O', 10, None, {'hidden': True})
    di.set_column('P:XFD', 9, bg)
    for r, h in {1: 10, 2: 40, 3: 22, 4: 6, 5: 16, 6: 20, 7: 36, 8: 24, 9: 8, 10: 26}.items():
        di.set_row(r - 1, h)
    navy = F(bg_color=NAVY)
    for r in (0, 1, 2):
        for c in range(0, 8): di.write_blank(r, c, None, navy)
    for c in range(0, 8): di.write_blank(3, c, None, F(bg_color=TURQ))
    di.merge_range('B2:G2', 'DIRECTORIO DE PROVEEDORES', F(bg_color=NAVY, font_color=WHITE, bold=True, font_size=24, indent=1))
    di.merge_range('B3:G3', 'Orden alfabético automático  ·  Buscador en tiempo real  ·  Banco y cuenta',
                   F(bg_color=NAVY, font_color='#7FE3D6', indent=1))
    di.merge_range('B6:G6', 'BUSCAR PROVEEDOR  (nombre, teléfono, banco, tipo de cuenta o número de cuenta)',
                   F(bg_color=BG, bold=True, font_size=9, font_color=GRAY))
    di.merge_range('B7:G7', term, F(bg_color=WHITE, font_size=16, font_color=NAVY, border=2, border_color=TURQ,
                                    indent=1, num_format='@', locked=False))
    di.merge_range('B8:G8', '', F(bg_color=BG, bold=True, font_color=BLUE))
    di.write_formula('B8', '=IF($O$9=0,"✖  No existe ningún proveedor con esos datos.",'
                           'IF($B$7="","Mostrando todos los proveedores: "&$O$9,'
                           '"✔  Coincidencias encontradas: "&$O$9))', F(bg_color=BG, bold=True, font_color=BLUE), '')
    th = dict(bg_color=NAVY, font_color=WHITE, bold=True, font_size=9)
    di.write('B10', 'N°', F(**dict(th, align='center')))
    for col, t in zip('CDEFG', ['NOMBRE DEL PROVEEDOR', 'TELÉFONO', 'BANCO', 'TIPO DE CUENTA', 'NÚMERO DE CUENTA']):
        di.write('%s10' % col, t, F(**dict(th, indent=1)))
    di.write_formula('O9', '=MAX($O$11:$O$60)', None, 0)
    di.write('O10', 0)
    src = {'J': 'A', 'K': 'B', 'L': 'C', 'M': 'D', 'N': 'E'}
    for k in range(1, N + 1):
        r = 10 + k
        z = '#F2F6FB' if k % 2 == 0 else WHITE
        base = dict(bg_color=z, font_size=10, font_color=NAVY, bottom=1, bottom_color=LINE, indent=1, num_format='@')
        di.set_row(r - 1, 22)
        di.write_formula('J%d' % r, '=IFERROR(INDEX(REGISTRO!$A$5:$A$54,MATCH(%d,REGISTRO!$G$5:$G$54,0)),"")' % k, None, '')
        for h, s in list(src.items())[1:]:
            di.write_formula('%s%d' % (h, r), '=IF($J%d="","",INDEX(REGISTRO!$%s$5:$%s$54,MATCH(%d,REGISTRO!$G$5:$G$54,0))&"")' % (r, s, s, k), None, '')
        di.write_formula('O%d' % r, '=IF($J{r}="","",IF(OR($B$7="",ISNUMBER(SEARCH($B$7,$J{r}&"|"&$K{r}&"|"&$L{r}&"|"&$M{r}&"|"&$N{r}))),MAX($O$10:$O{p})+1,""))'.format(r=r, p=r - 1), None, '')
        di.write_formula('B%d' % r, '=IF(ROWS($B$11:B%d)<=$O$9,ROWS($B$11:B%d),"")' % (r, r),
                         F(**dict(base, align='center', font_color=GRAY, num_format='0', indent=0)), '')
        for col, h in zip('CDEFG', 'JKLMN'):
            di.write_formula('%s%d' % (col, r), '=IF($B%d="","",INDEX($%s$11:$%s$60,MATCH($B%d,$O$11:$O$60,0)))' % (r, h, h, r), F(**base), '')
    di.freeze_panes(10, 0)
    di.set_selection('B7'); di.activate()
    di.protect('', {'select_locked_cells': True, 'select_unlocked_cells': True})
    di.set_landscape(); di.fit_to_pages(1, 0); di.print_area('A1:H60')
    wb.close()


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else 'Directorio_Proveedores_Buscador.xlsx'
    build(out, demo='--demo' in sys.argv, term=next((a[7:] for a in sys.argv if a.startswith('--term=')), ''))
    print('Generado:', out)
