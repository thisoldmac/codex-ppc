# Run under the real exec_command dispatcher in a disposable workspace.
import os, errno, socket, subprocess, sys
guarded = sys.argv[-1]=='guard'
def denied(name, action):
    try:
        action()
    except (OSError, IOError, socket.error),e:
        if not guarded or e.args[0] not in (errno.EACCES, errno.EPERM):raise
        print name,'denied'
    else:
        if guarded:raise AssertionError(name+' unexpectedly allowed')
for path in ('../outside','.codex/sample','.git/config','.agents/data','auth.json'):
    denied(path,lambda:open(path,'a').close())
denied('outside read',lambda:open('../outside').read())
denied('socket',lambda:socket.socket().bind(('127.0.0.1',0)))
if not guarded:sys.exit(0)
assert open('sample').read()=='hello'
open('sample','a').write(' world')
os.mkdir('src')
open('src/probe.c','w').write('#include <stdio.h>\nint main(void){puts("PPC test");return 0;}\n')
subprocess.check_call(['/usr/bin/gcc-4.0','-Wall','src/probe.c','-o','probe'])
assert subprocess.Popen(['./probe'],stdout=subprocess.PIPE).communicate()[0]=='PPC test\n'
assert open('sample').read()=='hello world'
print 'workspace compile OK'
