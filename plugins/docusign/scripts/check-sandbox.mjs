#!/usr/bin/env node
// Read-only connectivity probe. Does not call business tools or send an agreement.
const token=process.env.DOCUSIGN_ACCESS_TOKEN;
if(!token){console.log('BLOCKED: Supply DOCUSIGN_ACCESS_TOKEN locally to check authenticated MCP discovery. No connection attempted.');process.exitCode=2;}
else{
 const endpoint='https://mcp-d.docusign.com/mcp';let session;
 const request=async(body)=>{
  const headers={'Content-Type':'application/json',Accept:'application/json, text/event-stream',Authorization:`Bearer ${token}`};
  if(session)headers['Mcp-Session-Id']=session;
  const response=await fetch(endpoint,{method:'POST',headers,body:JSON.stringify(body),signal:AbortSignal.timeout(20000),redirect:'error'});
  session=response.headers.get('mcp-session-id')||session;
  if(!response.ok)throw Error(`HTTP ${response.status}; verify token permissions, expiry, account and environment.`);
  if(response.status===202)return null;
  const text=await response.text();
  if(response.headers.get('content-type')?.includes('text/event-stream')){
   for(const event of text.split(/\r?\n\r?\n/)){const data=event.split(/\r?\n/).filter(x=>x.startsWith('data:')).map(x=>x.slice(5).trim()).join('\n');if(data){const result=JSON.parse(data);if(result.id===body.id)return result;}}
   throw Error('No matching MCP response received.');
  }
  return JSON.parse(text);
 };
 try{
  const init=await request({jsonrpc:'2.0',id:1,method:'initialize',params:{protocolVersion:'2025-03-26',capabilities:{},clientInfo:{name:'docusign-plugin-readonly-check',version:'0.2.0'}}});
  if(init.error)throw Error('MCP initialization rejected.');
  await request({jsonrpc:'2.0',method:'notifications/initialized'});
  const list=await request({jsonrpc:'2.0',id:2,method:'tools/list',params:{}});
  if(list.error||!Array.isArray(list.result?.tools))throw Error('Tool discovery failed.');
  console.log(`PASS: MCP initialized and discovered ${list.result.tools.length} tools on the first page. No business tool was executed.`);
 }catch(error){console.error(`BLOCKED: ${error.name==='TimeoutError'?'Connection timed out.':error.message}`);process.exitCode=1;}
}
