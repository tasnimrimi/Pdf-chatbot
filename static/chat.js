const $ = id => document.getElementById(id);
const storageKey = 'ml-essentials-chat-v1';
const form = $('question-form');
const input = $('question');
const conversation = $('conversation');
const transcript = $('transcript');
const actionsDialog = $('actions-dialog');
const narrow = matchMedia('(max-width: 720px)');
const requests = new Map();
const drafts = new Map();
let noticeTimer;
let editing = null;
let deleteConfirm = false;
let store = { chats: [], active: null, theme: null };

try {
  const saved = JSON.parse(localStorage.getItem(storageKey));
  if (saved && Array.isArray(saved.chats)) store = saved;
} catch {
  // An unavailable or corrupted browser store should not prevent chatting.
}
if (!store.chats.some(chat => chat.id === store.active)) store.active = null;

function activeChat() {
  return store.chats.find(chat => chat.id === store.active);
}

function notify(text) {
  $('notice').textContent = text;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => { $('notice').textContent = ''; }, 2800);
}

function save() {
  try {
    localStorage.setItem(storageKey, JSON.stringify(store));
  } catch {
    notify('Could not save chat history in this browser.');
  }
}

function icon(name) {
  const namespace = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(namespace, 'svg');
  const use = document.createElementNS(namespace, 'use');
  svg.setAttribute('aria-hidden', 'true');
  use.setAttribute('href', '#i-' + name);
  svg.append(use);
  return svg;
}

function iconButton(name, label, action) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'icon-button';
  button.title = label;
  button.setAttribute('aria-label', label);
  button.append(icon(name));
  button.addEventListener('click', action);
  return button;
}

function sidebar(open) {
  if (narrow.matches) {
    $('sidebar').classList.toggle('mobile-open', open);
    $('scrim').hidden = !open;
    document.querySelector('.main').inert = open;
  } else {
    document.body.classList.toggle('sidebar-hidden', !open);
  }
}

function hideMobileSidebar() {
  if (narrow.matches) sidebar(false);
}

function selectChat(id) {
  drafts.set(store.active, input.value);
  store.active = id;
  input.value = drafts.get(id) || '';
  hideMobileSidebar();
  save();
  render(true);
}

function renderHistory() {
  const list = $('history-list');
  const query = $('history-search').value.trim().toLowerCase();
  list.replaceChildren();
  const matches = store.chats
    .filter(chat => !query || [chat.title, ...chat.turns.flatMap(turn => [turn.question, turn.answer])]
      .some(value => value?.toLowerCase().includes(query)))
    .sort((left, right) => right.updated - left.updated);

  for (const chat of matches) {
    const row = document.createElement('div');
    row.className = 'history-row' + (chat.id === store.active ? ' active' : '');
    const pick = document.createElement('button');
    pick.className = 'history-chat';
    pick.type = 'button';
    pick.title = chat.title;
    if (chat.id === store.active) pick.setAttribute('aria-current', 'true');
    const title = document.createElement('span');
    title.textContent = chat.title;
    pick.append(icon('chat'), title);
    pick.addEventListener('click', () => { selectChat(chat.id); input.focus(); });
    const menu = iconButton('more', 'Options for ' + chat.title, () => showOptions(chat));
    menu.setAttribute('aria-haspopup', 'dialog');
    row.append(pick, menu);
    list.append(row);
  }
  if (!matches.length) {
    const empty = document.createElement('p');
    empty.className = 'history-empty';
    empty.textContent = query ? 'No matching chats.' : 'Your chats will appear here.';
    list.append(empty);
  }
}

