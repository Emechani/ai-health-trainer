/* 개인 기록·API 응답·사진은 캐시하지 않고 공개 오프라인 안내만 저장합니다. */
const CACHE_PREFIX = 'health-overview-pwa-';
const OFFLINE_CACHE = `${CACHE_PREFIX}v2`;
const OFFLINE_URL = '/offline/';

self.addEventListener('install', event => {
    event.waitUntil((async () => {
        const response = await fetch(OFFLINE_URL, {cache: 'reload', credentials: 'omit'});
        if (!response.ok || response.redirected) throw new Error('Offline page unavailable');
        const cache = await caches.open(OFFLINE_CACHE);
        await cache.put(OFFLINE_URL, response);
        await self.skipWaiting();
    })());
});

self.addEventListener('activate', event => {
    event.waitUntil((async () => {
        const keys = await caches.keys();
        await Promise.all(keys.filter(key => key.startsWith(CACHE_PREFIX) && key !== OFFLINE_CACHE)
            .map(key => caches.delete(key)));
        await self.clients.claim();
    })());
});

self.addEventListener('fetch', event => {
    const request = event.request;
    const url = new URL(request.url);
    // 인증 콜백·관리 화면·POST·API 요청에는 개입하지 않습니다.
    if (request.method !== 'GET' || request.mode !== 'navigate' || url.origin !== self.location.origin
        || url.pathname.startsWith('/admin/') || url.pathname.startsWith('/google-fit/')
        || url.pathname.includes('/api/')) return;
    event.respondWith((async () => {
        try {
            return await fetch(request);
        } catch {
            const cache = await caches.open(OFFLINE_CACHE);
            return await cache.match(OFFLINE_URL) || new Response(
                '인터넷 연결이 필요합니다. 연결을 확인한 뒤 다시 시도해 주세요.',
                {status: 503, headers: {'Content-Type': 'text/plain; charset=utf-8'}},
            );
        }
    })());
});
