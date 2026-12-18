"""Loopback monitoring with neutral reset and explicit sound arming."""
import json
import secrets
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

PAGE = r"""<!doctype html><html lang="zh"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>83 · Race monitor</title><style>
body{background:#101923;color:#ebf6ff;font:16px system-ui;margin:auto;padding:18px;max-width:1080px}
header,section{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
img{width:100%;max-height:58vh;object-fit:contain;background:#060c13;min-height:160px}
button{background:#ef4242;color:white;padding:14px 30px;font:bold 18px system-ui;border:0;border-radius:8px}
pre{font:14px/1.6 monospace;white-space:pre-wrap;overflow-wrap:anywhere;background:#192735;padding:12px}
#health{color:#ffca63}b{color:#59e3c1}#log{height:200px;overflow:auto}h2{margin:10px 0}
#reset{background:#38516a}#arm{background:#00695b}button:disabled{opacity:.42}
button:enabled{cursor:pointer}#hint{color:#a3c9e4}
</style><header><h2>83 / <span id="mode"></span></h2><span id="health">Connecting</span>
<button id="reset" disabled>重置 RESET</button><button id="arm" disabled>等待声音 ARM</button>
<button id="stop">停车 STOP</button></header><p id="status"></p>
<p id="hint"></p><img id="video" alt="Waiting for camera"><section id="metrics"></section><pre id="log"></pre>
<script>
const el=id=>document.getElementById(id),headers={'X-Car83':'TOKEN'};
let last=0,seq=-1,loading=false;
let generation=-1;
async function call(path,epoch=generation){
 let r=await fetch('/'+path,{headers:{...headers,'X-Epoch':String(epoch)},method:'POST',signal:AbortSignal.timeout(1200)});
 if(!r.ok)throw Error(r.status);return r}
el('stop').onclick=async()=>{el('health').textContent='Requesting stop';
 try{await call('stop')}catch{el('health').textContent='STOP UNCONFIRMED · 现场断电'}};
for(const name of ['reset','arm'])el(name).onclick=async()=>{
 const epoch=generation;
 el('arm').disabled=el('reset').disabled=true;
 try{await call(name,epoch)}catch{el('hint').textContent='请求未确认，请检查实时状态'}};
async function tick(){
 try{let d=await(await call('state')).json();last=Date.now();
 el('mode').textContent=d.mode;el('status').textContent=d.text;
 generation=d.epoch;el('reset').disabled=!d.reset;el('arm').disabled=!d.arm;
 el('hint').textContent=d.hint;
 el('health').textContent=d.health;
 el('metrics').replaceChildren(...Object.entries(d.metrics).map(([k,v])=>{
 let b=document.createElement('b');b.textContent=k+' '+(v??'—');return b}));
 el('log').textContent=d.log.join('\n');el('log').scrollTop=el('log').scrollHeight;
 if(!loading&&seq!==d.seq&&d.seq){loading=true;seq=d.seq;
 call('frame').then(r=>r.blob()).then(b=>{let i=el('video');if(i.src)URL.revokeObjectURL(i.src);i.src=URL.createObjectURL(b)})
 .catch(()=>{seq=-1}).finally(()=>loading=false)}
 }catch{}finally{setTimeout(tick,180)}}
setInterval(()=>{if(Date.now()-last>1600){el('health').textContent='连接中断 · 请现场确认停车';
 el('arm').disabled=el('reset').disabled=true}},300);tick()
</script></html>"""

