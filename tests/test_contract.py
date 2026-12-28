"""Offline connector contract tests, NOT the proprietary Make IML runtime."""
import json
import re
import threading
import unittest
import urllib.request
import urllib.error
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

C = Path(__file__).resolve().parents[1] / 'components'
def component(name):
    return json.loads((C/(name+'.json')).read_text())

MODEL='deepseek-v4.1-flash'
DUMMY='only-a-local-fixture'
MODEL_LIST={'object':'list','data':[{'id':MODEL,'object':'model'},{'id':'gpt-6.3-astra','object':'model'}]}
RESPONSE={'id':'fixture','model':MODEL,'choices':[{'message':{'content':'Synthetic reply'},'finish_reason':'stop'}],'usage':{'prompt_tokens':4,'completion_tokens':2,'total_tokens':6}}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

class Mock(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,status,data,headers={}):
        self.send_response(status)
        for k,v in headers.items(): self.send_header(k,v)
        self.send_header('Content-Type','application/json'); self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    def do_GET(self):
        self.server.calls.append((self.command,self.path,self.headers.get('Authorization'),None))
        if self.headers.get('Authorization') != 'Bearer '+DUMMY: return self.reply(401,{'error':{'message':'dummy error'}})
        if self.path=='/v1/models': return self.reply(200,MODEL_LIST)
        if self.path=='/v1/redirect': return self.reply(302,{}, {'Location':'https://example.invalid/never-call'})
        return self.reply(404,{'error':'fixture missing'})
    def do_POST(self):
        data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.calls.append((self.command,self.path,self.headers.get('Authorization'),data))
        if self.headers.get('Authorization') != 'Bearer '+DUMMY: return self.reply(401,{'error':'dummy error'})
        if self.path!='/v1/chat/completions':return self.reply(404,{'error':'fixture missing'})
        response=json.loads(json.dumps(RESPONSE))
        if data['messages'][0]['content']=='mismatch': response['model']='other-model'
        return self.reply(200,response)

def fixture_request(server,communication,key,body=None,path=None):
    # Offline transport uses the same configured HTTP method/path and bearer convention,
    # with fixed loopback substituted only for this test harness.
    route=path or urlsplit(communication['url']).path
    headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'}
    r=urllib.request.Request(f'http://127.0.0.1:{server.server_port}'+route,headers=headers,
        data=json.dumps(body).encode() if body is not None else None,method=communication['method'])
    try:
        with urllib.request.build_opener(NoRedirect).open(r,timeout=2) as o:
            return o.status,json.load(o)
    except urllib.error.HTTPError as e:
        return e.code,json.load(e)

def chat_body(messages):
    cfg=component('chat-communication')['body']
    # Exactly the three whole-value parameter substitutions in this config.
    return {**cfg,'model':MODEL,'messages':messages,'max_completion_tokens':200}

def accept_chat(status,body):
    # Explicit reference interpretation of the documented 1-indexed IML valid predicate.
    try:
        msg=body['choices'][0]['message']
        return status==200 and not body.get('error') and body['model']==MODEL and isinstance(msg.get('content'),str) and bool(msg['content']) and not msg.get('tool_calls')
    except (KeyError,TypeError,IndexError): return False

class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Mock)
        cls.server.calls=[]
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def test_config_json(self):
        self.assertEqual(len(list(C.glob('*.json'))),21)
        for p in C.glob('*.json'): json.loads(p.read_text())
    def test_key_and_base(self):
        base=component('base')
        self.assertEqual(base['baseUrl'],'https://api.easyroute.space')
        self.assertEqual(base['headers']['authorization'],'Bearer {{connection.apiKey}}')
        self.assertIn('request.headers.authorization',base['log']['sanitize'])
        self.assertFalse(base['followRedirects']);self.assertFalse(base['followAllRedirects'])
        con=component('connection-communication')
        self.assertIn('request.headers.authorization',con['log']['sanitize'])
        self.assertEqual(component('connection-parameters')[0]['type'],'password')
        self.assertFalse(con['followRedirects']);self.assertFalse(con['followAllRedirects'])
    def test_key_validation_success_and_failure(self):
        con=component('connection-communication')
        status, body=fixture_request(self.server,con,DUMMY)
        self.assertEqual(status,200);self.assertIsInstance(body['data'],list)
        status,_=fixture_request(self.server,con,'invalid-fixture')
        self.assertEqual(status,401)
    def test_model_list_and_limit(self):
        con=component('models-communication')
        status,body=fixture_request(self.server,con,DUMMY)
        self.assertEqual(status,200);self.assertEqual(con['response']['iterate'],'{{body.data}}')
        self.assertEqual(con['response']['limit'],'{{parameters.limit}}');self.assertEqual(body['data'][:1],[{'id':MODEL,'object':'model'}])
    def test_chat_success(self):
        body=chat_body([{'role':'user','content':'Reply to a synthetic request'}])
        status,response=fixture_request(self.server,component('chat-communication'),DUMMY,body)
        self.assertTrue(accept_chat(status,response));self.assertEqual(response['usage']['total_tokens'],6)
        self.assertEqual(self.server.calls[-1],('POST','/v1/chat/completions','Bearer '+DUMMY,body))
        self.assertFalse(body['stream']);self.assertEqual(body['easyroute']['timeout_ms'],90000)
        self.assertEqual(body['max_completion_tokens'],200)
    def test_chat_mismatch(self):
        status,body=fixture_request(self.server,component('chat-communication'),DUMMY,chat_body([{'role':'user','content':'mismatch'}]))
        self.assertFalse(accept_chat(status,body))
        self.assertIn('body.model === parameters.model',component('chat-communication')['response']['valid'])
    def test_invalid_chat_shapes(self):
        for body in ({},{'model':MODEL,'choices':[]},{'model':MODEL,'choices':[{'message':{'content':'','tool_calls':[{}]}}]}, {'model':MODEL,'choices':[{'message':{'content':'unexpected','tool_calls':[{}]}}]}):
            self.assertFalse(accept_chat(200,body))
    def test_universal_fixed_host(self):
        cfg=component('universal-communication')
        self.assertEqual(cfg['url'],'https://api.easyroute.space/{{parameters.url}}')
        pattern=component('universal-mappable')[0]['validate']['pattern']
        for path in ['/v1/models','/v1/chat/completions']:
            self.assertTrue(re.fullmatch(pattern,path))
            self.assertEqual(urlsplit(cfg['url'].replace('{{parameters.url}}',path.lstrip('/'))).hostname,'api.easyroute.space')
        for path in ['//evil.example','https://evil.example','/v1/../secrets','/v1/%2e%2e/secret','/v1/model?host=evil','/v1/model#x','/v1/models\n','/v1/\\evil','/v1/models@evil']:
            self.assertFalse(re.fullmatch(pattern,path),path)
        self.assertNotIn('headers',cfg)
        self.assertFalse(cfg['followRedirects']);self.assertFalse(cfg['followAllRedirects'])
    def test_universal_mock_and_no_redirect(self):
        cfg={**component('universal-communication'),'method':'GET'}
        status,body=fixture_request(self.server,cfg,DUMMY,path='/v1/models')
        self.assertEqual(status,200);self.assertEqual(body,MODEL_LIST)
        status,_=fixture_request(self.server,cfg,DUMMY,path='/v1/redirect')
        self.assertEqual(status,302)
    def test_no_live_keys(self):
        for p in C.glob('*.json'):
            self.assertNotIn(DUMMY,p.read_text())
            self.assertNotRegex(p.read_text(),r'(?i)sk-[a-z0-9]{20,}')
if __name__=='__main__': unittest.main(verbosity=2)
