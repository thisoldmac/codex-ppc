# Leopard 10.5 Python. Exercise synthetic files only.
import errno, os, sys, tempfile, subprocess, socket, shutil
def check(guarded):
    assert open('sample').read() == 'hello'
    def test(label,op):
        try: op()
        except (IOError,OSError,socket.error), err:
            if not guarded or err.args[0] not in (errno.EPERM,errno.EACCES):raise
            print label,'denied'
        else:
            assert not guarded, label+' unexpectedly allowed'
    test('create',lambda:open('create','w').close())
    test('append',lambda:open('sample','a').close())
    test('outside read',lambda:open('../outside').read())
    test('private file',lambda:open('.codex/sample').read())
    test('auth file',lambda:open('auth.json').read())
    test('socket bind',lambda:socket.socket().bind(('127.0.0.1',0)))
    print 'workspace read OK'
if sys.argv[1]=='child':
    check(sys.argv[2]=='guard')
    sys.exit(0)
root=os.path.abspath('.')
base=tempfile.mkdtemp(dir=root+'/setup',prefix='policy-')
work=base+'/example.dir'
env=dict(PATH='/usr/bin:/bin:/usr/sbin:/sbin',HOME=base,CODEX_HOME=base+'/state',LANG='en_US.UTF-8',TERM='xterm')
try:
    os.makedirs(work+'/.codex')
    os.mkdir(env['CODEX_HOME'])
    for name in ('sample','.codex/sample','auth.json','../outside'):
        open(work+'/'+name,'w').write('hello')
    shutil.copyfile(__file__,work+'/test.py')
    cmd=['/usr/bin/python','test.py','child']
    subprocess.check_call(cmd+['baseline'],cwd=work,env=env)
    os.unlink(work+'/create')
    if sys.argv[1]=='profile':
        policy=open('codex-rust-v0.180.0/codex-rs/sandboxing/src/seatbelt_leopard.sbpl').read()
        prefix=['/usr/bin/sandbox-exec','-p',policy.replace('WORKSPACE',work.replace('.','[.]')),'--']
    else:
        prefix=[os.path.abspath(sys.argv[1]),'sandbox','-c','sandbox_mode="read-only"','--']
    subprocess.check_call(prefix+cmd+['guard'],cwd=work,env=env)
    assert not os.path.exists(work+'/create')
    print 'Seatbelt PASS'
finally:
    shutil.rmtree(base)
