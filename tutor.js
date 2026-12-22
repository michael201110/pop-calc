// Loaded by the Pages preview only. Provider credentials stay with the visitor.
const tasks = [
  'Answer the question.', 'Solve the problem.', 'Explain the calculator expression and result.',
  'Transcribe the problem in the photo before helping. Ask if anything is unclear.',
  'Give one practice question on this topic. Wait for an attempt before grading it.'
];
const styles = ['Give one hint without revealing the answer.', 'Use short numbered steps.', 'Answer concisely.'];
const ascii = s => s.replaceAll('−','-').replaceAll('×','*').replaceAll('÷','/')
  .replaceAll('π','pi').replaceAll('²','^2').replaceAll('√','sqrt').replaceAll('→','->')
  .replace(/[^ -~\n]/g, ' ');

export function createTutor(send) {
  const get = id => document.getElementById(id);
  const connect = get('connectTutor'), status = get('tutorStatus');
  const menu = get('tutorMenu');
  menu.onchange = () => tap([40,41,42,35,36,37][menu.selectedIndex]);
  const photo = get('tutorPhoto'), input = get('tutorInput'), mode = get('tutorMode');
  let enabled = false, active, state;
  const tap = n => { document.activeElement?.blur(); send('tap ' + n); };
  get('openTutor').onclick = e => { e.currentTarget.blur(); send('tutor'); };
  get('tutorBack').onclick = () => tap(5);
  get('tutorOK').onclick = () => tap(49);
  mode.onclick = () => tap(29);
  input.oninput = () => {
    const text = ascii(input.value).replaceAll('\n',' ').slice(0,360);
    const cursor = input.selectionStart;
    send('tutor set ' + text);
    input.setSelectionRange(cursor,cursor);
  };
  input.onkeydown = e => {
    if (e.key === 'Enter' || e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      tap(e.key === 'Enter' ? 49 : 5);
    }
  };
  connect.onclick = async () => {
    connect.blur();
    connect.disabled = true;
    try {
      if (enabled) {
        enabled = false;
        active?.controller.abort();
        status.textContent = 'Disconnected';
      } else {
        if (!window.puter) {
          status.textContent = 'Loading…';
          await new Promise((resolve,reject) => {
            const script = document.createElement('script');
            script.src = 'https://js.puter.com/v2/';
            script.onload = resolve;
            script.onerror = reject;
            document.head.append(script);
          });
          if (!window.puter.auth.isSignedIn()) {
            status.textContent = 'Sign in to continue';
            connect.textContent = 'Sign in';
            return;
          }
        }
        if (!window.puter.auth.isSignedIn()) await window.puter.auth.signIn();
        enabled = window.puter.auth.isSignedIn() && !state.restricted;
        status.textContent = enabled ? 'Connected' : 'Disconnected';
      }
      connect.textContent = enabled ? 'Disconnect' : 'Enable Puter';
    } catch {
      status.textContent = 'Connection failed';
    } finally {
      connect.disabled = false;
    }
  };

  async function ask(s, job) {
    const prefix = 'tutor ' + job.id + ' ';
    const reply = text => { if (active === job) send(prefix + text); };
    const timer = setTimeout(() => job.controller.abort(), 60000);
    try {
      if (!enabled || !window.puter?.auth.isSignedIn()) return reply('Enable Puter in the preview, then retry.');
      const angle = s.gradian ? 'gradian' : s.degrees ? 'degree' : 'radian';
      const messages = [{role:'system',content:
        'You are a calculator tutor. Use plain ASCII, no Markdown or LaTeX. Use ^, / and sqrt(). ' +
        'Keep replies under 250 words. Calculator angle mode is ' + angle + '. ' +
        tasks[s.tutor_item] + ' ' + styles[s.tutor_mode]}];
      if (s.tutor_context) messages.push({role:'user',content:'Prior exchange:\n' + s.tutor_context});
      let content = s.tutor_draft;
      if (s.tutor_item === 3) {
        const file = photo.files[0];
        if (!file || !['image/png','image/jpeg','image/webp'].includes(file.type) || file.size > 5*1024*1024)
          return reply('Choose a PNG, JPEG or WebP up to 5 MB.');
        const url = await new Promise((resolve,reject) => {
          const reader = new FileReader();
          reader.onload = () => resolve(reader.result);
          reader.onerror = reject;
          reader.readAsDataURL(file);
        });
        content = [{type:'text',text:content},{type:'image_url',image_url:{url}}];
      }
      if (active !== job) return;
      messages.push({role:'user',content});
      const stream = await window.puter.ai.chat(messages, {
        stream:true, max_tokens:650, signal:job.controller.signal
      });
      let received = 0;
      for await (const chunk of stream) {
        if (active !== job) return;
        const text = ascii(chunk.text || '').slice(0,3600-received);
        for (let i=0;i<text.length;i+=400) reply('part ' + text.slice(i,i+400));
        received += text.length;
        if (received >= 3600) break;
      }
      reply(received ? 'done' : 'Empty reply. Try again.');
    } catch {
      reply(job.controller.signal.aborted ? 'Request stopped. Retry when ready.' : 'Could not get a reply. Check Puter access.');
    } finally {
      clearTimeout(timer);
    }
  }

  return s => {
    state = s;
    const open = s.page === 'tutor' && !s.restricted && s.power_state === 'active';
    if (active && (!open || active.id !== s.tutor_request)) {
      active.controller.abort();
      active = null;
    }
    if (s.restricted) enabled = false;
    get('tutorCard').hidden = s.restricted || s.power_state !== 'active';
    get('tutorControls').hidden = !open;
    get('openTutor').hidden = open;
    menu.hidden = !open || s.tutor_view !== 0;
    if (!menu.hidden && menu.selectedIndex !== s.tutor_item) menu.selectedIndex = s.tutor_item;
    const editing = open && s.tutor_view === 1;
    photo.hidden = !editing || s.tutor_item !== 3;
    if (!open || s.tutor_item !== 3 || (!editing && !s.tutor_request)) photo.value = '';
    input.hidden = mode.hidden = !editing;
    const value = editing ? s.tutor_draft : '';
    if (input.value !== value) input.value = value;
    const style = ['Hint','Steps','Answer'][s.tutor_mode] || 'Mode';
    if (mode.textContent !== style) mode.textContent = style;
    const action = editing ? 'Send' : s.tutor_request ? 'Receiving…' : s.tutor_view === 2 ? 'Follow up' : 'OK';
    if (get('tutorOK').textContent !== action) get('tutorOK').textContent = action;
    get('tutorOK').disabled = !!s.tutor_request;
    const text = open ? (s.tutor_note || (s.tutor_view === 2 ? s.tutor_answer : '')) : '';
    if (get('tutorText').textContent !== text) get('tutorText').textContent = text;
    if (open && s.tutor_request && !active) {
      active = {id:s.tutor_request,controller:new AbortController()};
      // Allow the firmware dispatch and LCD render to finish before reporting errors.
      const job = active;
      queueMicrotask(() => { if (job === active) ask(s,job); });
    }
  };
}
