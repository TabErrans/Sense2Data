// Serve only the viewer, public demo PNGs and bounded encrypted byte ranges.
import {createServer} from 'node:http';
import {randomBytes} from 'node:crypto';
import {createReadStream, statSync, realpathSync, writeFileSync, renameSync, unlinkSync, readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {spawn} from 'node:child_process';

const prefix='/'+randomBytes(20).toString('hex')+'/';
const root=realpathSync('output/studio');
const server=createServer((req,res)=>{
  const fail=code=>{res.writeHead(code);res.end()};
  if(req.method!=='GET'||req.headers.host!=='127.0.0.1:'+server.address().port||
     !req.url.startsWith(prefix))return fail(404);
  const name=req.url.slice(prefix.length)||'s2d_studio.html';
  const types={'s2d_studio.html':'text/html; charset=utf-8','photos.s2d':'application/octet-stream'};
  const type=Object.hasOwn(types,name)?types[name]:/^frames\/(reach|climb)\/\d{6}\.png$/.test(name)?'image/png':null;
  if(!type)return fail(404);
  const path=resolve(root,name);
  try{
    if(realpathSync(path)!==path)return fail(404);
    const size=statSync(path).size;
    let start=0,end=size-1;
    const headers={'Content-Type':type,'Cache-Control':'no-store','Cross-Origin-Resource-Policy':'same-origin','X-Content-Type-Options':'nosniff'};
    if(name==='photos.s2d'){
      const m=/^bytes=(\d+)-(\d+)$/.exec(req.headers.range||'');
      if(!m)return fail(416);
      start=Number(m[1]);end=Number(m[2]);
      if(end<start||end>=size||end-start>=64*1024*1024)return fail(416);
      headers['Content-Range']='bytes '+start+'-'+end+'/'+size;
    }
    res.writeHead(name==='photos.s2d'?206:200,{...headers,'Content-Length':end-start+1});
    createReadStream(path,{start,end}).on('error',()=>res.destroy()).pipe(res);
  }catch{return fail(404)}
});
server.listen(0,'127.0.0.1',()=>{
  const url='http://127.0.0.1:'+server.address().port+prefix;
  // Let a local HTML tab find this session without embedding its URL in Git.
  const link=resolve(root,'.s2d-local.js');
  const tmp=link+'.'+process.pid;
  const body='window.s2dLocal='+JSON.stringify(url)+';';
  try{
    writeFileSync(tmp,body,{mode:0o600,flag:'wx'});
    renameSync(tmp,link);
    process.on('exit',()=>{try{if(readFileSync(link,'utf8')===body)unlinkSync(link)}catch{}});
    for(const sig of ['SIGINT','SIGTERM'])process.once(sig,()=>process.exit(0));
  }catch{console.error('Local shortcut unavailable. Use the address below.')}
  console.log(url);
  if(!process.argv.includes('--no-open'))spawn('sh',['pipeline/vision/open_browser.sh',url],{stdio:['ignore','ignore','inherit']}).on('error',()=>console.error('Open the address above in your browser.'));
});
