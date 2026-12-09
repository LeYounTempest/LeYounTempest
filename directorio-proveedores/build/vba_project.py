"""
Generador de vbaProject.bin (MS-OVBA + MS-CFB) sin depender de Excel.

Construye un proyecto VBA "solo codigo fuente" (sin cache de rendimiento / p-code):
Excel lo compila al abrir el libro. Es el mismo enfoque que usan EPPlus y otras
librerias que generan macros sin tener Excel instalado.
"""
import math
import struct

# --------------------------------------------------------------------------
#  Compresion MS-OVBA (2.4.1)
# --------------------------------------------------------------------------

def _ceil_log2(x):
    return 0 if x <= 1 else math.ceil(math.log2(x))


def _compress_chunk(chunk):
    n = len(chunk)
    body = bytearray()
    i = 0
    while i < n:
        flag_pos = len(body)
        body.append(0)
        flags = 0
        for bit in range(8):
            if i >= n:
                break
            best_len, best_off = 0, 0
            if i > 0:
                offset_bits = max(_ceil_log2(i), 4)
                length_bits = 16 - offset_bits
                max_len = (0xFFFF >> offset_bits) + 3
                max_off = min(i, 1 << offset_bits)
                for off in range(1, max_off + 1):
                    k = 0
                    while (k < max_len and i + k < n and
                           chunk[i + k] == chunk[i - off + k]):
                        k += 1
                    if k > best_len:
                        best_len, best_off = k, off
                        if k == max_len:
                            break
            if best_len >= 3:
                token = ((best_off - 1) << length_bits) | (best_len - 3)
                body += struct.pack('<H', token)
                flags |= 1 << bit
                i += best_len
            else:
                body.append(chunk[i])
                i += 1
        body[flag_pos] = flags
    if len(body) > 4096:  # incompresible: chunk crudo de 4096 bytes
        raw = bytes(chunk) + b'\x00' * (4096 - n)
        return struct.pack('<H', (4098 - 3) | (0b011 << 12)) + raw
    size = len(body) + 2
    header = ((size - 3) & 0x0FFF) | (0b011 << 12) | 0x8000
    return struct.pack('<H', header) + bytes(body)


def ovba_compress(data):
    out = bytearray([0x01])
    pos = 0
    if not data:
        return bytes(out)
    while pos < len(data):
        out += _compress_chunk(data[pos:pos + 4096])
        pos += 4096
    return bytes(out)


# --------------------------------------------------------------------------
#  Contenedor OLE / Compound File Binary (v3, sectores de 512 bytes)
# --------------------------------------------------------------------------

SECTOR = 512
MINI = 64
FREE, ENDCHAIN, FATSECT = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD
NOSTREAM = 0xFFFFFFFF


class _Entry:
    def __init__(self, name, kind, data=b'', parent=None):
        self.name, self.kind, self.data, self.parent = name, kind, data, parent
        self.children = []
        self.sid = 0
        self.left = self.right = self.child = NOSTREAM
        self.color = 1  # 1 = negro, 0 = rojo
        self.start = ENDCHAIN
        self.size = len(data)


def _cfb_key(e):
    return (len(e.name), e.name.upper())


def _build_tree(entries):
    """Arbol binario balanceado con colores rojo-negro validos."""
    if not entries:
        return NOSTREAM
    ordered = sorted(entries, key=_cfb_key)
    depth_max = max(0, math.ceil(math.log2(len(ordered) + 1)) - 1)
    perfect = len(ordered) == (1 << (depth_max + 1)) - 1

    def rec(lo, hi, depth):
        if lo > hi:
            return NOSTREAM
        mid = (lo + hi) // 2
        e = ordered[mid]
        e.color = 0 if (not perfect and depth == depth_max) else 1
        e.left = rec(lo, mid - 1, depth + 1)
        e.right = rec(mid + 1, hi, depth + 1)
        return e.sid
    return rec(0, len(ordered) - 1, 0)


