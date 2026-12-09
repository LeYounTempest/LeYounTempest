Option Explicit

' Al hacer clic sobre una fila de la lista de resultados (F14:H28)
' se selecciona ese proveedor y se carga en el formulario.
Private Sub Worksheet_SelectionChange(ByVal Target As Range)
    Dim rng As Range

    On Error GoTo Salir
    If Target.Cells.Count <> 1 Then Exit Sub
    Set rng = Intersect(Target, Me.Range("F14:H28"))
    If rng Is Nothing Then Exit Sub

    Application.EnableEvents = False
    modDirectorio.SeleccionarResultado Target.Row
Salir:
    Application.EnableEvents = True
End Sub
