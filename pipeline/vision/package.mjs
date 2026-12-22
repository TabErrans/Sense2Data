// Build an offline viewer. Only verified demo sources may supply clear images.
import fs from 'node:fs';
import {createHash, randomBytes, pbkdf2Sync, createCipheriv} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {join} from 'node:path';

const demos=new Map([
 ['reach.mp4','ca43e4f13dc6e49fb1a77cbe338ce6b8fc94154c3d80ed43a74679b8a82d6b63'],
 ['climb.mp4','9c7550baf6a1a804f91b39fdf8f351e7f6bfd923872dc4c4730e40adcceb4921']
]);
function password(title){
 const r=spawnSync('zenity',['--password','--title='+title]);
 if(r.status!==0) throw Error('Password entry cancelled');
 return r.stdout.subarray(0,r.stdout.length-1);
}
export function pack(root, pass){
 const html=fs.readFileSync(join(root,'s2d_studio.html'),'utf8');
 const [prefix,rest]=html.split('id="source">');
 const data=JSON.parse(rest.slice(0,rest.indexOf('</script>')));
 const salt=randomBytes(16),key=pbkdf2Sync(pass,salt,600000,32,'sha256');
 pass.fill(0);
 const directory=root;
 const temp=join(directory,'photos.s2d.tmp');
 const fd=fs.openSync(temp,'wx',0o600);
 let pos=0;
 function write(bytes){
   let i=0;
   while(i<bytes.length)i+=fs.writeSync(fd,bytes,i,bytes.length-i);
   pos+=bytes.length;
 }
 function seal(label,bytes){
   const iv=randomBytes(12),cipher=createCipheriv('aes-256-gcm',key,iv);
   cipher.setAAD(Buffer.from(label));
   const encrypted=Buffer.concat([iv,cipher.update(bytes),cipher.final(),cipher.getAuthTag()]);
   const offset=pos;
   write(encrypted);
   return [offset,encrypted.length];
 }
 try {
   write(salt);
   data.archive={salt:salt.toString('hex'),check:seal('S2D photos v1',Buffer.from('S2D'))};
   const manifest={archive:data.archive,videos:{}};
   for(const v of data.videos){
     if(v.private)continue;
     if(!v.stem || /[\\/]/.test(v.stem) || ['.','..'].includes(v.stem))throw Error('Invalid video name');
     const open=demos.get(v.name)===v.sha256 && demos.has(v.name);
     if(open){
       const input=join('pipeline/hopper',v.name);
       if(createHash('sha256').update(fs.readFileSync(input)).digest('hex')!==v.sha256)throw Error('Unexpected demo source');
       // Decode the approved video itself, never a potentially stale local PNG.
       const dir=join(directory,'frames',v.stem);
       fs.mkdirSync(dir,{recursive:true});
       const result=spawnSync('ffmpeg',['-y','-v','error','-i',input,'-frames:v',String(v.processed),'-start_number','0','-fps_mode','passthrough',join(dir,'%06d.png')]);
       if(result.status!==0 || fs.readdirSync(dir).length!==v.processed)throw Error('Cannot decode demo');
     }else{
       v.photos=[];
       for(let i=0;i<v.processed;i++){
         const file=join(root,'frames',v.stem,String(i).padStart(6,'0')+'.png');
         v.photos.push(seal(v.name+'/'+i,fs.readFileSync(file)));
       }
     }
     manifest.videos[v.name]={sha256:v.sha256,photos:v.photos??null};
   }
   fs.writeFileSync(join(directory,'photos.json'),JSON.stringify(manifest),{mode:0o600});
   fs.renameSync(temp,join(directory,'photos.s2d'));
   return directory;
 } finally {fs.closeSync(fd);key.fill(0);fs.rmSync(temp,{force:true})}
}
if(process.argv[1]===import.meta.filename){
 const a=password('S2D Studio · Create a long, unique passphrase');
 const b=password('S2D Studio · Confirm passphrase');
 if(!a.length||!a.equals(b))throw Error('Passphrases must be nonempty and match');
 b.fill(0);
 console.log(pack('output/studio',a));
}
