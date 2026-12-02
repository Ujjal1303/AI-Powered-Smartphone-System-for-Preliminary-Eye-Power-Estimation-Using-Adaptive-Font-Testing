import json, socket, base64, hashlib, struct, threading, time, urllib.request, os

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

class CDP:
    def __init__(self, host='127.0.0.1', port=9222):
        self.host=host; self.port=port; self.ws=None; self.id=0; self.lock=threading.Lock()
        self.responses={}; self.events=[]; self.cond=threading.Condition(self.lock)
        self.reader=None; self.closed=False

    def _http_json(self, path):
        with urllib.request.urlopen(f'http://{self.host}:{self.port}{path}', timeout=5) as r:
            return json.loads(r.read().decode('utf-8'))

    def connect(self):
        tabs=self._http_json('/json/list')
        page=next((t for t in tabs if t.get('type')=='page'), tabs[0])
        ws_url=page['webSocketDebuggerUrl']  # ws://127.0.0.1:9222/devtools/page/...
        _, rest = ws_url.split('://',1)
        hostport, path = rest.split('/',1); path='/'+path
        host, port = hostport.split(':'); port=int(port)
        s=socket.create_connection((host,port), timeout=10)
        key=base64.b64encode(hashlib.sha1(str(time.time()).encode()).digest()).decode()
        req=(
            f'GET {path} HTTP/1.1\r\n'
            f'Host: {host}:{port}\r\n'
            'Upgrade: websocket\r\n'
            'Connection: Upgrade\r\n'
            f'Sec-WebSocket-Key: {key}\r\n'
            'Sec-WebSocket-Version: 13\r\n\r\n'
        )
        s.sendall(req.encode())
        resp=b''
        while b'\r\n\r\n' not in resp:
            resp+=s.recv(4096)
        self.ws=s
        self.reader=threading.Thread(target=self._read_loop, daemon=True)
        self.reader.start()
        return page

    def _recv_exact(self,n):
        b=b''
        while len(b)<n:
            c=self.ws.recv(n-len(b))
            if not c: raise ConnectionError('closed')
            b+=c
        return b

    def _read_loop(self):
        try:
            while not self.closed:
                h=self._recv_exact(2)
                b1,b2=h[0],h[1]
                fin=b1&0x80; op=b1&0x0f; masked=b2&0x80; ln=b2&0x7f
                if ln==126: ln=struct.unpack('!H', self._recv_exact(2))[0]
                elif ln==127: ln=struct.unpack('!Q', self._recv_exact(8))[0]
                mask=self._recv_exact(4) if masked else b''
                payload=self._recv_exact(ln)
                if masked:
                    payload=bytes(b^mask[i%4] for i,b in enumerate(payload))
                if op==0x8:
                    break
                if op==0x1:
                    msg=json.loads(payload.decode('utf-8','ignore'))
                    with self.cond:
                        if 'id' in msg:
                            self.responses[msg['id']]=msg
                        else:
                            self.events.append(msg)
                        self.cond.notify_all()
        except Exception as e:
            with self.cond:
                self.closed=True
                self.cond.notify_all()

    def send(self, method, params=None, timeout=30):
        with self.lock:
            self.id+=1
            rid=self.id
            msg={'id':rid,'method':method}
            if params is not None: msg['params']=params
            data=json.dumps(msg).encode('utf-8')
            frame=bytearray([0x81])
            n=len(data); mask_bit=0x80
            if n<126: frame.append(mask_bit|n)
            elif n<65536: frame.append(mask_bit|126); frame+=struct.pack('!H',n)
            else: frame.append(mask_bit|127); frame+=struct.pack('!Q',n)
            mask=os.urandom(4); frame+=mask
            frame+=bytes(b^mask[i%4] for i,b in enumerate(data))
            self.ws.sendall(frame)
        end=time.time()+timeout
        with self.cond:
            while rid not in self.responses and not self.closed:
                rem=end-time.time()
                if rem<=0: raise TimeoutError(method)
                self.cond.wait(timeout=rem)
            if rid not in self.responses: raise ConnectionError('closed')
            return self.responses.pop(rid)

    def wait_event(self, method, timeout=30, predicate=None):
        end=time.time()+timeout
        with self.cond:
            while True:
                for i,e in enumerate(self.events):
                    if e.get('method')==method and (predicate is None or predicate(e)):
                        return self.events.pop(i)
                rem=end-time.time()
                if rem<=0: raise TimeoutError(method)
                self.cond.wait(timeout=rem)

    def close(self):
        self.closed=True
        try: self.ws.close()
        except: pass