function sourceLinks(sources) {
  const list = document.createElement('ul');
  list.className = 'sources';
  list.setAttribute('aria-label', 'Textbook sources');
  for (const source of sources) {
    const row = document.createElement('li');
    const link = document.createElement('a');
    const params = new URLSearchParams({kind: source.type, section: source.section, label: source.label});
    if (source.regions?.length) params.set('regions', source.regions.join(','));
    link.href = '/source/' + encodeURIComponent(source.page) + '?' + params + '#evidence';
    link.target = '_blank';
    link.rel = 'noopener';
    link.title = source.section;
    link.append(icon('book'), (source.label || source.section) + ' · PDF p. ' + source.page, icon('external'));
    row.append(link);
    list.append(row);
  }
  return list;
}

function errorHelp(chat, turn) {
  const detail = turn.error || '';
  let title = 'The answer could not be loaded';
  let guidance = 'Select Retry to send the same question again.';
  if (turn.errorStatus === 429 || /quota|rate limit/i.test(detail)) {
    title = 'Gemini usage limit reached';
    guidance = 'Wait about a minute before retrying. If you’ve used the daily quota, retry after it resets.';
  } else if (/GEMINI_API_KEY|GEMINI_MODEL|API key|book index/i.test(detail)) {
    title = 'The chatbot needs setup';
    guidance = detail + ' Then select Retry.';
  } else if (/temporarily unavailable|HTTP 50[0234]/i.test(detail) || turn.errorStatus === 503) {
    title = 'Gemini is temporarily unavailable';
    guidance = 'Wait a few seconds, then select Retry. Your question is still here.';
  } else if (/timed out/i.test(detail)) {
    title = 'The answer took too long';
    guidance = 'Select Retry to give Gemini another chance to answer the same question.';
  } else if (turn.errorStatus === 0) {
    title = 'Couldn’t reach the chatbot';
    guidance = 'Check that the local chatbot server is running, then select Retry.';
  }
  const card = document.createElement('div');
  card.className = 'answer-help';
  const heading = document.createElement('strong');
  heading.textContent = title;
  const instruction = document.createElement('p');
  instruction.textContent = guidance;
  const retry = iconButton('retry', 'Retry question', () => requestAnswer(chat, turn));
  retry.className = 'retry-button';
  retry.append('Retry');
  retry.disabled = requests.has(chat.id);
  card.append(heading, instruction, retry);
  return card;
}

function turnElement(chat, turn, isLast) {
  const entry = document.createElement('article');
  entry.className = 'turn';
  const question = document.createElement('p');
  question.className = 'user-message';
  question.textContent = turn.question;
  const answer = document.createElement('div');
  const pending = requests.get(chat.id)?.turn === turn;
  const showHelp = !pending && turn.error && turn.error !== 'Response stopped.';
  answer.className = 'answer' + (!turn.answer ? ' is-status' : '');
  const avatar = document.createElement('span');
  avatar.className = 'message-avatar';
  avatar.append(icon('book'));
  const content = document.createElement('div');
  content.className = 'answer-content';
  const body = document.createElement('div');
  body.className = 'answer-text';
  if (turn.answer && !pending) {
    body.append(formatAnswer(turn.answer));
  } else if (!showHelp) {
    body.textContent = pending ? 'Looking in the textbook…' :
      turn.error || 'The response was interrupted.';
  }
  if (body.childNodes.length) content.append(body);
  if (turn.answer && turn.sources?.length) content.append(sourceLinks(turn.sources));
  if (showHelp) content.append(errorHelp(chat, turn));
  if (!pending) {
    const actions = document.createElement('div');
    actions.className = 'message-actions';
    if (turn.answer) {
      let resetCopy;
      const copyButton = iconButton('copy', 'Copy answer', async () => {
        try {
          await navigator.clipboard.writeText(turn.answer);
          clearTimeout(resetCopy);
          copyButton.replaceChildren(icon('check'));
          copyButton.classList.add('copied');
          copyButton.setAttribute('aria-label', 'Copied');
          copyButton.removeAttribute('title');
          resetCopy = setTimeout(() => {
            copyButton.replaceChildren(icon('copy'));
            copyButton.classList.remove('copied');
            copyButton.setAttribute('aria-label', 'Copy answer');
            copyButton.title = 'Copy answer';
          }, 1800);
        } catch {
          notify('Copy unavailable. You can select the answer text.');
        }
      });
      actions.append(copyButton);
    }
    if (isLast && !showHelp && !requests.has(chat.id)) {
      actions.append(iconButton('retry', turn.answer ? 'Regenerate answer' : 'Retry question',
        () => requestAnswer(chat, turn)));
    }
    content.append(actions);
  }
  answer.append(avatar, content);
  entry.append(question, answer);
  return entry;
}

