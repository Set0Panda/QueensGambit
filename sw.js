// Offline copy: the app shell and the opening data. The page is fetched fresh when online.
const VERSION='qg-v37';
const FILES=['./','index.html','js/chess.js','sounds/Move.mp3','sounds/Capture.mp3','sounds/Check.mp3','sounds/Victory.mp3','sounds/Defeat.mp3','sounds/Draw.mp3','js/es.js','config.js','vendor/supabase.js','data/tree.json','data/games.json','manifest.webmanifest','icon.svg','fonts/archivo-latin.woff2','fonts/inter-latin.woff2','icons/icon-192.png','icons/icon-512.png','engine/stockfish-19-lite-single.js','engine/stockfish-19-lite-single.wasm'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(VERSION).then(c=>c.addAll(FILES)));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('qg-')&&k!==VERSION).map(k=>caches.delete(k)))));self.clients.claim()});
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin)return;
  e.respondWith(fetch(e.request).then(r=>{const c=r.clone();caches.open(VERSION).then(x=>x.put(e.request,c));return r}).catch(()=>caches.match(e.request,{ignoreSearch:true}).then(r=>r||(e.request.mode==='navigate'?caches.match('index.html'):undefined))));
});
