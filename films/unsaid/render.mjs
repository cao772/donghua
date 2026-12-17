// Offline, fixed-step WebGL film renderer. The local page sends its own frames
// to FFmpeg, so capture speed never changes the pace of the film.
import {build} from 'esbuild';
import {createServer} from 'node:http';
import {spawn} from 'node:child_process';
import {readFile, mkdtemp, writeFile, rm, rename} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {once} from 'node:events';

process.chdir(fileURLToPath(new URL('.', import.meta.url)));
const dir = await mkdtemp(join(tmpdir(), 'unsaid-render-'));
const samples = process.argv.slice(2).map(Number);
const fps = 24;
const total = samples.length || 80*fps;
const js = await build({entryPoints:['film.js'], bundle:true, write:false,
  loader:{'.obj':'text'}, target:'es2022', format:'iife'});
const html = `<!doctype html><meta charset="utf-8"><script>
window.times=${JSON.stringify(samples)}; window.fps=${fps};
window.onerror=(msg,url,line,col)=>fetch('/fault',{method:'POST',body:msg+' '+line+':'+col});
window.onunhandledrejection=e=>fetch('/fault',{method:'POST',body:String(e.reason)+' '+e.reason?.stack});
</script><body><script src="movie.js"></script>`;
const routes = new Map([['/', ['text/html',html]],['/movie.js',['application/javascript',js.outputFiles[0].contents]],
                        ['/window.glb',['model/gltf-binary',await readFile('window.glb')]]]);
const moviePath = join(dir,'movie.mp4');
const encoder = samples.length ? null : spawn('ffmpeg',[
  '-v','error','-y','-f','image2pipe','-framerate',String(fps),'-c:v','mjpeg','-i','pipe:0',
  '-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709',
  '-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
  '-c:v','libx264','-preset','fast','-pix_fmt','yuv420p','-crf','19',
  '-movflags','+faststart',moviePath],{stdio:['pipe','ignore','inherit']});
const encoded = encoder && once(encoder,'exit');
let complete, fail, next=0, timeout;
const done = new Promise((ok,bad)=>{complete=ok; fail=bad});
function renew(){
  clearTimeout(timeout);
  timeout=setTimeout(()=>fail(Error('Frame timed out: '+next)), 75000);
}
const server = createServer(async (req,res)=>{
  try{
    if(routes.has(req.url)){
      const [mime,data]=routes.get(req.url);
      res.setHeader('Content-Type',mime);
      res.end(data);
      return;
    }
    if(req.method!=='POST'){res.writeHead(404).end();return}
    const chunks=[];
    for await(const part of req) chunks.push(part);
    const data=Buffer.concat(chunks);
    if(req.url==='/fault') throw Error(data.toString().slice(0,1800));
    if(req.url==='/log'){console.log(data.toString().slice(0,500));res.end();return}
    if(req.url!=='/frame/'+next || data[0]!==255 || data[1]!==216) throw Error('Invalid frame '+req.url);
    if(samples.length) await writeFile(join(dir,'t'+samples[next]+'.jpg'),data);
    else if(!encoder.stdin.write(data)) await once(encoder.stdin,'drain');
    next++;
    if(next%120===0) console.log('Rendered',next/fps,'seconds');
    res.end('ok');
    renew();
    if(next===total) complete();
  } catch(error){res.writeHead(500).end();fail(error)}
});
server.listen(0,'127.0.0.1');
await once(server,'listening');
const chrome=spawn(process.env.CHROME_BIN||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',[
  '--headless','--no-first-run','--no-default-browser-check','--disable-extensions',
  '--disable-background-networking','--disable-component-update','--disable-sync',
  '--enable-gpu','--use-angle=metal','--user-data-dir='+join(dir,'profile'),
  'http://127.0.0.1:'+server.address().port+'/'],{stdio:'ignore'});
chrome.on('error',fail);
chrome.on('exit',code=>{if(next<total)fail(Error('Render process exited '+code))});
renew();
try{
  await done;
  if(encoder){
    encoder.stdin.end();
    const [status]=await encoded;
    if(status!==0) throw Error('Encoding failed');
    await rename(moviePath,'picture.mp4');
  }
  console.log(samples.length?dir:'picture.mp4');
} finally {
  clearTimeout(timeout);
  server.close();
  if(encoder?.exitCode===null) encoder.kill();
  if(chrome.exitCode===null){chrome.kill();await once(chrome,'exit')}
  await rm(join(dir,'profile'),{recursive:true,force:true,maxRetries:3});
  if(!samples.length) await rm(dir,{recursive:true,force:true});
}
