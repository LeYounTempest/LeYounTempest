Attribute VB_Name = "modDirectorio"
Option Explicit
'==========================================================================
'  SISTEMA DE DIRECTORIO DE PROVEEDORES  -  Logica principal
'
'  Hojas:   SISTEMA        -> interfaz (formulario, buscador, resultados)
'           BASE DE DATOS  -> almacenamiento (A = Nombre, B = Telefono)
'
'  Los registros viven siempre en BASE DE DATOS (filas 4 a 53, maximo 50).
'  Cada operacion lee la tabla completa a memoria, la modifica y la vuelve
'  a escribir compactada, asi la base nunca queda con huecos.
'==========================================================================

' ---- Hojas ----
Private Const HOJA_SISTEMA As String = "SISTEMA"
Private Const HOJA_BD As String = "BASE DE DATOS"

' ---- Base de datos ----
Private Const BD_FILA_INICIO As Long = 4
Private Const MAX_PROVEEDORES As Long = 50

' ---- Celdas de la pantalla principal ----
Private Const CEL_NOMBRE As String = "B8"
Private Const CEL_TELEFONO As String = "B10"
Private Const CEL_SELECCION As String = "B11"
Private Const CEL_BUSCAR As String = "B18"
Private Const CEL_TARJ_NOMBRE As String = "F8"
Private Const CEL_TARJ_TEL As String = "F10"
Private Const CEL_ESTADO As String = "F11"
Private Const RES_FILA_INICIO As Long = 14
Private Const RES_MAX_FILAS As Long = 15
Private Const RES_COL_NUM As Long = 6
Private Const RES_COL_NOM As Long = 7
Private Const RES_COL_TEL As Long = 8

Private Const TITULO_APP As String = "Directorio de Proveedores"
Private Const EST_INFO As Long = 0
Private Const EST_OK As Long = 1
Private Const EST_ERROR As Long = 2

'==========================================================================
'  ACCIONES PRINCIPALES (macros asignadas a los botones)
'==========================================================================

Public Sub AgregarProveedor()
    Dim ws As Worksheet
    Dim nombre As String, telefono As String, msg As String
    Dim n As Long
    Dim nom() As String, tel() As String
    Dim idx() As Long

    On Error GoTo Falla
    PrepararHoja
    Set ws = HojaSistema()

    nombre = LimpiarNombre(TextoCelda(ws.Range(CEL_NOMBRE)))
    telefono = LimpiarTelefono(TextoCelda(ws.Range(CEL_TELEFONO)))

    msg = ValidarDatos(nombre, telefono)
    If Len(msg) > 0 Then
        Aviso msg, vbExclamation
        Exit Sub
    End If

    n = LeerRegistros(nom, tel)
    If n >= MAX_PROVEEDORES Then
        Aviso "Se alcanzó la capacidad máxima de " & MAX_PROVEEDORES & " proveedores." & _
              vbCrLf & "Elimine un registro para poder agregar uno nuevo.", vbExclamation
        Exit Sub
    End If

    msg = BuscarDuplicado(n, nom, tel, nombre, telefono, 0)
    If Len(msg) > 0 Then
        Aviso "Registro duplicado." & vbCrLf & vbCrLf & msg, vbExclamation
        Exit Sub
    End If

    n = n + 1
    nom(n) = nombre
    tel(n) = telefono
    GuardarRegistros n, nom, tel

    ReiniciarFormulario
    ReDim idx(1 To 1)
    idx(1) = n
    PintarResultados 1, idx, nom, tel
    MostrarTarjeta nombre, telefono
    Estado "Proveedor agregado correctamente (" & n & " de " & MAX_PROVEEDORES & ").", EST_OK
    EnfocarCelda CEL_NOMBRE
    Exit Sub

Falla:
    ErrorGeneral "agregar el proveedor", Err.Number, Err.Description
End Sub