function updateComposer() {
  input.style.height = 'auto';
  input.style.height = Math.min(input.scrollHeight, 155) + 'px';
  const pending = requests.has(store.active);
  $('send').hidden = pending;
  $('send').disabled = !input.value.trim() || pending;
  $('stop').hidden = !pending;
}

function render(scroll = false) {
  const chat = activeChat();
  const previousScroll = conversation.scrollTop;
  $('active-title').textContent = chat?.title || 'New chat';
  $('chat-options').hidden = !chat;
  $('welcome').hidden = Boolean(chat?.turns.length);
  transcript.hidden = !chat?.turns.length;
  transcript.replaceChildren(...(chat?.turns.map((turn, index) =>
    turnElement(chat, turn, index === chat.turns.length - 1)) || []));
  renderHistory();
  updateComposer();
  conversation.scrollTop = scroll ? conversation.scrollHeight : previousScroll;
}

async function requestAnswer(chat, turn) {
  if (requests.has(chat.id)) return;
  const controller = new AbortController();
  const previousAnswer = {answer: turn.answer, sources: turn.sources};
  requests.set(chat.id, { controller, turn });
  turn.answer = null;
  turn.error = null;
  turn.errorStatus = null;
  turn.sources = [];
  chat.updated = Date.now();
  save();
  render(true);

  const history = chat.turns.slice(0, chat.turns.indexOf(turn))
    .filter(previous => previous.answer)
    .slice(-2).map(previous => previous.question);
  try {
    const response = await fetch('/ask', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(history.length ? {question: turn.question, history} : {question: turn.question}),
      signal: controller.signal,
    });
    const result = await response.json().catch(() => null);
    if (!response.ok) {
      throw Object.assign(new Error(typeof result?.detail === 'string' ? result.detail :
        'The question could not be processed.'), {status: response.status});
    }
    if (typeof result?.answer !== 'string' || !Array.isArray(result.sources)) {
      throw Object.assign(new Error('The chatbot returned an unreadable answer.'), {status: 502});
    }
    turn.answer = result.answer;
    let regions = [];
    try {
      regions = JSON.parse(response.headers.get('X-Source-Regions') || '[]');
    } catch {
      // Older servers and saved citations still resolve from page and section.
    }
    turn.sources = result.sources.map((source, i) => ({
      ...source, regions: Array.isArray(regions?.[i]) ? regions[i] : [],
    }));
  } catch (error) {
    const message = error.name === 'AbortError' ? 'Response stopped.' :
      (error.message || 'Could not reach the chatbot.');
    if (previousAnswer.answer) Object.assign(turn, previousAnswer);
    turn.error = message;
    turn.errorStatus = error.status ?? 0;
  } finally {
    requests.delete(chat.id);
    save();
    if (store.active === chat.id) render(true);
  }
}

function showOptions(chat) {
  editing = chat;
  deleteConfirm = false;
  $('actions-title').textContent = 'Chat settings';
  $('rename-input').value = chat.title;
  $('rename-input').hidden = false;
  actionsDialog.querySelector('label').hidden = false;
  $('delete-warning').hidden = true;
  $('save-chat').hidden = false;
  $('delete-chat').lastChild.textContent = 'Delete chat';
  actionsDialog.showModal();
  $('rename-input').select();
}

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const dark = theme === 'dark';
  $('theme-icon').setAttribute('href', dark ? '#i-sun' : '#i-moon');
  $('theme-label').textContent = dark ? 'Light mode' : 'Dark mode';
  document.querySelector('meta[name="theme-color"]').content = dark ? '#1b1d20' : '#fcfaf5';
}

