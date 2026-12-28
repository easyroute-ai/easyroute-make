from pathlib import Path
import json
root=Path(__file__).parent
c=root/'components'
def emit(name,data):
 (c/name).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
host='https://api.easyroute.space'
sanitize={'sanitize':['request.headers.authorization','request.body.messages','response.body.choices','response.body.error','response.headers.set-cookie']}
errors={
 'message':'EasyRoute request failed (HTTP {{statusCode}}). Check the request and gateway logs.',
 '401':{'message':'EasyRoute rejected the API key.'},
 '403':{'message':'EasyRoute rejected this API key or model permission.'},
 '402':{'message':'EasyRoute may require a funded balance. Check gateway billing.'},
 '429':{'message':'EasyRoute rate limit reached. Verify limits and review retry behavior.'},
 '500':{'message':'EasyRoute or its model provider returned a server error.'},
 '200':{'message':'Unexpected EasyRoute response. Review the request and gateway logs.'}
}
redirects={'followRedirects':False,'followAllRedirects':False}
emit('app-metadata.json',{'name':'easyroute','label':'EasyRoute','description':'Connects Make to the EasyRoute AI API gateway for text generation and model discovery.','theme':'#F59A12','language':'English','audience':'Global','appLogo':None,'brandReferenceLogo':'assets/logo-original-approved.png'})
emit('base.json',{'baseUrl':host,'headers':{'authorization':'Bearer {{connection.apiKey}}','accept':'application/json'}, 'response':{'valid':'{{statusCode >= 200 && statusCode < 300 && !body.error}}','error':errors},'log':sanitize,**redirects,'timeout':'{{common.timeout}}'})
emit('common.json',{'timeout':110000})
emit('connection-parameters.json',[{'name':'apiKey','label':'EasyRoute API Key','type':'password','required':True,'editable':True,'help':'Create a separate, limited EasyRoute API key. Enter the key only, without Bearer.'}])
emit('connection-communication.json',{'url':host+'/v1/models','method':'GET','headers':{'authorization':'Bearer {{parameters.apiKey}}','accept':'application/json'},**redirects,'response':{'valid':'{{statusCode === 200 && !body.error && body.data != null}}','error':errors}, 'log':sanitize})
for module in ['chat','models','universal']:
 emit(module+'-static.json',[])
emit('chat-mappable.json',[
 {'name':'model','type':'text','label':'Model ID','required':True,'default':'deepseek-v4.1-flash','help':'Exact text chat ID from List Models or EasyRoute documentation. Check availability and model permissions.'},
 {'name':'messages','label':'Messages','type':'array','required':True,'spec':[
  {'name':'role','label':'Role','type':'select','required':True,'options':[{'label':v.title(),'value':v} for v in ['system','user','assistant']]},
  {'name':'content','label':'Content','type':'text','required':True}
 ]},
 {'name':'max_completion_tokens','type':'uinteger','label':'Maximum Completion Tokens','required':True,'default':200,'validate':{'min':1,'max':8192},'help':'The amount generated is capped; actual usage is billed separately.'}
])
emit('chat-communication.json',{'url':'/v1/chat/completions','method':'POST','type':'json','body':{'model':'{{parameters.model}}','messages':'{{parameters.messages}}','max_completion_tokens':'{{parameters.max_completion_tokens}}','stream':False,'easyroute':{'timeout_ms':90000}},'response':{'valid':'{{statusCode === 200 && !body.error && body.model === parameters.model && body.choices[1].message.content != null && length(body.choices[1].message.content) > 0 && !body.choices[1].message.tool_calls}}','error':errors,'output':{'id':'{{body.id}}','requested_model':'{{parameters.model}}','model':'{{body.model}}','content':'{{body.choices[1].message.content}}','finish_reason':'{{body.choices[1].finish_reason}}','prompt_tokens':'{{body.usage.prompt_tokens}}','completion_tokens':'{{body.usage.completion_tokens}}','total_tokens':'{{body.usage.total_tokens}}'}}})
chat_interface=[{'name':n,'type':t,'label':l} for n,t,l in [('id','text','Completion ID'),('requested_model','text','Requested Model'),('model','text','Response Model'),('content','text','Content'),('finish_reason','text','Finish Reason'),('prompt_tokens','number','Input Tokens'),('completion_tokens','number','Output Tokens'),('total_tokens','number','Total Tokens')]]
emit('chat-interface.json',chat_interface)
emit('chat-samples.json',{'id':'chatcmpl-fixture-only','requested_model':'deepseek-v4.1-flash','model':'deepseek-v4.1-flash','content':'Example synthetic draft.','finish_reason':'stop','prompt_tokens':14,'completion_tokens':5,'total_tokens':19})
emit('models-mappable.json',[{'name':'limit','label':'Limit','type':'uinteger','default':10,'help':'Maximum model bundles. Leave blank for the full returned list.'}])
emit('models-communication.json',{'url':'/v1/models','method':'GET','response':{'valid':'{{statusCode === 200 && !body.error && body.data != null}}','error':errors,'iterate':'{{body.data}}','output':{'id':'{{item.id}}','object':'{{item.object}}'},'limit':'{{parameters.limit}}'}})
emit('models-interface.json',[{'name':'id','label':'Model ID','type':'text'},{'name':'object','label':'Object','type':'text'}])
emit('models-samples.json',{'id':'deepseek-v4.1-flash','object':'model'})
# Make's mandatory REST universal call uses fixed HTTPS host, relative path, and no user-controlled credential/Host headers.
# Restrict path shape; actual Make runtime validation and encoding must be verified before enabling.
emit('universal-mappable.json',[
 {'name':'url','type':'text','label':'URL','required':True,'validate':{'pattern':'^/v[0-9]+(/[A-Za-z0-9_-]+)+$'},'help':'Relative versioned API path only, such as /v1/models. No host, query, % escapes or dot segments.'},
 {'name':'method','type':'select','label':'Method','required':True,'default':'GET','options':[{'label':x,'value':x} for x in ['GET','POST','PUT','PATCH','DELETE']]},
 {'name':'qs','type':'array','label':'Query String','spec':[{'name':'key','label':'Key','type':'text'},{'name':'value','label':'Value','type':'text'}]},
 {'name':'body','type':'any','label':'Body','help':'JSON request data, if required by the endpoint. Do not include any secrets or request streaming.'}
])
emit('universal-communication.json',{'url':host+'/{{parameters.url}}','method':'{{parameters.method}}','type':'json','qs':{'{{...}}':"{{toCollection(parameters.qs, 'key', 'value')}}"},'body':'{{parameters.body}}','response':{'valid':'{{statusCode >= 200 && statusCode < 300 && !body.error}}','error':errors,'output':{'body':'{{body}}','statusCode':'{{statusCode}}'}},**redirects})
emit('universal-interface.json',[{'name':'body','type':'any','label':'Body'},{'name':'statusCode','type':'number','label':'Status Code'}])
emit('universal-samples.json',{})
emit('module-metadata.json',[
 {'key':'chat','label':'Create a Chat Completion','type':'Action','description':'Creates a text-only chat completion with the selected model and returns its content and usage.'},
 {'key':'models','label':'List Models','type':'Search','description':'Lists model identifiers returned by the EasyRoute API.'},
 {'key':'universal','label':'Make an API Call','type':'Universal','description':'Performs an authorized request to a versioned EasyRoute API endpoint.'}
])
