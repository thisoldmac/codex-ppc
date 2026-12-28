# Emit paired Rust import names and PPC Darwin adapters from the pinned C API.
import re
header = open('../vendor2/tree-sitter-0.25.10/include/tree_sitter/api.h').read()
header = re.compile(r'/\*.*?\*/',re.S).sub('',header)
out = open('tree-abi.c','w')
out.write('''#include <tree_sitter/api.h>
// rustc passes aggregates indirectly in both directions on this target.
typedef const char *(*RustRead)(void *, uint32_t, const TSPoint *, uint32_t *);
static const char *read_rust(void *ctx, uint32_t index, TSPoint pos, uint32_t *size) {
    TSInput *in = ctx;
    return ((RustRead)in->read)(in->payload,index,&pos,size);
}
''')
names = []
for ret, name, params in re.findall(r'^([\w *]+?)(ts_\w+)\(([^();]*)\);',header,re.M):
    if not re.search(r"TS(Input|Node|Point|ParseOptions|Logger|QueryCursorOptions) +[a-z]",params):continue
    decl, args, pre = [], [], []
    for param in params.split(','):
        param = param.strip()
        var = re.search(r'\w+$',param).group()
        kind = param[:-len(var)].strip()
        if kind in ('TSInput','TSNode','TSPoint','TSParseOptions','TSLogger','TSQueryCursorOptions'):
            decl.append('const '+kind+' *'+var)
            if kind=='TSInput':
                pre.append('TSInput adapted = *%s; adapted.payload = (void*)%s; adapted.read = read_rust;'%(var,var))
                args.append('adapted')
            else: args.append('*'+var)
        else:
            decl.append(param)
            args.append(var)
    if decl == [p.strip() for p in params.split(',')]:continue
    names.append('_'+name)
    out.write('%s g5_%s(%s) { %s %s%s(%s); }\n'%(ret,name,', '.join(decl),' '.join(pre),'' if ret.strip()=='void' else 'return ',name,', '.join(args)))
assert '_ts_parser_parse_with_options' in names and '_ts_node_child' in names
open('../tools/tree_imports.py','w').write('INDIRECT = frozenset(%r)\n'%names)