function search(open) {
  $('search-box').hidden = !open;
  $('search-toggle').setAttribute('aria-expanded', open);
  if (open) {
    sidebar(true);
    $('history-search').focus();
  } else {
    $('history-search').value = '';
    renderHistory();
  }
}

$('open-sidebar').addEventListener('click', () => { sidebar(true); $('close-sidebar').focus(); });
$('close-sidebar').addEventListener('click', () => { sidebar(false); $('open-sidebar').focus(); });
$('scrim').addEventListener('click', () => { sidebar(false); $('open-sidebar').focus(); });
narrow.addEventListener('change', () => {
  $('sidebar').classList.remove('mobile-open');
  $('scrim').hidden = true;
  document.querySelector('.main').inert = false;
});
$('new-chat').addEventListener('click', () => { selectChat(null); input.focus(); });
$('search-toggle').addEventListener('click', () => search($('search-box').hidden));
$('history-search').addEventListener('input', renderHistory);
document.addEventListener('keydown', event => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k' && !actionsDialog.open) {
    event.preventDefault();
    search(true);
  } else if (event.key === 'Escape' && !actionsDialog.open && !$('scrim').hidden) {
    sidebar(false);
    $('open-sidebar').focus();
  }
});

$('theme').addEventListener('click', () => {
  store.theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  setTheme(store.theme);
  save();
});
$('chat-options').addEventListener('click', () => showOptions(activeChat()));
$('cancel-actions').addEventListener('click', () => actionsDialog.close());
$('actions-form').addEventListener('submit', event => {
  event.preventDefault();
  if (deleteConfirm) return;
  const title = $('rename-input').value.trim();
  if (!title) { $('rename-input').focus(); return; }
  editing.title = title;
  actionsDialog.close();
  save();
  render();
});
$('delete-chat').addEventListener('click', () => {
  if (!deleteConfirm) {
    deleteConfirm = true;
    $('actions-title').textContent = 'Delete this chat?';
    $('rename-input').hidden = true;
    actionsDialog.querySelector('label').hidden = true;
    $('delete-warning').hidden = false;
    $('save-chat').hidden = true;
    $('delete-chat').lastChild.textContent = 'Delete permanently';
    $('cancel-actions').focus();
    return;
  }
  requests.get(editing.id)?.controller.abort();
  store.chats = store.chats.filter(chat => chat.id !== editing.id);
  actionsDialog.close();
  if (store.active === editing.id) selectChat(null);
  else { save(); render(); }
  drafts.delete(editing.id);
  notify('Chat deleted.');
});

document.querySelectorAll('.suggestion').forEach(button => {
  button.addEventListener('click', () => {
    input.value = button.dataset.question;
    form.requestSubmit();
  });
});
input.addEventListener('input', updateComposer);
input.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    if (!$('send').disabled) form.requestSubmit();
  }
});
$('stop').addEventListener('click', () => requests.get(store.active)?.controller.abort());
form.addEventListener('submit', event => {
  event.preventDefault();
  const question = input.value.trim();
  if (!question || requests.has(store.active)) return;
  let chat = activeChat();
  if (!chat) {
    const title = question.replace(/\s+/g, ' ');
    chat = { id: crypto.randomUUID(), title: title.length > 55 ? title.slice(0, 54) + '…' : title,
      updated: Date.now(), turns: [] };
    store.chats.push(chat);
    store.active = chat.id;
    drafts.delete(null);
  }
  const turn = { question, answer: null, sources: [], error: null };
  chat.turns.push(turn);
  input.value = '';
  input.focus();
  requestAnswer(chat, turn);
});

setTheme(store.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
render(true);
