        function appendMessage(type, sender, message) {
            const chatBox = document.getElementById('chat-box');

            const messageElement = document.createElement('div');
            messageElement.className = `chat-msg ${type}`;

            const senderElement = document.createElement('strong');
            senderElement.textContent = sender + ':';

            const contentElement = document.createElement('div');
            contentElement.className = 'chat-content';
            contentElement.textContent = message;
            if (type === 'chat-ai' && window.renderChatMarkdown) {
                window.renderChatMarkdown(contentElement, message);
            }

            messageElement.appendChild(senderElement);
            messageElement.appendChild(document.createElement('br'));
            messageElement.appendChild(contentElement);

            chatBox.appendChild(messageElement);
            chatBox.scrollTop = chatBox.scrollHeight;

            return messageElement;
        }

        const coachPanel = document.getElementById('ai-trainer');
        const actionUrl = coachPanel.dataset.actionUrl;
        const csrfToken = document.getElementById('coach-csrf').value;
        let chatToday = coachPanel.dataset.today;
        let selectedChatDate = chatToday;
        let chatBusy = false;
        let historyBusy = false;
        let retryUntil = 0;

        function showChatFailure(data, message, revising) {
            const input = document.getElementById('chat-input');
            input.value = message;
            const bubble = appendMessage('chat-ai', '안내', data.message || '답변을 가져오지 못했습니다.');
            if (data.request_id) {
                const reference = document.createElement('p');
                reference.textContent = '오류 확인 번호: ' + data.request_id;
                bubble.append(reference);
            }
            const seconds = Math.min(3600, Math.max(0, Number(data.retry_after) || 0));
            retryUntil = Math.max(retryUntil, Date.now() + seconds * 1000);
            const retry = document.createElement('button');
            retry.type = 'button';
            retry.className = 'button';
            retry.textContent = seconds ? `${seconds}초 후 다시 시도 가능` : '다시 시도';
            retry.disabled = seconds > 0;
            retry.addEventListener('click', () => {
                if (chatBusy || historyBusy || planRevisionBusy || selectedChatDate !== chatToday || Date.now() < retryUntil) return;
                input.value = message;
                document.getElementById('chat-request-mode').value = revising ? 'revise' : 'chat';
                sendMessage();
            });
            bubble.append(retry);
            if (seconds) setTimeout(() => {
                retry.disabled = false;
                retry.textContent = '다시 시도';
                updateChatControls();
            }, seconds * 1000 + 50);
        }

        function updateChatControls() {
            const archive = !chatToday || selectedChatDate !== chatToday;
            document.getElementById('chat-input').disabled = chatBusy || historyBusy || archive;
            document.getElementById('chat-send-button').disabled = chatBusy || historyBusy || archive || Date.now() < retryUntil;
            document.getElementById('chat-date').disabled = chatBusy || historyBusy;
            document.getElementById('chat-today-button').disabled = chatBusy || historyBusy;
            document.getElementById('chat-input').placeholder = archive ? '이전 대화는 읽기 전용입니다.' : '질문을 입력하세요...';
            document.getElementById('chat-request-mode').disabled = archive || chatBusy || historyBusy || planRevisionBusy;
            for (const id of ['plan-revision-apply','plan-revision-dismiss']) {
                document.getElementById(id).disabled = archive || chatBusy || historyBusy || planRevisionBusy;
            }
        }

        function populateChatDates(dates) {
            const select = document.getElementById('chat-date');
            const values = [...new Set([chatToday, ...dates])].filter(value => value <= chatToday).sort().reverse();
            select.replaceChildren();
            for (const value of values) {
                const option = document.createElement('option');
                option.value = value;
                option.textContent = value === chatToday ? `오늘 · ${value}` : `${value} 대화`;
                select.appendChild(option);
            }
            select.value = selectedChatDate;
        }

        async function loadChatHistory(day) {
            if (historyBusy) return false;
            historyBusy = true;
            updateChatControls();
            const status = document.getElementById('chat-status');
            status.textContent = '대화를 불러오는 중입니다...';
            try {
                const response = await fetch(coachPanel.dataset.historyUrl + (day ? '?date=' + encodeURIComponent(day) : ''), {cache: 'no-store'});
                const data = await response.json();
                if (!response.ok || data.status !== 'success') throw new Error(data.message || '대화를 불러오지 못했습니다.');
                chatToday = data.today;
                selectedChatDate = data.date;
                populateChatDates(data.dates);
                document.getElementById('chat-box').replaceChildren();
                if (!data.messages.length) {
                    appendMessage('chat-ai', '🤖 AI 트레이너', selectedChatDate === chatToday
                        ? '새로운 하루의 대화입니다. 오늘의 운동이나 식단에 대해 질문해보세요!'
                        : '이 날짜에 저장된 대화가 없습니다.');
                }
                for (const item of data.messages) {
                    appendMessage(item.is_ai ? 'chat-ai' : 'chat-user', item.is_ai ? '🤖 AI 트레이너' : '나', item.message);
                }
                status.textContent = selectedChatDate === chatToday
                    ? '오늘 대화 · 한국 시간 기준'
                    : `${selectedChatDate} 대화 · 읽기 전용`;
                return true;
            } catch (error) {
                document.getElementById('chat-date').value = selectedChatDate;
                status.textContent = '대화를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.';
                return false;
            } finally {
                historyBusy = false;
                updateChatControls();
            }
        }

        async function checkChatDay() {
            if (chatBusy || historyBusy) return;
            try {
                const response = await fetch(coachPanel.dataset.historyUrl + '?status=1', {cache: 'no-store'});
                const data = await response.json();
                if (!response.ok || data.status !== 'success') return;
                if (data.today !== chatToday) {
                    const viewingToday = selectedChatDate === chatToday;
                    const oldToday = chatToday;
                    chatToday = data.today;
                    if (viewingToday) {
                        if (!await loadChatHistory(chatToday)) { chatToday = oldToday; updateChatControls(); }
                    } else {
                        populateChatDates([...document.getElementById('chat-date').options].map(option => option.value));
                        updateChatControls();
                    }
                }
            } catch (error) {
                // 통신이 복구되면 다시 확인하며, 입력 중인 문장은 유지합니다.
            }
        }

        async function sendMessage() {
            if (Date.now() < retryUntil) return;
            if (chatBusy || historyBusy || planRevisionBusy || selectedChatDate !== chatToday) return;
            await checkChatDay();
            if (chatBusy || historyBusy || planRevisionBusy || selectedChatDate !== chatToday) return;
            const input = document.getElementById('chat-input');
            const message = input.value.trim();
            if (!message || message.length > 2000) return;
            chatBusy = true;
            updateChatControls();
            appendMessage('chat-user', '나', message);
            input.value = '';
            const revising = document.getElementById('chat-request-mode').value === 'revise';
            if (revising) showPlanRevision(null);
            try {
                const response = await fetch(revising ? actionUrl : coachPanel.dataset.chatUrl, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrfToken},
                    body: JSON.stringify({message: message, date: selectedChatDate})
                });
                const data = await response.json();
                if (data.today && data.today !== chatToday) {
                    chatToday = data.today;
                    await loadChatHistory(chatToday);
                    if (response.status === 409) {
                        input.value = message;
                        document.getElementById('chat-status').textContent = '날짜가 바뀌었습니다. 질문을 다시 전송해 주세요.';
                    } else if (data.status !== 'success') {
                        appendMessage('chat-ai', '안내', data.message || '답변을 가져오지 못했습니다.');
                    }
                } else if (response.ok && data.status === 'success') {
                    appendMessage('chat-ai', '🤖 AI 트레이너', data.reply);
                    if (data.proposal) showPlanRevision(data.proposal);
                } else {
                    showChatFailure(data, message, revising);
                }
            } catch (error) {
                showChatFailure({message:'서버와 통신할 수 없습니다. 요청이 처리되었을 수 있으니 대화·기록을 먼저 확인한 뒤 다시 시도해 주세요.'}, message, revising);
            } finally {
                chatBusy = false;
                updateChatControls();
                if (selectedChatDate === chatToday && coachPanel.open) input.focus();
            }
        }

        let pendingPlanRevision = null;
        let planRevisionBusy = false;
        function showPlanRevision(proposal) {
            pendingPlanRevision = proposal;
            const preview = document.getElementById('plan-revision-preview');
            preview.hidden = !proposal;
            const changes = document.getElementById('plan-revision-changes');
            changes.replaceChildren();
            if (!proposal) return;
            document.getElementById('plan-revision-summary').textContent = '요청: ' + proposal.request + '\n' + proposal.summary;
            for (const change of proposal.changes) {
                if (proposal.kind !== 'weekly_plan') {
                    const item = document.createElement('p');
                    item.textContent = change.label + ': ' + String(change.before ?? '없음') + ' → ' + String(change.after ?? '없음');
                    changes.append(item);
                    continue;
                }
                const day = document.createElement('details');
                const title = document.createElement('summary');
                title.textContent = change.date + ' 변경 내용';
                day.append(title);
                for (const [label, value] of [['변경 전', change.before], ['변경 후', change.after]]) {
                    const heading = document.createElement('strong');
                    heading.textContent = label;
                    const exercise = document.createElement('p');
                    exercise.textContent = value.exercise_minutes ? `${value.exercise_name} ${value.exercise_minutes}분` : '휴식일';
                    const action = document.createElement('p');
                    action.textContent = value.action;
                    day.append(heading, exercise, action);
                    for (const meal of value.meals) {
                        const item = document.createElement('p');
                        item.textContent = `${meal.label}: ${meal.food_name} · ${meal.portion} · ${meal.calories} kcal (추정치)`;
                        day.append(item);
                    }
                }
                changes.append(day);
            }
            document.getElementById('plan-revision-status').textContent = '미리보기입니다. 변경 적용을 눌러야 저장됩니다. 저장 후 결과 확인 링크로 최신 화면을 확인하세요.';
        }
        async function finishPlanRevision(action) {
            if (!pendingPlanRevision || planRevisionBusy || chatBusy || historyBusy || selectedChatDate !== chatToday) return;
            planRevisionBusy = true;
            const buttons = ['plan-revision-apply','plan-revision-dismiss'].map(id => document.getElementById(id));
            buttons.forEach(button => { button.disabled = true; });
            const status = document.getElementById('plan-revision-status');
            try {
                const response = await fetch(actionUrl, {
                    method:'POST', headers:{'Content-Type':'application/json','X-CSRFToken':csrfToken},
                    body:JSON.stringify({action,nonce:pendingPlanRevision.nonce})
                });
                const data = await response.json();
                status.textContent = data.message || '요청을 처리하지 못했습니다.';
                if (response.ok && data.status === 'success') {
                    showPlanRevision(null);
                    if (action === 'apply') {
                        if (data.theme) document.dispatchEvent(new CustomEvent('app:theme', {detail:{theme:data.theme}}));
                        appendMessage('chat-ai','🤖 AI 트레이너',data.message);
                        const link = document.createElement('a');
                        link.href = data.plan_url || data.result_url;
                        link.textContent = '변경 결과 확인 →';
                        status.append(document.createElement('br'), link);
                    }
                } else if (response.status === 409) {
                    showPlanRevision(null);
                }
            } catch (_) {
                status.textContent = '처리 결과를 확인하지 못했습니다. 페이지를 새로고침해 확인해 주세요.';
            } finally {
                planRevisionBusy = false;
                updateChatControls();
            }
        }
        document.getElementById('plan-revision-apply').addEventListener('click', () => finishPlanRevision('apply'));
        document.getElementById('plan-revision-dismiss').addEventListener('click', () => finishPlanRevision('dismiss'));
        document.addEventListener('coach:opened', async () => {
            await loadChatHistory(selectedChatDate);
            fetch(actionUrl, {cache:'no-store'}).then(response => response.ok ? response.json() : null).then(data => {
                if (data?.status === 'success') showPlanRevision(data.proposal || null);
            }).catch(() => {});
        });

        // 자정 전환, 백그라운드 탭 복귀, 절전 해제 후에도 서버의 오늘 날짜를 확인합니다.
        function scheduleMidnightCheck() {
            const koreaNow = new Date(Date.now() + 9 * 60 * 60 * 1000);
            const elapsed = ((koreaNow.getUTCHours() * 60 + koreaNow.getUTCMinutes()) * 60 + koreaNow.getUTCSeconds()) * 1000 + koreaNow.getUTCMilliseconds();
            setTimeout(async () => { await checkChatDay(); scheduleMidnightCheck(); }, 86400000 - elapsed + 300);
        }
        updateChatControls();
        scheduleMidnightCheck();
        document.addEventListener('visibilitychange', () => { if (!document.hidden && coachPanel.open) checkChatDay(); });
        setInterval(() => { if (coachPanel.open) checkChatDay(); }, 60000);

