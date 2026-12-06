const CACHE_NAME = 'webcognita-faraim-v10';
const ASSETS = ['./', './index.html', './app.js','./tabs.js', './quiz.js','./quiz_exam_mode.js','./quiz_exam_mode.js', './iirds_inspector.js', './manifest.webmanifest', './faraim_corpus.json'];
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE_NAME).then(c => c.addAll(ASSETS))); });
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => e.respondWith(caches.match(e.request).then(r => r || fetch(e.request))));
