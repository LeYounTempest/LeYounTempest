#!/usr/bin/env python3
"""
Prueba funcional de las macros VBA en LibreOffice headless (no requiere Excel).

- Construye un libro de prueba: reemplaza MsgBox por un registrador (los dialogos
  bloquearian el modo headless) y omite Protect (LibreOffice no soporta
  UserInterfaceOnly, que si existe en Excel).
- Ejecuta: altas, validaciones, duplicados, ordenar, buscar, seleccionar,
  editar, eliminar, limpiar, capacidad maxima y persistencia.

Uso:  python3 test_macros_libreoffice.py
Requisitos: LibreOffice (soffice) y el modulo python 'uno'.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_xlsm as B  # noqa: E402
from vba_project import build_vba_project  # noqa: E402

PORT = 2002


def build_test_workbook(path):
    rd = B.read_vba
    main = rd('modDirectorio.bas').replace('MsgBox ', 'MsgBoxT ').replace('MsgBox(', 'MsgBoxT(')
    main = main.replace('ws.Protect DrawingObjects:=False, Contents:=True, Scenarios:=False, '
                        'UserInterfaceOnly:=True', "' Protect omitido en la prueba")
    main += '''
Public Function MsgBoxT(ByVal p As String, Optional ByVal b As Long = 0, Optional ByVal t As String = "") As Long
    Dim c As Object
    Set c = ThisWorkbook.Worksheets("BASE DE DATOS").Range("E1")
    c.Value = c.Value & p & "||"
    MsgBoxT = 6
End Function
'''
    mods = [dict(name='ThisWorkbook', kind='workbook', code="Option Explicit\n"),
            dict(name='shSistema', kind='sheet', code=rd('shSistema.cls')),
            dict(name='shBaseDatos', kind='sheet', code=rd('shBaseDatos.cls')),
            dict(name='modDirectorio', kind='std', code=main)]
    d = os.path.dirname(path)
    binp = os.path.join(d, 'vbaProject.bin')
    with open(binp, 'wb') as f:
        f.write(build_vba_project(mods))
    B.make_workbook(path, binp, False)


def main():
    import uno
    from com.sun.star.beans import PropertyValue

    tmp = tempfile.mkdtemp()
    proc = None
    try:
        xlsm = os.path.join(tmp, 'test.xlsm')
        build_test_workbook(xlsm)
        prof = os.path.join(tmp, 'profile', 'user')
        os.makedirs(prof)
        with open(os.path.join(prof, 'registrymodifications.xcu'), 'w') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?><oor:items xmlns:oor="http://openoffice.org/2001/registry">'
                    '<item oor:path="/org.openoffice.Office.Common/Security/Scripting">'
                    '<prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>0</value></prop></item></oor:items>')
        proc = subprocess.Popen(['soffice', '-env:UserInstallation=file://' + os.path.join(tmp, 'profile'),
                                 '--headless', '--invisible', '--norestore',
                                 '--accept=socket,host=localhost,port=%d;urp;' % PORT],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def pv(n, v):
            p = PropertyValue()
            p.Name, p.Value = n, v
            return p
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', local)
        ctx = None
        for _ in range(40):
            try:
                ctx = resolver.resolve('uno:socket,host=localhost,port=%d;urp;StarOffice.ComponentContext' % PORT)
                break
            except Exception:
                time.sleep(1)
        if ctx is None:
            sys.exit('No se pudo conectar con LibreOffice')
        desktop = ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', ctx)
        url = 'file://' + xlsm

        def load():
            return desktop.loadComponentFromURL(url, '_blank', 0, (pv('Hidden', True),))
        doc = load()
        st = {'doc': doc}

        def sheets():
            return st['doc'].Sheets.getByName('SISTEMA'), st['doc'].Sheets.getByName('BASE DE DATOS')

        def run(name, *args):
            sp = st['doc'].getScriptProvider()
            sp.getScript('vnd.sun.star.script:VBAProject.modDirectorio.%s?language=Basic&location=document' % name)\
                .invoke(tuple(args), (), ())

        def text(sheet, a):
            return sheet.getCellRangeByName(a).String

        def setv(sheet, a, v):
            sheet.getCellRangeByName(a).String = v

        def msgs():
            sh, db = sheets()
            m = text(db, 'E1')
            setv(db, 'E1', '')
            return [x for x in m.split('||') if x and 'no se pudo guardar el archivo' not in x]

        def dbrows():
            sh, db = sheets()
            out = []
            for r in range(4, 54):
                a, b = text(db, 'A%d' % r), text(db, 'B%d' % r)
                if a or b:
                    out.append((a, b))
            return out
        fails = []

        def check(label, cond, extra=''):
            print(('PASS ' if cond else 'FAIL ') + label + ((' -> ' + str(extra)) if (extra and not cond) else ''))
            if not cond:
                fails.append(label)

        def add(n, t):
            sh, db = sheets()
            setv(sh, 'B8', n)
            setv(sh, 'B10', t)
            run('AgregarProveedor')
            return msgs()
        sh, db = sheets()

        m = add('', ''); check('campos vacios -> aviso', len(m) == 1 and 'Complete' in m[0], m)
        m = add('Solo nombre', ''); check('falta telefono -> aviso', len(m) == 1 and 'teléfono' in m[0], m)
        m = add('Prov X', '12ab'); check('telefono invalido -> aviso', len(m) == 1, m)
        check('nada guardado con datos invalidos', dbrows() == [], dbrows())
        m = add('Zeta Ltda', '0991234567'); check('alta valida sin avisos', m == [], m)
        check('cero inicial del telefono conservado', dbrows() == [('Zeta Ltda', '0991234567')], dbrows())
        check('formulario limpio tras alta', text(sh, 'B8') == '' and text(sh, 'B10') == '')
        add('alfa SA', '022345678'); add('Álvaro Peña', '+593 98 765 4321'); add('Beta', '0987001122')
        check('4 registros', len(dbrows()) == 4, dbrows())
        m = add('ALFA sa', '0955555555'); check('duplicado por nombre', len(m) == 1 and 'Ya existe' in m[0], m)
        m = add('Otro Nombre', '022 345 678'); check('duplicado por telefono', len(m) == 1 and 'ya está registrado' in m[0], m)
        m = add('alvaro pena', '0911111111'); check('duplicado sin acentos/mayusculas', len(m) == 1, m)
        check('sigue en 4 registros', len(dbrows()) == 4)
        run('OrdenarProveedores'); msgs()
        check('orden A-Z', [r[0] for r in dbrows()] == ['alfa SA', 'Álvaro Peña', 'Beta', 'Zeta Ltda'], dbrows())
        check('telefonos acompanan al orden', dbrows()[3] == ('Zeta Ltda', '0991234567') and dbrows()[1][1] == '+593 98 765 4321')
        setv(sh, 'B18', 'alv'); run('BuscarProveedor'); msgs()
        check("buscar 'alv' -> 1 resultado", text(sh, 'G14') == 'Álvaro Peña' and text(sh, 'G15') == '')
        check('tarjeta con nombre y telefono', text(sh, 'F8') == 'Álvaro Peña' and text(sh, 'F10') == '+593 98 765 4321')
        setv(sh, 'B18', 'ZZZ'); run('BuscarProveedor'); m = msgs()
        check('no existe -> mensaje', len(m) == 1 and 'no existe' in m[0] and text(sh, 'G14') == '', m)
        setv(sh, 'B18', 'a'); run('BuscarProveedor'); msgs()
        check("buscar 'a' -> 4 coincidencias", [text(sh, 'G%d' % r) for r in range(14, 18)] == ['alfa SA', 'Álvaro Peña', 'Beta', 'Zeta Ltda'])
        setv(sh, 'B18', '0987'); run('BuscarProveedor'); msgs()
        check('buscar por telefono parcial', text(sh, 'G14') == 'Beta')
        setv(sh, 'B18', 'beta'); run('BuscarProveedor'); msgs(); run('SeleccionarResultado', 14)
        check('seleccion carga el formulario', text(sh, 'B8') == 'Beta' and text(sh, 'B10') == '0987001122' and text(sh, 'B11') != '')
        setv(sh, 'B10', '0987009999'); run('EditarProveedor'); m = msgs()
        check('edicion guardada', ('Beta', '0987009999') in dbrows() and m == [], (dbrows(), m))
        run('BuscarProveedor'); msgs(); run('SeleccionarResultado', 14)
        setv(sh, 'B8', 'alfa sa'); run('EditarProveedor'); m = msgs()
        check('editar a un nombre existente se bloquea', len(m) == 1 and 'No se puede guardar' in m[0] and ('Beta', '0987009999') in dbrows(), m)
        setv(sh, 'B18', 'zeta'); run('BuscarProveedor'); msgs(); run('EditarProveedor'); m = msgs()
        check('editar sin seleccion -> aviso', len(m) == 1 and 'Primero seleccione' in m[0], m)
        run('SeleccionarResultado', 14); run('EliminarProveedor'); m = msgs()
        check('eliminar con confirmacion', len(m) == 1 and 'ELIMINAR' in m[0] and ('Zeta Ltda', '0991234567') not in dbrows() and len(dbrows()) == 3, (m, dbrows()))
        check('base compactada sin huecos', all(text(db, 'A%d' % r) for r in (4, 5, 6)) and text(db, 'A7') == '')
        run('EliminarProveedor'); m = msgs()
        check('eliminar sin seleccion -> aviso', len(m) == 1 and 'Primero seleccione' in m[0], m)
        run('LimpiarPantalla')
        check('limpiar vacia campos y resultados', all(text(sh, a) == '' for a in ('B18', 'B8', 'B10', 'G14')) and text(sh, 'F8') == '—')
        for i in range(len(dbrows()) + 1, 51):
            setv(db, 'A%d' % (3 + i), 'Prov %02d' % i)
            setv(db, 'B%d' % (3 + i), '0%09d' % (500000 + i))
        check('base llena (50)', len(dbrows()) == 50)
        m = add('Proveedor 51', '0912345678')
        check('el proveedor 51 se rechaza', len(m) == 1 and 'capacidad máxima' in m[0] and len(dbrows()) == 50, m)
        st['doc'].store()
        st['doc'].close(True)
        st['doc'] = load()
        rows = dbrows()
        check('persistencia al cerrar y reabrir', len(rows) == 50 and rows[0] == ('alfa SA', '022345678'), rows[:2])
        st['doc'].close(True)
        print('\nRESULTADO:', 'TODO OK' if not fails else 'FALLOS: %s' % fails)
        return 1 if fails else 0
    finally:
        if proc:
            proc.terminate()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
