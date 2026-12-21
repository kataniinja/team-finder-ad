const select = selector => document.querySelector(selector);
const feedback = select('#feedback');

function notify(message) {
  feedback.textContent = message;
  clearTimeout(notify.timeout);
  notify.timeout = setTimeout(() => feedback.textContent = '', 3500);
}

async function post(url, data = {}) {
  const response = await fetch(url, {
    method: 'POST',
    headers: {'X-CSRFToken': select('[name=csrfmiddlewaretoken]').value},
    body: new URLSearchParams(data)
  });
  if (response.redirected) {
    location.assign(response.url);
    return;
  }
  if (!response.ok) throw new Error('Не удалось сохранить. Обновите страницу и повторите.');
  return response.json();
}

document.addEventListener('click', async event => {
  const button = event.target.closest('button');
  if (!button) return;
  const {share, post: url, remove} = button.dataset;
  if (share !== undefined) {
    try {
      await navigator.clipboard.writeText(location.href);
      notify('Ссылка скопирована');
    } catch {
      window.prompt('Скопируйте ссылку', location.href);
    }
  }
  if (!url && !remove) return;
  button.disabled = true;
  try {
    await post(url || remove);
    if (remove) button.parentElement.remove();
    else location.reload();
  } catch {
    notify('Действие недоступно. Обновите страницу.');
    button.disabled = false;
  }
});

const editor = select('#skills');
if (editor) {
  const input = editor.querySelector('input[type=text]');
  const options = select('#options');
  let timer;
  let revision = 0;
  editor.ontoggle = () => { if (editor.open) input.focus(); };

  function option(label, data) {
    const button = document.createElement('button');
    button.className = 'tag';
    button.textContent = label;
    button.onclick = async () => {
      revision++;
      options.replaceChildren();
      input.disabled = true;
      try {
        const result = await post(editor.dataset.add, data);
        if (result.added) {
          const tag = document.createElement('span');
          tag.className = 'tag';
          const remove = document.createElement('button');
          remove.className = 'link';
          remove.textContent = '×';
          remove.setAttribute('aria-label', 'Удалить ' + result.name);
          remove.dataset.remove = new URL('../' + result.skill_id + '/remove/',
            new URL(editor.dataset.add, location.href)).pathname;
          tag.append(result.name, remove);
          select('#tags').append(tag);
        } else notify('Этот навык уже есть в профиле');
        input.value = '';
      } catch {
        notify('Не удалось добавить навык. Повторите ввод.');
      } finally {
        input.disabled = false;
        input.focus();
      }
    };
    options.append(button);
  }

  input.oninput = () => {
    clearTimeout(timer);
    const current = ++revision;
    const name = input.value.trim().replace(/\s+/g, ' ');
    options.replaceChildren();
    if (!name) return;
    timer = setTimeout(async () => {
      try {
        const response = await fetch(editor.dataset.search + '?q=' + encodeURIComponent(name));
        const items = await response.json();
        if (revision !== current) return;
        items.forEach(item => option(item.name, {skill_id: item.id}));
        if (!items.some(item => item.name.toLowerCase() === name.toLowerCase())) {
          option('Создать «' + name + '»', {name});
        }
      } catch {
        notify('Не удалось загрузить подсказки');
      }
    }, 200);
  };
  input.onkeydown = event => {
    if (event.key === 'Enter') options.firstElementChild?.click();
    if (event.key === 'Escape') editor.open = false;
  };
}
