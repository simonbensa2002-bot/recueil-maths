// Service worker : l'appli s'ouvre sans réseau après la première visite.
const SHELL='recueil-shell-v11';
const FILES=['./','index.html','style.css','app.js','manifest.webmanifest','data/docs.json','vendor/pdf.min.js','vendor/pdf.worker.min.js','vendor/tex-svg.js','icons/icon-180.png','icons/icon-192.png','icons/icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(SHELL).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil((async()=>{
  for(const k of await caches.keys()){ if(k.startsWith('recueil-shell-')&&k!==SHELL) await caches.delete(k); }
  await self.clients.claim();
})())});
self.addEventListener('fetch',e=>{
  const r=e.request;
  if(r.method!=='GET'||new URL(r.url).origin!==location.origin)return;
  if(r.url.includes('/vault/'))return; // coffre chiffré : jamais mis en cache ici (déjà stocké déchiffré dans l'appli)
  e.respondWith((async()=>{
    const isPdf=r.url.includes('/pdf/')||r.url.includes('/fiches/');
    const hit=await caches.match(r.url.split('#')[0],{ignoreSearch:true});
    const net=fetch(r,isPdf?undefined:{cache:'no-cache'}).then(async res=>{
      if(res&&res.ok&&res.status===200){const c=await caches.open(isPdf?'recueil-pdf-v1':SHELL);c.put(r,res.clone());}
      return res;
    }).catch(()=>null);
    // PDF : le cache d'abord. Appli et données : le réseau d'abord (toujours à jour), le cache si hors-ligne ou trop lent.
    if(isPdf&&hit){ e.waitUntil(net); return hit; }
    if(hit){ e.waitUntil(net); const res=await Promise.race([net,new Promise(ok=>setTimeout(()=>ok(null),3000))]); return (res&&res.ok)?res:hit; }
    const res=await net;
    return res||(r.mode==='navigate'?caches.match('index.html'):new Response('',{status:504}));
  })());
});
