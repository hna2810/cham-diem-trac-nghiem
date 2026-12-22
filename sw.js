const CACHE='phieu-ios-v2'
const assets=['./','index.html','style.css','app.js','review.js','library.js','layout.js','omr.js','template.js','excel.js','manifest.webmanifest','icon.png']
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(assets)).then(()=>self.skipWaiting())))
self.addEventListener('activate',e=>e.waitUntil((async()=>{
 for(const name of await caches.keys())if(name.startsWith('phieu-ios-')&&name!==CACHE)await caches.delete(name)
 await self.clients.claim()
})()))
self.addEventListener('fetch',e=>{
 if(e.request.method!=='GET'||!e.request.url.startsWith(self.registration.scope))return
 e.respondWith(caches.open(CACHE).then(async cache=>await cache.match(e.request,{ignoreSearch:true})||fetch(e.request)))
})
