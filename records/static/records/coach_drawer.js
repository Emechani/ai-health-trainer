(() => {
    const drawer = document.getElementById('ai-trainer');
    const triggers = [...document.querySelectorAll('[data-coach-open]')];
    if (!drawer || typeof drawer.showModal !== 'function') return;
    let opener = null;

    const open = () => {
        if (drawer.open) return;
        opener = document.activeElement;
        drawer.showModal();
        document.body.classList.add('coach-is-open');
        triggers.forEach(button => button.setAttribute('aria-expanded', 'true'));
        document.dispatchEvent(new Event('coach:opened'));
        const messages = document.getElementById('chat-box');
        messages.scrollTop = messages.scrollHeight;
    };
    const close = () => { if (drawer.open) drawer.close(); };
    triggers.forEach(button => button.addEventListener('click', open));
    drawer.querySelector('[data-coach-close]').addEventListener('click', close);
    drawer.addEventListener('click', event => {
        if (event.target !== drawer) return;
        const bounds = drawer.getBoundingClientRect();
        if (event.clientX < bounds.left || event.clientX > bounds.right
            || event.clientY < bounds.top || event.clientY > bounds.bottom) close();
    });
    drawer.addEventListener('close', () => {
        document.body.classList.remove('coach-is-open');
        triggers.forEach(button => button.setAttribute('aria-expanded', 'false'));
        if (opener?.isConnected) opener.focus({preventScroll: true});
    });
    // 기존 홈의 상담 바로가기와 대화 앵커도 같은 패널로 연결합니다.
    const openFromLink = () => {
        if (new URL(location.href).searchParams.get('chat') === '1' || location.hash === '#ai-trainer') open();
    };
    window.addEventListener('hashchange', openFromLink);
    openFromLink();
})();