def build_cfb(streams):
    """streams: lista de (ruta 'A/B', bytes). Los directorios intermedios se crean solos."""
    root = _Entry('Root Entry', 5)
    nodes = {'': root}
    allentries = [root]

    def ensure_storage(path):
        if path in nodes:
            return nodes[path]
        parent_path, _, name = path.rpartition('/')
        parent = ensure_storage(parent_path)
        e = _Entry(name, 1, parent=parent)
        parent.children.append(e)
        nodes[path] = e
        allentries.append(e)
        return e

    for path, data in streams:
        parent_path, _, name = path.rpartition('/')
        parent = ensure_storage(parent_path)
        e = _Entry(name, 2, data, parent)
        parent.children.append(e)
        allentries.append(e)

    for i, e in enumerate(allentries):
        e.sid = i
    for e in allentries:
        if e.kind in (5, 1):
            e.child = _build_tree(e.children)

    # --- mini stream ---
    ministream = bytearray()
    minifat = []
    for e in allentries:
        if e.kind == 2 and e.size < 4096:
            nsec = max(1, math.ceil(e.size / MINI))
            e.start = len(minifat)
            for k in range(nsec):
                minifat.append(len(minifat) + 1 if k < nsec - 1 else ENDCHAIN)
            ministream += e.data + b'\x00' * (nsec * MINI - e.size)
    root.size = len(ministream)

    # --- reparto de sectores ---
    n_dir = math.ceil(len(allentries) * 128 / SECTOR)
    n_minifat = math.ceil(len(minifat) * 4 / SECTOR) if minifat else 0
    n_mini = math.ceil(len(ministream) / SECTOR) if ministream else 0
    big = [e for e in allentries if e.kind == 2 and e.size >= 4096]
    n_big = sum(math.ceil(e.size / SECTOR) for e in big)
    base = n_dir + n_minifat + n_mini + n_big
    n_fat = 1
    while (base + n_fat) > n_fat * (SECTOR // 4):
        n_fat += 1
    if n_fat > 109:
        raise ValueError('Proyecto demasiado grande')

    fat = [FREE] * (n_fat * (SECTOR // 4))
    sectors = []  # (indice, bytes)
    nxt = [0]

    def alloc(data):
        count = max(1, math.ceil(len(data) / SECTOR))
        first = nxt[0]
        padded = data + b'\x00' * (count * SECTOR - len(data))
        for k in range(count):
            fat[first + k] = first + k + 1 if k < count - 1 else ENDCHAIN
            sectors.append(padded[k * SECTOR:(k + 1) * SECTOR])
        nxt[0] += count
        return first

    # directorio (se completa despues de conocer los inicios)
    dir_first = nxt[0]
    nxt[0] += n_dir
    for k in range(n_dir):
        fat[dir_first + k] = dir_first + k + 1 if k < n_dir - 1 else ENDCHAIN
        sectors.append(None)
    minifat_first = ENDCHAIN
    if minifat:
        raw = b''.join(struct.pack('<I', v) for v in minifat)
        minifat_first = alloc(raw)
    if ministream:
        root.start = alloc(bytes(ministream))
    else:
        root.start = ENDCHAIN
    for e in big:
        e.start = alloc(e.data)
    fat_first = nxt[0]
    for k in range(n_fat):
        fat[fat_first + k] = FATSECT
        sectors.append(None)
    nxt[0] += n_fat

    # --- directorio ---
    dir_bytes = bytearray()
    for e in allentries:
        nm = e.name.encode('utf-16-le') + b'\x00\x00'
        ent = bytearray(128)
        ent[0:len(nm)] = nm
        struct.pack_into('<H', ent, 64, len(nm))
        ent[66] = e.kind
        ent[67] = e.color if e.kind != 5 else 1
        struct.pack_into('<III', ent, 68, e.left, e.right, e.child)
        struct.pack_into('<I', ent, 116, e.start)
        struct.pack_into('<Q', ent, 120, e.size)
        dir_bytes += ent
    while len(dir_bytes) < n_dir * SECTOR:
        ent = bytearray(128)
        struct.pack_into('<III', ent, 68, NOSTREAM, NOSTREAM, NOSTREAM)
        dir_bytes += ent
    for k in range(n_dir):
        sectors[dir_first + k] = bytes(dir_bytes[k * SECTOR:(k + 1) * SECTOR])

    fat_bytes = b''.join(struct.pack('<I', v) for v in fat)
    for k in range(n_fat):
        sectors[fat_first + k] = fat_bytes[k * SECTOR:(k + 1) * SECTOR]

    # --- cabecera ---
    hdr = bytearray(SECTOR)
    hdr[0:8] = bytes.fromhex('D0CF11E0A1B11AE1')
    struct.pack_into('<HHHHH', hdr, 24, 0x003E, 0x0003, 0xFFFE, 9, 6)
    struct.pack_into('<I', hdr, 40, 0)               # sectores de directorio (v3 = 0)
    struct.pack_into('<I', hdr, 44, n_fat)
    struct.pack_into('<I', hdr, 48, dir_first)
    struct.pack_into('<I', hdr, 52, 0)
    struct.pack_into('<I', hdr, 56, 4096)
    struct.pack_into('<I', hdr, 60, minifat_first)
    struct.pack_into('<I', hdr, 64, n_minifat)
    struct.pack_into('<I', hdr, 68, ENDCHAIN)        # DIFAT
    struct.pack_into('<I', hdr, 72, 0)
    for k in range(109):
        struct.pack_into('<I', hdr, 76 + 4 * k, fat_first + k if k < n_fat else FREE)
    return bytes(hdr) + b''.join(sectors)


# --------------------------------------------------------------------------
#  Proyecto VBA (MS-OVBA)
# --------------------------------------------------------------------------

def _rec(rid, data=b''):
    return struct.pack('<HI', rid, len(data)) + data


def _dir_stream(modules):
    """modules: lista de (nombre, es_documento)."""
    d = bytearray()
    d += _rec(0x0001, struct.pack('<I', 1))            # SysKind: Win32
    d += _rec(0x0002, struct.pack('<I', 0x0409))       # LCID
    d += _rec(0x0014, struct.pack('<I', 0x0409))       # LCIDInvoke
    d += _rec(0x0003, struct.pack('<H', 1252))         # CodePage
    d += _rec(0x0004, b'VBAProject')
    d += _rec(0x0005) + _rec(0x0040)
    d += _rec(0x0006) + _rec(0x003D)
    d += _rec(0x0007, struct.pack('<I', 0))
    d += _rec(0x0008, struct.pack('<I', 0))
    d += struct.pack('<HIIH', 0x0009, 4, 0x52671F51, 0x0020)   # PROJECTVERSION
    d += _rec(0x000C) + _rec(0x003C)

    def reference(name, libid):
        out = _rec(0x0016, name.encode('cp1252')) + _rec(0x003E, name.encode('utf-16-le'))
        lib = libid.encode('cp1252')
        payload = struct.pack('<I', len(lib)) + lib + struct.pack('<IH', 0, 0)
        return out + _rec(0x000D, payload)

    d += reference('stdole', r'*\G{00020430-0000-C000-000000000046}#2.0#0#'
                             r'C:\Windows\System32\stdole2.tlb#OLE Automation')
    d += reference('Office', r'*\G{2DF8D04C-5BFA-101B-BDE5-00AA0044DE52}#2.0#0#'
                             r'C:\Program Files\Common Files\Microsoft Shared\OFFICE12\MSO.DLL#'
                             r'Microsoft Office 12.0 Object Library')

    d += _rec(0x000F, struct.pack('<H', len(modules)))
    d += _rec(0x0013, struct.pack('<H', 0xFFFF))
    for name, is_doc in modules:
        mb = name.encode('cp1252')
        mu = name.encode('utf-16-le')
        d += _rec(0x0019, mb) + _rec(0x0047, mu)
        d += _rec(0x001A, mb) + _rec(0x0032, mu)
        d += _rec(0x001C) + _rec(0x0048)
        d += _rec(0x0031, struct.pack('<I', 0))        # sin cache de rendimiento
        d += _rec(0x001E, struct.pack('<I', 0))
        d += _rec(0x002C, struct.pack('<H', 0xFFFF))
        d += _rec(0x0022 if is_doc else 0x0021)
        d += _rec(0x002B)
    d += _rec(0x0010)
    return ovba_compress(bytes(d))


# Los valores CMG/DPB/GC codifican "proyecto sin proteccion"; dependen del ID
# del proyecto, por eso se conserva el ID del proyecto de referencia generado por Excel.
PROJECT_ID = '{8D807122-0657-42C8-BC6F-4B5FD08031C9}'
CMG = 'DBD966ECE4F0E4F0E4F0E4F0'
DPB = '5557E86E18E919E919E9'
GC = 'CFCD72F0961011111111EE'


def build_vba_project(modules):
    """
    modules: lista de dicts {name, kind ('workbook'|'sheet'|'std'), code (str, \\n)}
    Devuelve los bytes de vbaProject.bin
    """
    attr_base = {'workbook': '0{00020819-0000-0000-C000-000000000046}',
                 'sheet': '0{00020820-0000-0000-C000-000000000046}'}
    streams = []
    module_list = []
    for m in modules:
        code = m['code'].replace('\r\n', '\n').replace('\n', '\r\n')
        if not code.endswith('\r\n'):
            code += '\r\n'
        if m['kind'] == 'std':
            src = code  # el .bas ya trae "Attribute VB_Name"
            if not src.startswith('Attribute VB_Name'):
                src = 'Attribute VB_Name = "%s"\r\n' % m['name'] + src
        else:
            header = ('Attribute VB_Name = "%s"\r\n'
                      'Attribute VB_Base = "%s"\r\n'
                      'Attribute VB_GlobalNameSpace = False\r\n'
                      'Attribute VB_Creatable = False\r\n'
                      'Attribute VB_PredeclaredId = True\r\n'
                      'Attribute VB_Exposed = True\r\n'
                      'Attribute VB_TemplateDerived = False\r\n'
                      'Attribute VB_Customizable = True\r\n') % (m['name'], attr_base[m['kind']])
            src = header + code
        streams.append(('VBA/' + m['name'], ovba_compress(src.encode('cp1252'))))
        module_list.append((m['name'], m['kind'] != 'std'))

    lines = ['ID="%s"' % PROJECT_ID]
    for name, is_doc in module_list:
        lines.append(('Document=%s/&H00000000' if is_doc else 'Module=%s') % name)
    lines += ['Name="VBAProject"', 'HelpContextID="0"', 'VersionCompatible32="393222000"',
              'CMG="%s"' % CMG, 'DPB="%s"' % DPB, 'GC="%s"' % GC, '',
              '[Host Extender Info]',
              '&H00000001={3832D640-CF90-11CF-8E43-00A0C911005A};VBE;&H00000000', '',
              '[Workspace]']
    for name, is_doc in module_list:
        lines.append('%s=%s' % (name, '0, 0, 0, 0, C' if is_doc else '110, 145, 994, 721, '))
    project = ('\r\n'.join(lines) + '\r\n').encode('cp1252')

    wm = bytearray()
    for name, _ in module_list:
        wm += name.encode('cp1252') + b'\x00' + name.encode('utf-16-le') + b'\x00\x00'
    wm += b'\x00\x00'

    all_streams = [
        ('PROJECT', project),
        ('PROJECTwm', bytes(wm)),
        ('VBA/dir', _dir_stream(module_list)),
        ('VBA/_VBA_PROJECT', b'\xCC\x61\xFF\xFF\x00\x00\x00'),
    ] + streams
    return build_cfb(all_streams)
