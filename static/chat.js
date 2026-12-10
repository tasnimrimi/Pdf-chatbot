const form = document.querySelector('#question-form');
const input = document.querySelector('#question');
const send = document.querySelector('#send');
const transcript = document.querySelector('#transcript');

function scrollToLatest() {
  transcript.scrollTop = transcript.scrollHeight;
}

function message(type, text, sources = []) {
  const entry = document.createElement('article');
  entry.className = `message ${type}`;
  const body = document.createElement('p');
  body.textContent = text;
  entry.append(body);
  if (sources.length) {
    const list = document.createElement('ul');
    list.className = 'source-list';
    list.setAttribute('aria-label', 'Sources');
    for (const source of sources) {
      const item = document.createElement('li');
      item.textContent = `${source.label || source.section} · PDF p. ${source.page}`;
      item.title = source.section;
      list.append(item);
    }
    entry.append(list);
  }
  transcript.append(entry);
  scrollToLatest();
  return entry;
}

document.querySelectorAll('.sample').forEach(button => {
  button.addEventListener('click', () => {
    input.value = button.lastChild.textContent.trim();
    form.requestSubmit();
  });
});

form.addEventListener('submit', async event => {
  event.preventDefault();
  const question = input.value.trim();
  if (send.disabled) return;
  if (!question) {
    input.value = '';
    input.reportValidity();
    return;
  }
  document.querySelector('#welcome')?.remove();
  message('question', question);
  input.value = '';
  send.disabled = true;
  const pending = message('answer', 'Looking in the textbook…');
  try {
    const response = await fetch('/ask', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({question}),
    });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(typeof result.detail === 'string' ? result.detail : 'The question could not be processed.');
    }
    pending.remove();
    message('answer', result.answer, result.sources);
  } catch (error) {
    pending.remove();
    message('error', error.message || 'Could not reach the chatbot.');
    if (!input.value) input.value = question;
  } finally {
    send.disabled = false;
    input.focus();
  }
});
