"""Link-only copies of big-endian 32-bit Mach-O files on Leopard.

Keep sections, symbol order, flags, and relocation indices unchanged. Replace
long Rust v0 names consistently across one static link. Never install these
archives into Cargo's cache or use them as a library ABI.
"""
import os, struct, subprocess
from io import BytesIO as StringIO
from tree_imports import INDIRECT

TREE_NAMES = {s.encode() for s in INDIRECT}

class LinkInputs(object):
    def __init__(self, root):
        self.root = root
        self.names = {}
        self.paths = {}
        if not os.path.isdir(root):
            os.makedirs(root)

    def compact(self, path):
        out = os.path.join(self.root, os.path.basename(path))
        if out in self.paths:
            if self.paths[out] != path:
                raise ValueError('ambiguous link input: ' + path)
            return out
        self.paths[out] = path
        src = open(path, 'rb')
        dst = open(out + '.tmp', 'wb')
        if path.endswith('.rlib'):
            self.archive(src, dst)
        else:
            dst.write(self.obj(src.read()))
        dst.close()
        src.close()
        os.rename(out + '.tmp',out)
        return out

    def archive(self, src, dst):
        magic = src.read(8)
        if magic != b'!<arch>\n':
            raise ValueError(src.name)
        dst.write(magic)
        while True:
            h = src.read(60)
            if not h:
                return
            if h[58:] != b'`\n':
                raise ValueError(src.name)
            size = int(h[48:58])
            name = h[:16].strip().rstrip(b'/')
            prefix = b''
            if name.startswith(b'#1/'):
                prefix = src.read(int(name[3:]))
                name = prefix.rstrip(b'\x00')
            count = size - len(prefix)
            if name.startswith(b'__.SYMDEF') or name in (b'lib.rmeta',b'lib.rmeta-link'):
                src.seek(count + size%2,1)
                continue
            obj = src.read(count)
            if len(obj) != count:
                raise IOError(src.name)
            if size%2:
                src.read(1)
            result = self.obj(obj, name.endswith(b".rcgu.o"))
            size = len(prefix)+len(result)
            dst.write(h[:48] + (b'%-10d' % size) + h[58:] + prefix)
            dst.write(result)
            if size%2:
                dst.write(b'\n')

    def obj(self, data, rust=True):
        magic,cpu,sub,kind,ncmds = struct.unpack('>5I', data[:20])
        if (magic,cpu,kind) != (0xfeedface,18,1):
            raise ValueError('expected 32-bit PowerPC object')
        pos = 28
        for i in range(ncmds):
            cmd,size = struct.unpack('>II', data[pos:pos+8])
            if cmd == 2:
                break
            pos += size
        else:
            return data
        off,count,base,length = struct.unpack('>4I',data[pos+8:pos+24])
        if not count:
            return data
        if not (pos+24 <= off <= off+count*12 <= base <= base+length <= len(data) < base+length+8):
            raise ValueError('unexpected Mach-O symbol layout')
        symbols,strings = StringIO(),StringIO()
        strings.write(b' \x00')
        offsets = {0:0}
        def relocate(index):
            if index not in offsets:
                if index >= length:
                    raise ValueError('string index')
                start = base + index
                name = data[start:data.index(b'\x00',start,base+length)]
                # Adapt only Rust object imports. Native objects use the system ABI.
                if rust and name == b'_CFStringGetBytes':
                    name = b'_g5_string_bytes'
                if rust and name in TREE_NAMES:
                    name = b'_g5' + name
                if rust and name == b'_poll':
                    name = b'_g5_poll'
                if name.startswith(b'__g5rust_'):
                    raise ValueError('reserved name already used')
                if name.startswith(b'__R') and len(name)>48:
                    name = self.names.setdefault(name, b'__g5rust_%x' % len(self.names))
                offsets[index] = strings.tell()
                strings.write(name + b'\x00')
            return offsets[index]
        for n in range(off,off+count*12,12):
            idx,typ,sect,desc,value = struct.unpack('>IBBHI',data[n:n+12])
            idx = relocate(idx)
            if (typ & 0xee) == 0x0a: # N_INDR names the alias target by string index
                value = relocate(value)
            symbols.write(struct.pack('>IBBHI',idx,typ,sect,desc,value))
        strings.write(b'\x00' * ((-strings.tell())%8))
        return b''.join([data[:pos+20],struct.pack('>I',strings.tell()),
                        data[pos+24:off],symbols.getvalue(),data[off+count*12:base],
                        strings.getvalue()])
