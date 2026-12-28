# Leopard Python 2.5. Test just the protocol, without sending anything to a model.
import re, os, sys, subprocess, time, threading, signal, tempfile
from BaseHTTPServer import HTTPServer, BaseHTTPRequestHandler
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
binary = os.path.abspath(sys.argv[1])
folder = tempfile.mkdtemp(dir=root+'/setup',prefix='loopback-')
token = os.urandom(8).encode('hex')
reply = 'loopback-' + os.urandom(8).encode('hex')
writable = '--workspace-write' in sys.argv
guard = writable or '--guard' in sys.argv
work = folder
if guard:
    import shutil
    work=folder+'/project/example.dir'
    os.makedirs(work+'/.codex')
    for name in ('sample','.codex/sample','auth.json','../outside'):
        open(work+'/'+name,'w').write('hello')
    if writable:
        for sub in ('.git','.agents'):
            os.mkdir(work+'/'+sub)
    check='check-writes.py' if writable else 'check-seatbelt.py'
    shutil.copyfile(root+'/setup/'+check,work+'/test.py')
    subprocess.check_call(['/usr/bin/python','test.py','child','baseline'],cwd=work)
    if not writable:os.unlink(work+'/create')
patch = '--patch' in sys.argv
if patch:
    assert guard
    open(work+'/sample','w').write('hello\n')
goal = '--goal' in sys.argv
tool = guard or goal or '--tool' in sys.argv
class Probe(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        self.send_error(404)
    def do_POST(self):
        data = self.rfile.read(int(self.headers.get('Content-Length','0')))
        if self.path != '/v1/responses' or (not self.server.received and token not in data) or self.headers.get('Authorization'):
            print 'invalid probe request', self.path, len(data)
            self.send_error(400)
            return
        if tool and not self.server.received:
            print "namespaces",re.findall('"type":"namespace","name":"([^"]+)"',data)
            print 'tools',re.findall('"type":"function","name":"([^"]+)"',data)
        if self.server.received and tool:
            pattern = r'"type":"function_call_output","id":"[^"]+","call_id":"call_g5_'+token+r'","output":"((?:[^"\\]|\\.)*)"'
            hit = re.search(pattern,data)
            result = hit and hit.group(1)
            if patch:
                hit = re.search(r'"type":"custom_tool_call_output"[^}]*"call_id":"call_g5_'+token+r'"[^}]*',data)
                result = hit and hit.group(0)
            print 'matched tool output',repr(result)[:600]
            if patch:
                # A real edit must change the fixture on disk. A read-only run must reject it.
                expected = 'hello world\n' if writable else 'hello\n'
                status_text = 'Exit code: 0' if writable else 'writing is blocked by read-only sandbox'
                ok = result and status_text in result and open(work+'/sample').read() == expected
                print 'patch content matched',ok
            elif goal:
                ok = result == r'{\"goal\":null,\"remainingTokens\":null,\"completionBudgetReport\":null}'
            else:
                ok = result and ('workspace compile OK' if writable else 'workspace read OK' if guard else 'Power Macintosh') in result and 'exited with code 0' in result
            if not ok:
                self.send_error(400)
                return
            self.server.completed_tool = True
        self.server.received = True
        self.send_response(200)
        self.send_header('Content-Type','text/event-stream')
        self.end_headers()
        events = [
          '{"type":"response.created","response":{"id":"resp_ppc","status":"in_progress","output":[]}}',
          '{"type":"response.output_item.added","output_index":0,"item":{"id":"msg_g5","type":"message","role":"assistant","content":[]}}',
          '{"type":"response.output_text.delta","output_index":0,"content_index":0,"item_id":"msg_g5","delta":"%s"}' % reply,
          '{"type":"response.output_item.done","output_index":0,"item":{"id":"msg_g5","type":"message","role":"assistant","status":"completed","content":[{"type":"output_text","text":"%s"}]}}' % reply,
          '{"type":"response.completed","response":{"id":"resp_ppc","status":"completed","output":[]}}']
        if tool and not self.server.completed_tool:
            args = '{"cmd":"/usr/bin/uname -m","login":false}'
            if guard:
                args = '{"cmd":"/usr/bin/python test.py child guard","login":false}'
            item = '{"type":"function_call","id":"fc_g5","call_id":"call_g5_%s","name":"exec_command","arguments":"%s"}' % (token,args.replace(chr(34),chr(92)+chr(34)))
            if goal:
                item = '{"type":"function_call","id":"fc_g5","call_id":"call_g5_%s","namespace":"goals","name":"get_goal","arguments":"{}"}' % token
            if patch:
                item = '{"type":"custom_tool_call","id":"ctc_g5","call_id":"call_g5_%s","name":"apply_patch","input":"*** Begin Patch\\n*** Update File: sample\\n@@\\n-hello\\n+hello world\\n*** End Patch\\n"}' % token
            events = [events[0].replace('resp_ppc','resp_plan'),
                      '{"type":"response.output_item.added","output_index":0,"item":%s}' % item,
                      '{"type":"response.output_item.done","output_index":0,"item":%s}' % item,
                      events[-1].replace('resp_ppc','resp_plan')]
        for event in events:self.wfile.write('data: '+event+'\n\n')
# HTTPServer.server_bind resolves the host name, which can stall offline on Leopard.
class LoopbackServer(HTTPServer):
    def server_bind(self):
        import SocketServer
        SocketServer.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.socket.getsockname()[:2]
server=LoopbackServer(('127.0.0.1',0),Probe)
server.received=False
server.completed_tool=False
def run():
    while True:server.handle_request()
thread=threading.Thread(target=run)
thread.setDaemon(True)
thread.start()
env=dict(PATH='/usr/bin:/bin:/usr/sbin:/sbin',LANG='en_US.UTF-8',HOME=folder,CODEX_HOME=folder,TERM='xterm',RUST_LOG='info')
open(folder+'/config.toml','w').write('''model_provider="local_probe"
model="gpt-6.3-astra"
check_for_update_on_startup=false
[analytics]
enabled=false
[model_providers.local_probe]
name="Local protocol test"
base_url="http://127.0.0.1:%d/v1"
wire_api="responses"
requires_openai_auth=false
request_max_retries=0
stream_max_retries=0
''' % server.server_port)
# Test each native sandbox mode with an empty model cache.
assert not os.path.exists(folder+'/models_cache.json')
mode = 'workspace-write' if writable else 'read-only'
cmd=[binary,'--sandbox',mode,'exec','--json','--skip-git-repo-check','--ephemeral']
cmd.extend(['-o',folder+'/answer','Protocol probe '+token])
p=subprocess.Popen(cmd,cwd=work,env=env)
for i in xrange(360):
    if p.poll()!=None:break
    time.sleep(.25)
if p.poll()==None:os.kill(p.pid, signal.SIGTERM)
status=p.wait()
print 'exit',status,'received',server.received
assert status==0 and server.received and open(folder+'/answer').read().strip()==reply
if patch:
    assert open(work+'/sample').read()==('hello world\n' if writable else 'hello\n')
elif writable:
    assert open(work+'/sample').read()=='hello world'
    assert open(work+'/../outside').read()=='hello'
    assert os.access(work+'/probe',os.X_OK)
if guard:assert not os.path.exists(work+'/create')
if tool:
    assert server.completed_tool
    print 'Verified',('apply_patch' if patch else 'get_goal' if goal else 'exec_command'),'round trip'
print 'Loopback protocol PASS'