Public Sub BuscarProveedor()
    Dim ws As Worksheet
    Dim consulta As String, q As String, qDig As String, texto As String
    Dim n As Long, i As Long, total As Long
    Dim coincide As Boolean
    Dim nom() As String, tel() As String
    Dim idx() As Long

    On Error GoTo Falla
    PrepararHoja
    Set ws = HojaSistema()

    consulta = TextoCelda(ws.Range(CEL_BUSCAR))
    q = Normalizar(consulta)
    qDig = SoloDigitos(consulta)
    n = LeerRegistros(nom, tel)
    ws.Range(CEL_SELECCION).Value = 0

    If n = 0 Then
        LimpiarResultados
        MostrarTarjeta "Directorio vacío", Raya()
        Estado "No hay proveedores registrados. Agregue el primero.", EST_ERROR
        Aviso "El directorio está vacío. Todavía no hay proveedores registrados.", vbInformation
        Exit Sub
    End If

    ReDim idx(1 To MAX_PROVEEDORES + 1)
    For i = 1 To n
        If Len(q) = 0 Then
            coincide = True
        Else
            coincide = (InStr(1, Normalizar(nom(i)), q, vbBinaryCompare) > 0)
            If Not coincide And Len(qDig) >= 3 Then
                coincide = (InStr(1, SoloDigitos(tel(i)), qDig, vbBinaryCompare) > 0)
            End If
        End If
        If coincide Then
            total = total + 1
            idx(total) = i
        End If
    Next i

    PintarResultados total, idx, nom, tel

    If total = 0 Then
        MostrarTarjeta "Sin coincidencias", Raya()
        Estado "NO ENCONTRADO: el proveedor no existe en el directorio.", EST_ERROR
        Aviso "El proveedor """ & Trim$(consulta) & """ no existe en el directorio.", vbInformation
        Exit Sub
    End If

    MostrarTarjeta nom(idx(1)), tel(idx(1))
    If Len(q) = 0 Then
        texto = "Mostrando todos los proveedores (" & total & ")."
    ElseIf total = 1 Then
        texto = "ENCONTRADO: 1 coincidencia."
    Else
        texto = "ENCONTRADOS: " & total & " coincidencias. Haga clic en una fila para seleccionarla."
    End If
    If total > RES_MAX_FILAS Then
        texto = texto & " Se muestran las primeras " & RES_MAX_FILAS & "."
    End If
    Estado texto, EST_OK
    Exit Sub

Falla:
    ErrorGeneral "buscar el proveedor", Err.Number, Err.Description
End Sub

Public Sub EditarProveedor()
    Dim ws As Worksheet
    Dim nombre As String, telefono As String, msg As String
    Dim sel As Long, n As Long
    Dim nom() As String, tel() As String
    Dim idx() As Long

    On Error GoTo Falla
    PrepararHoja
    Set ws = HojaSistema()

    sel = SeleccionActual()
    If sel = 0 Then
        Aviso "Primero seleccione el proveedor a editar:" & vbCrLf & vbCrLf & _
              "1) Búsquelo con el botón BUSCAR." & vbCrLf & _
              "2) Haga clic sobre su fila en la lista de resultados." & vbCrLf & _
              "3) Modifique los datos en el formulario y presione EDITAR.", vbInformation
        Exit Sub
    End If

    n = LeerRegistros(nom, tel)
    If Not SeleccionVigente(sel, n, nom) Then
        Aviso "La selección ya no está vigente. Realice la búsqueda nuevamente.", vbExclamation
        ws.Range(CEL_SELECCION).Value = 0
        Exit Sub
    End If

    nombre = LimpiarNombre(TextoCelda(ws.Range(CEL_NOMBRE)))
    telefono = LimpiarTelefono(TextoCelda(ws.Range(CEL_TELEFONO)))

    msg = ValidarDatos(nombre, telefono)
    If Len(msg) > 0 Then
        Aviso msg, vbExclamation
        Exit Sub
    End If

    If nombre = nom(sel) And telefono = tel(sel) Then
        Aviso "No se detectaron cambios en los datos del proveedor.", vbInformation
        Exit Sub
    End If

    msg = BuscarDuplicado(n, nom, tel, nombre, telefono, sel)
    If Len(msg) > 0 Then
        Aviso "No se puede guardar el cambio." & vbCrLf & vbCrLf & msg, vbExclamation
        Exit Sub
    End If

    nom(sel) = nombre
    tel(sel) = telefono
    GuardarRegistros n, nom, tel

    ReiniciarFormulario
    ReDim idx(1 To 1)
    idx(1) = sel
    PintarResultados 1, idx, nom, tel
    MostrarTarjeta nombre, telefono
    Estado "Proveedor actualizado correctamente.", EST_OK
    EnfocarCelda CEL_NOMBRE
    Exit Sub

Falla:
    ErrorGeneral "editar el proveedor", Err.Number, Err.Description
End Sub

Public Sub EliminarProveedor()
    Dim ws As Worksheet
    Dim sel As Long, n As Long, i As Long
    Dim nom() As String, tel() As String
    Dim resp As VbMsgBoxResult

    On Error GoTo Falla
    PrepararHoja
    Set ws = HojaSistema()

    sel = SeleccionActual()
    If sel = 0 Then
        Aviso "Primero seleccione el proveedor a eliminar:" & vbCrLf & vbCrLf & _
              "1) Búsquelo con el botón BUSCAR." & vbCrLf & _
              "2) Haga clic sobre su fila en la lista de resultados." & vbCrLf & _
              "3) Presione ELIMINAR y confirme.", vbInformation
        Exit Sub
    End If

    n = LeerRegistros(nom, tel)
    If Not SeleccionVigente(sel, n, nom) Then
        Aviso "La selección ya no está vigente. Realice la búsqueda nuevamente.", vbExclamation
        ws.Range(CEL_SELECCION).Value = 0
        Exit Sub
    End If

    resp = MsgBox("¿Está seguro de que desea ELIMINAR este proveedor?" & vbCrLf & vbCrLf & _
                  "Nombre:     " & nom(sel) & vbCrLf & _
                  "Teléfono:   " & tel(sel) & vbCrLf & vbCrLf & _
                  "Esta acción no se puede deshacer.", _
                  vbYesNo + vbExclamation + vbDefaultButton2, TITULO_APP)
    If resp <> vbYes Then
        Estado "Eliminación cancelada.", EST_INFO
        Exit Sub
    End If

    For i = sel To n - 1
        nom(i) = nom(i + 1)
        tel(i) = tel(i + 1)
    Next i
    nom(n) = ""
    tel(n) = ""
    n = n - 1
    GuardarRegistros n, nom, tel

    ReiniciarFormulario
    LimpiarResultados
    MostrarTarjeta Raya(), Raya()
    Estado "Proveedor eliminado correctamente.", EST_OK
    EnfocarCelda CEL_BUSCAR
    Exit Sub

Falla:
    ErrorGeneral "eliminar el proveedor", Err.Number, Err.Description
End Sub

Public Sub OrdenarProveedores()
    Dim n As Long, i As Long, j As Long
    Dim nom() As String, tel() As String
    Dim clave() As String
    Dim idx() As Long
    Dim kClave As String, kNom As String, kTel As String

    On Error GoTo Falla
    PrepararHoja

    n = LeerRegistros(nom, tel)
    If n < 2 Then
        Aviso "Se necesitan al menos 2 proveedores registrados para ordenar la lista.", vbInformation
        Exit Sub
    End If

    ReDim clave(1 To n)
    For i = 1 To n
        clave(i) = Normalizar(nom(i))
    Next i

    ' Ordenamiento por insercion (estable), sin distinguir mayusculas ni acentos
    For i = 2 To n
        kClave = clave(i)
        kNom = nom(i)
        kTel = tel(i)
        j = i - 1
        Do While j >= 1
            If StrComp(clave(j), kClave, vbBinaryCompare) > 0 Then
                clave(j + 1) = clave(j)
                nom(j + 1) = nom(j)
                tel(j + 1) = tel(j)
                j = j - 1
            Else
                Exit Do
            End If
        Loop
        clave(j + 1) = kClave
        nom(j + 1) = kNom
        tel(j + 1) = kTel
    Next i

    GuardarRegistros n, nom, tel

    ReiniciarFormulario
    ReDim idx(1 To n)
    For i = 1 To n
        idx(i) = i
    Next i
    PintarResultados n, idx, nom, tel
    MostrarTarjeta nom(1), tel(1)
    Estado n & " proveedores ordenados de la A a la Z.", EST_OK
    Exit Sub

Falla:
    ErrorGeneral "ordenar los proveedores", Err.Number, Err.Description
End Sub

Public Sub LimpiarPantalla()
    Dim ws As Worksheet

    On Error GoTo Falla
    PrepararHoja
    Set ws = HojaSistema()

    Application.EnableEvents = False
    ws.Range(CEL_BUSCAR).Value = ""
    ws.Range(CEL_NOMBRE).Value = ""
    ws.Range(CEL_TELEFONO).Value = ""
    ws.Range(CEL_SELECCION).Value = 0
    Application.EnableEvents = True

    LimpiarResultados
    MostrarTarjeta Raya(), Raya()
    Estado "Listo. Escriba un nombre en el buscador o complete el formulario.", EST_INFO
    EnfocarCelda CEL_BUSCAR
    Exit Sub

Falla:
    ErrorGeneral "limpiar la pantalla", Err.Number, Err.Description
End Sub

' Se ejecuta al abrir el libro: deja la pantalla limpia y protegida.
Public Sub IniciarSistema()
    On Error Resume Next
    HojaSistema().Activate
    LimpiarPantalla
End Sub

' Llamada desde el evento de la hoja SISTEMA al hacer clic en una fila de resultados.
Public Sub SeleccionarResultado(ByVal fila As Long)
    Dim ws As Worksheet
    Dim v As Variant
    Dim idx As Long, n As Long
    Dim nom() As String, tel() As String

    On Error GoTo Falla
    PrepararHoja
    Set ws = HojaSistema()
    v = ws.Cells(fila, RES_COL_NUM).Value
    If IsError(v) Then Exit Sub
    If IsEmpty(v) Then Exit Sub
    If Not IsNumeric(v) Then Exit Sub
    idx = CLng(v)

    n = LeerRegistros(nom, tel)
    If idx < 1 Or idx > n Then Exit Sub
    If Normalizar(nom(idx)) <> Normalizar(TextoCelda(ws.Cells(fila, RES_COL_NOM))) Then
        Estado "La lista está desactualizada. Presione BUSCAR nuevamente.", EST_ERROR
        Exit Sub
    End If

    ws.Range(CEL_NOMBRE).Value = nom(idx)
    ws.Range(CEL_TELEFONO).Value = tel(idx)
    ws.Range(CEL_SELECCION).Value = idx
    MostrarTarjeta nom(idx), tel(idx)
    Estado "Proveedor seleccionado. Modifique los datos y presione EDITAR, o presione ELIMINAR.", EST_INFO
    Exit Sub

Falla:
    Application.EnableEvents = True
End Sub

'==========================================================================
'  ACCESO A DATOS (hoja BASE DE DATOS)
'==========================================================================

' Lee todos los registros no vacios. Devuelve la cantidad; los arreglos
' quedan dimensionados 1..MAX+1 (un lugar extra para agregar).
Private Function LeerRegistros(ByRef nom() As String, ByRef tel() As String) As Long
    Dim ws As Worksheet
    Dim r As Long, n As Long
    Dim a As String, b As String

    Set ws = HojaBD()
    ReDim nom(1 To MAX_PROVEEDORES + 1)
    ReDim tel(1 To MAX_PROVEEDORES + 1)
    For r = BD_FILA_INICIO To BD_FILA_INICIO + MAX_PROVEEDORES - 1
        a = Trim$(TextoCelda(ws.Cells(r, 1)))
        b = Trim$(TextoCelda(ws.Cells(r, 2)))
        If Len(a) > 0 Or Len(b) > 0 Then
            n = n + 1
            nom(n) = a
            tel(n) = b
        End If
    Next r
    LeerRegistros = n
End Function

' Reescribe la tabla completa (compactada) y guarda el libro en disco.
Private Sub GuardarRegistros(ByVal n As Long, ByRef nom() As String, ByRef tel() As String)
    Dim ws As Worksheet
    Dim i As Long, r As Long

    Set ws = HojaBD()
    Application.ScreenUpdating = False
    With ws.Range(ws.Cells(BD_FILA_INICIO, 1), ws.Cells(BD_FILA_INICIO + MAX_PROVEEDORES - 1, 2))
        .NumberFormat = "@"
        .ClearContents
    End With
    For i = 1 To n
        r = BD_FILA_INICIO + i - 1
        ws.Cells(r, 1).Value = nom(i)
        ws.Cells(r, 2).Value = tel(i)
    Next i
    Application.ScreenUpdating = True

    If Not GuardarLibro() Then
        Aviso "Los cambios se registraron, pero no se pudo guardar el archivo en disco." & _
              vbCrLf & "Verifique que el archivo no sea de solo lectura y guárdelo manualmente (Ctrl+G).", vbExclamation
    End If
End Sub

Private Function GuardarLibro() As Boolean
    On Error Resume Next
    If ThisWorkbook.ReadOnly Then
        GuardarLibro = False
    Else
        ThisWorkbook.Save
        GuardarLibro = (Err.Number = 0)
    End If
End Function

'==========================================================================
'  VALIDACION Y DUPLICADOS
'==========================================================================

' Devuelve "" si los datos son validos o el mensaje de error.
Private Function ValidarDatos(ByVal nombre As String, ByVal telefono As String) As String
    Dim i As Long, dig As String

    If Len(nombre) = 0 And Len(telefono) = 0 Then
        ValidarDatos = "Complete el nombre y el número de teléfono del proveedor."
        Exit Function
    End If
    If Len(nombre) = 0 Then
        ValidarDatos = "Debe ingresar el nombre del proveedor."
        Exit Function
    End If
    If Len(telefono) = 0 Then
        ValidarDatos = "Debe ingresar el número de teléfono del proveedor."
        Exit Function
    End If
    If Len(nombre) < 2 Then
        ValidarDatos = "El nombre del proveedor es demasiado corto (mínimo 2 caracteres)."
        Exit Function
    End If
    If Len(nombre) > 80 Then
        ValidarDatos = "El nombre del proveedor no puede superar los 80 caracteres."
        Exit Function
    End If
    If Left$(nombre, 1) = "=" Then
        ValidarDatos = "El nombre del proveedor no puede comenzar con el signo ""=""."
        Exit Function
    End If
    For i = 1 To Len(telefono)
        If InStr(1, "0123456789 +-()./", Mid$(telefono, i, 1), vbBinaryCompare) = 0 Then
            ValidarDatos = "El teléfono solo puede contener números, espacios y los símbolos + - ( ) . /"
            Exit Function
        End If
    Next i
    dig = SoloDigitos(telefono)
    If Len(dig) < 6 Or Len(dig) > 20 Then
        ValidarDatos = "El teléfono debe tener entre 6 y 20 dígitos."
        Exit Function
    End If
End Function

' Busca un registro con el mismo nombre o el mismo telefono (ignorando el
' registro "ignorar"). Devuelve "" si no hay duplicado.
Private Function BuscarDuplicado(ByVal n As Long, ByRef nom() As String, ByRef tel() As String, _
                                 ByVal nombre As String, ByVal telefono As String, _
                                 ByVal ignorar As Long) As String
    Dim i As Long
    Dim kNombre As String, kTel As String

    kNombre = Normalizar(nombre)
    kTel = SoloDigitos(telefono)
    For i = 1 To n
        If i <> ignorar Then
            If Normalizar(nom(i)) = kNombre Then
                BuscarDuplicado = "Ya existe un proveedor con ese nombre:" & vbCrLf & _
                                  nom(i) & "  (Tel. " & tel(i) & ")"
                Exit Function
            End If
            If Len(kTel) > 0 Then
                If SoloDigitos(tel(i)) = kTel Then
                    BuscarDuplicado = "Ese número de teléfono ya está registrado para:" & vbCrLf & _
                                      nom(i) & "  (Tel. " & tel(i) & ")"
                    Exit Function
                End If
            End If
        End If
    Next i
End Function

' Comprueba que el registro seleccionado siga siendo el mismo que se ve en pantalla.
Private Function SeleccionVigente(ByVal sel As Long, ByVal n As Long, ByRef nom() As String) As Boolean
    If sel < 1 Or sel > n Then Exit Function
    SeleccionVigente = (Normalizar(nom(sel)) = Normalizar(TextoCelda(HojaSistema().Range(CEL_TARJ_NOMBRE))))
End Function

'==========================================================================
'  INTERFAZ
'==========================================================================

Private Sub PintarResultados(ByVal total As Long, ByRef idx() As Long, _
                             ByRef nom() As String, ByRef tel() As String)
    Dim ws As Worksheet
    Dim i As Long, filas As Long, r As Long

    Set ws = HojaSistema()
    LimpiarResultados
    filas = total
    If filas > RES_MAX_FILAS Then filas = RES_MAX_FILAS
    For i = 1 To filas
        r = RES_FILA_INICIO + i - 1
        ws.Cells(r, RES_COL_NUM).Value = idx(i)
        ws.Cells(r, RES_COL_NOM).Value = nom(idx(i))
        ws.Cells(r, RES_COL_TEL).Value = tel(idx(i))
    Next i
End Sub

Private Sub LimpiarResultados()
    Dim ws As Worksheet
    Set ws = HojaSistema()
    ws.Range(ws.Cells(RES_FILA_INICIO, RES_COL_NUM), _
             ws.Cells(RES_FILA_INICIO + RES_MAX_FILAS - 1, RES_COL_TEL)).ClearContents
End Sub

Private Sub MostrarTarjeta(ByVal nombre As String, ByVal telefono As String)
    Dim ws As Worksheet
    Set ws = HojaSistema()
    ws.Range(CEL_TARJ_NOMBRE).Value = nombre
    ws.Range(CEL_TARJ_TEL).Value = telefono
End Sub

Private Sub Estado(ByVal texto As String, ByVal tipo As Long)
    With HojaSistema().Range(CEL_ESTADO)
        .Value = texto
        Select Case tipo
            Case EST_OK
                .Font.Color = RGB(0, 137, 123)
            Case EST_ERROR
                .Font.Color = RGB(192, 57, 43)
            Case Else
                .Font.Color = RGB(31, 95, 174)
        End Select
    End With
End Sub

Private Sub ReiniciarFormulario()
    Dim ws As Worksheet
    Set ws = HojaSistema()
    ws.Range(CEL_NOMBRE).Value = ""
    ws.Range(CEL_TELEFONO).Value = ""
    ws.Range(CEL_SELECCION).Value = 0
End Sub

Private Function SeleccionActual() As Long
    Dim v As Variant
    v = HojaSistema().Range(CEL_SELECCION).Value
    If IsError(v) Then Exit Function
    If IsEmpty(v) Then Exit Function
    If Not IsNumeric(v) Then Exit Function
    SeleccionActual = CLng(v)
End Function

Private Sub EnfocarCelda(ByVal direccion As String)
    On Error Resume Next
    HojaSistema().Activate
    HojaSistema().Range(direccion).Select
End Sub

' Protege la hoja SISTEMA (solo se pueden editar las celdas de entrada).
' UserInterfaceOnly permite que las macros escriban sin desproteger.
Private Sub PrepararHoja()
    Dim ws As Worksheet
    On Error Resume Next
    Set ws = HojaSistema()
    ws.Unprotect
    ws.Protect DrawingObjects:=False, Contents:=True, Scenarios:=False, UserInterfaceOnly:=True
    ws.EnableSelection = xlNoRestrictions
End Sub

Private Sub Aviso(ByVal mensaje As String, ByVal icono As Long)
    MsgBox mensaje, vbOKOnly + icono, TITULO_APP
End Sub

Private Sub ErrorGeneral(ByVal accion As String, ByVal numero As Long, ByVal descripcion As String)
    Application.ScreenUpdating = True
    Application.EnableEvents = True
    MsgBox "Ocurrió un error al " & accion & "." & vbCrLf & vbCrLf & _
           "Detalle: " & descripcion & " (error " & numero & ")", vbCritical, TITULO_APP
End Sub

Private Function HojaSistema() As Worksheet
    Set HojaSistema = ThisWorkbook.Worksheets(HOJA_SISTEMA)
End Function

Private Function HojaBD() As Worksheet
    Set HojaBD = ThisWorkbook.Worksheets(HOJA_BD)
End Function

'==========================================================================
'  UTILIDADES DE TEXTO
'==========================================================================

Private Function Raya() As String
    Raya = ChrW(8212)
End Function

Private Function TextoCelda(ByVal celda As Range) As String
    Dim v As Variant
    v = celda.Value
    If IsError(v) Then Exit Function
    If IsNull(v) Then Exit Function
    If IsEmpty(v) Then Exit Function
    TextoCelda = CStr(v)
End Function

Private Function LimpiarNombre(ByVal s As String) As String
    s = Replace(s, vbCr, " ")
    s = Replace(s, vbLf, " ")
    s = Replace(s, vbTab, " ")
    s = Replace(s, ChrW(160), " ")
    s = Trim$(s)
    Do While InStr(1, s, "  ", vbBinaryCompare) > 0
        s = Replace(s, "  ", " ")
    Loop
    LimpiarNombre = s
End Function

Private Function LimpiarTelefono(ByVal s As String) As String
    LimpiarTelefono = LimpiarNombre(s)
End Function

Private Function SoloDigitos(ByVal s As String) As String
    Dim i As Long, c As String, r As String
    For i = 1 To Len(s)
        c = Mid$(s, i, 1)
        If c >= "0" And c <= "9" Then r = r & c
    Next i
    SoloDigitos = r
End Function

' Minusculas, sin acentos (n = ñ), espacios simples: para buscar y comparar.
Private Function Normalizar(ByVal texto As String) As String
    Dim origen As String, destino As String
    Dim i As Long, pos As Long
    Dim c As String, r As String

    origen = ChrW(225) & ChrW(224) & ChrW(228) & ChrW(226) & ChrW(227) & _
             ChrW(233) & ChrW(232) & ChrW(235) & ChrW(234) & _
             ChrW(237) & ChrW(236) & ChrW(239) & ChrW(238) & _
             ChrW(243) & ChrW(242) & ChrW(246) & ChrW(244) & ChrW(245) & _
             ChrW(250) & ChrW(249) & ChrW(252) & ChrW(251) & _
             ChrW(241) & ChrW(231)
    destino = "aaaaaeeeeiiiiooooouuuunc"

    texto = LCase$(Trim$(texto))
    For i = 1 To Len(texto)
        c = Mid$(texto, i, 1)
        pos = InStr(1, origen, c, vbBinaryCompare)
        If pos > 0 Then c = Mid$(destino, pos, 1)
        r = r & c
    Next i
    Do While InStr(1, r, "  ", vbBinaryCompare) > 0
        r = Replace(r, "  ", " ")
    Loop
    Normalizar = r
End Function
