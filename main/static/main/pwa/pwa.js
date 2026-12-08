(() => {
    const source = document.currentScript;
    const buttons = [...document.querySelectorAll('[data-pwa-install]')];
    const status = document.querySelector('[data-pwa-status]');
    const standalone = matchMedia('(display-mode: standalone)');
    let pendingInstall = null;
    const installed = () => standalone.matches || navigator.standalone === true;
    const message = text => { if (status) status.textContent = text; };
    const refresh = () => {
        buttons.forEach(button => {
            button.hidden = false;
            button.disabled = installed();
            button.textContent = installed() ? '앱으로 실행 중' : '앱 설치';
        });
        if (installed()) message('설치된 앱으로 실행 중입니다. 홈 화면 아이콘에서 다시 열 수 있습니다.');
    };

    window.addEventListener('beforeinstallprompt', event => {
        // 자동 팝업 대신 설치 안내 화면에서 사용자가 직접 설치합니다.
        event.preventDefault();
        pendingInstall = event;
        refresh();
        if (!installed()) message('앱을 설치할 수 있습니다. 아래 앱 설치 버튼을 눌러 주세요.');
    });
    buttons.forEach(button => button.addEventListener('click', async () => {
        if (!pendingInstall) {
            message('현재 브라우저에서는 메뉴를 통해 설치해 주세요. 아래에서 Android·iPhone·PC 방법을 확인할 수 있습니다.');
            const methods = document.getElementById('pwa-install-methods');
            methods?.scrollIntoView({block: 'start'});
            methods?.focus({preventScroll: true});
            return;
        }
        const prompt = pendingInstall;
        pendingInstall = null;
        button.disabled = true;
        try {
            await prompt.prompt();
            const choice = await prompt.userChoice;
            message(choice.outcome === 'accepted'
                ? '설치를 요청했습니다. 완료되면 홈 화면 또는 앱 목록에서 확인하세요.'
                : '설치를 취소했습니다. 브라우저 메뉴에서 다시 설치할 수 있습니다.');
        } catch {
            message('아래 브라우저별 안내에 따라 홈 화면에 추가해 주세요.');
        } finally {
            button.disabled = false;
            refresh();
        }
    }));
    window.addEventListener('appinstalled', () => {
        pendingInstall = null;
        refresh();
        message('설치가 완료되었습니다. 홈 화면 또는 앱 목록에서 AI헬스 트레이너를 열어 주세요.');
    });
    standalone.addEventListener('change', refresh);
    refresh();

    if ('serviceWorker' in navigator && window.isSecureContext && source?.dataset.workerUrl) {
        navigator.serviceWorker.register(source.dataset.workerUrl, {
            scope: '/', updateViaCache: 'none',
        }).catch(() => {
            message('설치 준비를 완료하지 못했습니다. 연결을 확인한 뒤 새로고침해 주세요. 웹 기능은 계속 사용할 수 있습니다.');
        });
    } else if (!window.isSecureContext) {
        message('앱 설치는 HTTPS 주소로 접속한 뒤 이용해 주세요.');
    }
})();