class Monitor:
    def __init__(self, mode, port=8783):
        self.mode=mode
        self.token=secrets.token_hex(24)
        self.stop_event=threading.Event()
        self.done=threading.Event()
        self.session=None
        self.beat=self.updated=self.sent=self.logged=0.
        self.pending=None
        self.frame=b''
        self.seq=0
        self.log=deque(maxlen=50)
        self.text='Waiting for camera'
        self.metrics={}
        self.confirmed=False
        self.lock=threading.RLock()
        self.epoch=0
        self.command=None
        self.after_reset=False
        self.ready=False
        self.phase=None
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def send(self,data,mime):
                self.send_response(200)
                self.send_header('Content-Type',mime)
                self.send_header('Cache-Control','no-store')
                self.send_header('Content-Length',str(len(data)))
                self.send_header('X-Frame-Options','DENY')
                self.send_header('Cross-Origin-Resource-Policy','same-origin')
                self.end_headers()
                self.wfile.write(data)
            def do_GET(self):
                if self.path!='/' or self.headers.get('Host')!=owner.host:
                    return self.send_error(403)
                self.send(PAGE.replace('TOKEN',owner.token).encode(),'text/html; charset=utf-8')
            def do_POST(self):
                if (self.headers.get('Host')!=owner.host or self.headers.get('Origin')!='http://'+owner.host
                        or self.headers.get('X-Car83')!=owner.token):
                    return self.send_error(403)
                if self.path=='/stop':
                    owner.stop()
                    self.send(b'{}','application/json')
                elif self.path in ('/arm','/reset'):
                    if not owner.request(self.path[1:],self.headers.get('X-Epoch')):
                        return self.send_error(409)
                    self.send(b'{}','application/json')
                elif self.path=='/state':
                    owner.beat=time.monotonic()
                    self.send(json.dumps(owner.status()).encode(),'application/json')
                elif self.path=='/frame':
                    self.send(owner.frame,'image/jpeg')
                else:self.send_error(404)
        self.server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
        self.host='127.0.0.1:'+str(self.server.server_port)
        for target in (self.server.serve_forever,self.worker,self.watch):
            threading.Thread(target=target,daemon=True).start()
        print('Open http://'+self.host+' via SSH tunnel',flush=True)

    def wait(self):
        while not self.beat and not self.stop_event.wait(.1):pass
        return not self.stop_event.is_set()

    def stop(self):
        with self.lock:
            self.epoch+=1
            self.command=None
            self.after_reset=False
            self.stop_event.set()
            if self.session:self.session.stop()

    def allowed(self,action):
        now=time.monotonic()
        if not self.session or now-self.updated>.5 or now-self.beat>1:
            return False
        if action=='reset':
            return self.confirmed and self.phase in ('STOPPED','FAULT')
        return (action=='arm' and self.after_reset and self.ready
                and not self.stop_event.is_set() and self.phase=='DISARMED')

    def request(self,action,epoch):
        with self.lock:
            if epoch!=str(self.epoch) or self.command or not self.allowed(action):
                return False
            self.epoch+=1
            self.command=(action,time.monotonic())
            return True

    def consume(self):
        # Only the camera loop may reset or arm, after checking this frame.
        with self.lock:
            if not self.command:return None
            action,issued=self.command
            self.command=None
            if time.monotonic()-issued>.4 or not self.allowed(action):return None
            state=self.session.snapshot()
            if not state['fresh'] or (state.get('uno') or {}).get('d6')!=1515:return None
            if action=='reset':
                if state['uno_state']!='STOPPED' or state['phase'] not in ('STOPPED','FAULT'):return None
                self.session.reset(auto_arm=False)
                self.stop_event.clear()
                self.after_reset=True
                self.confirmed=self.ready=False
                self.phase='RESETTING'
            else:
                if state['phase']!='DISARMED' or state['uno_state']!='DISARMED':return None
                self.after_reset=False
                self.session.arm()
            return action

    def watch(self):
        while not self.done.wait(.1):
            if self.beat and time.monotonic()-self.beat>2 and not self.stop_event.is_set():
                self.stop()

    def worker(self):
        while not self.done.wait(.03):
            item=self.pending
            if item is None or item[0]<=self.sent:continue
            self.sent,frame=item
            ok,buf=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,70])
            if ok:
                self.frame=buf.tobytes()
                self.seq+=1

    def update(self,frame,text,state,drive,arm_ready=True):
        now=time.monotonic()
        state=state or {}
        uno=state.get('uno') or {}
        self.metrics={'UNO':state.get('uno_state'),'RMS':uno.get('rms'),'BG':uno.get('baseline'),
                      'Threshold':uno.get('threshold'),'D5 µs':uno.get('d5'),'D6 µs':uno.get('d6'),'Drive':drive}
        with self.lock:
            self.phase=state.get('phase')
            neutral=state.get('fresh') and uno.get('d6')==1515
            self.confirmed=bool(neutral and state.get('uno_state')=='STOPPED')
            self.ready=bool(neutral and state.get('uno_state')=='DISARMED' and arm_ready)
        if now-self.logged>=.5 or drive!=getattr(self,'level',None):
            self.log.append(time.strftime('%H:%M:%S')+' '+text+' D6='+str(uno.get('d6')))
            self.logged=now
        self.text,self.level,self.updated=text,drive,now
        if self.pending is None or now-self.pending[0]>=.18:self.pending=(now,frame)

    def status(self):
        stale=time.monotonic()-self.updated>1
        health='Waiting / stale' if stale else 'Live'
        if self.stop_event.is_set():
            health='UNO 已回报中立' if self.confirmed and not stale else '已请求停车 · 未确认中立'
        with self.lock:
            reset=not self.command and self.allowed('reset')
            arm=not self.command and self.allowed('arm')
            hint='STOP 停车后，确认中立再重置。ARM 后响声可能触发起步。'
            if not self.session:hint='仅预览或等待连接 UNO'
            elif reset:hint='已回中，点击 RESET 清除上一轮状态'
            elif arm:hint='已重置，确认场地安全后点 ARM，保持安静约 3 秒'
            elif self.after_reset:hint='等待 UNO 解除待发及有效画面，精确停车需确认双柱距离'
            return dict(mode=self.mode,text=self.text,health=health,metrics=self.metrics,seq=self.seq,
                        log=list(self.log),epoch=self.epoch,reset=reset,arm=arm,hint=hint)

    def close(self):
        self.done.set()
        self.server.shutdown()
        self.server.server_close()
