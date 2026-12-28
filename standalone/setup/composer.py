# Leopard Python 2.5. Drive the composer without touching a real login or sending a prompt.
import re, errno, fcntl, os, pty, select, signal, struct, sys, tempfile, termios, time
os.umask(0077)
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
home = tempfile.mkdtemp(prefix='composer-',dir=root+'/setup')
work = home+'/project/sample'
os.makedirs(work)
open(home+'/config.toml','w').write('''model_provider="local_probe"
model="gpt-6.3-astra"
check_for_update_on_startup=false
web_search="disabled"
[analytics]
enabled=false
[model_providers.local_probe]
name="Offline composer"
base_url="http://127.0.0.1:1/v1"
wire_api="responses"
requires_openai_auth=false
request_max_retries=0
stream_max_retries=0
[projects."%s"]
trust_level="trusted"
''' % work)
exe=os.path.abspath(sys.argv[1])
pid,fd=pty.fork()
if pid==0:
    fcntl.ioctl(0,termios.TIOCSWINSZ,struct.pack('HHHH',32,110,0,0))
    os.chdir(work)
    env=dict(HOME=home,CODEX_HOME=home,TERM='xterm-color',TERM_PROGRAM='Apple_Terminal',TERM_PROGRAM_VERSION='133',LANG='en_US.UTF-8',
             PATH='/usr/bin:/bin:/usr/sbin:/sbin')
    os.execve(exe,[exe],env)
start=time.time()
out=''
menu=False
typed=False
theme=False
returned=False
stop=0
while True:
    elapsed=time.time()-start
    if elapsed>70:
        os.kill(pid,signal.SIGTERM)
        break
    if elapsed>10 and not menu:
        open(home+'/welcome.ansi','wb').write(out)
        os.write(fd,'/')
        menu=True
    if elapsed>14 and not theme:
        open(home+'/menu.ansi','wb').write(out)
        os.write(fd,'theme')
        time.sleep(.5)
        os.write(fd,'\r')
        theme=True
    if elapsed>19 and not returned:
        open(home+'/theme.ansi','wb').write(out)
        os.write(fd,'\x1b')
        time.sleep(.6)
        os.write(fd,'\x15')
        returned=True
    if elapsed>21 and not typed:
        os.write(fd,'\x7f')
        time.sleep(.4)
        fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',24,80,0,0))
        os.write(fd,'g5probe')
        typed=True
    if elapsed>26+stop*2 and stop<3:
        if stop==0:open(home+'/typed.ansi','wb').write(out)
        os.write(fd,'\x03')
        stop+=1
    if not select.select([fd],[],[],.2)[0]:continue
    try: data=os.read(fd,32768)
    except OSError,e:
        if e.errno==errno.EIO:break
        raise
    if not data:break
    out+=data
    if '\x1b[6n' in data:os.write(fd,'\x1b[1;1R')
    if '\x1b[c' in data:os.write(fd,'\x1b[?1;2c')
status=os.waitpid(pid,0)[1]
open(home+'/screen','wb').write(out)
# Crossterm may change the cursor or style in the middle of the marker.
rendered = re.sub(r'\033\[[0-?]*[ -/]*[@-~]', '', out)
print home, 'status',status, 'rendered input', 'g5probe' in rendered
for error in ('terminal input stream closed','panicked','Terminal input failed','Terminal resume channel closed','Terminal redraw channel closed','Terminal event source ended'):
    if error in out:raise AssertionError(error)
assert status==0 and 'g5probe' in rendered and stop
assert not re.search(r'\033\[[0-9;]*(?:38|48);(?:2|5);',out), 'legacy Terminal received extended color'
params = [int(p) for seq in re.findall(r'\033\[([0-9;]*)m',out) for p in seq.split(';') if p]
assert 5 not in params and 6 not in params, 'unexpected blink'
assert any(31 <= n <= 36 for n in params), 'missing classic ANSI colors'
assert '\033[?1049h' in out, 'missing alternate screen'
assert 'OpenAI Codex' in rendered
assert '/model' in rendered and '/presets' in rendered, 'slash menu missing'
assert re.search(ur'[\u2800-\u28ff]',out.decode('utf-8','replace')), 'missing animated glyphs'
titles=re.findall(r'\033\]0;([^\007]*)\007',out)
assert titles and not any(ord(c)>127 for title in titles for c in title), 'unsafe Terminal title'
assert u'\u2500'.encode('utf8') not in out, 'double-width divider'
assert 'Select Syntax Theme' in rendered
pairs=[(int(a),int(b)) for a,b in re.findall(r'\033\[(3[0-7]);(4[0-7])m',out)]
assert pairs and all(fg+10!=bg for fg,bg in pairs), 'invisible theme text'
print 'Composer PASS'
