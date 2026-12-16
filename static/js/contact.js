(() => {
  const dialog = document.getElementById('contact-dialog');
  const opener = document.querySelector('[data-contact-open]');
  const closeButton = dialog?.querySelector('[data-contact-close]');
  if (!dialog || !opener || !closeButton) return;
  let lastFocus = null;

  function updateVisibility() {
    document.body.classList.toggle('page-hidden', document.hidden);
  }

  updateVisibility();
  document.addEventListener('visibilitychange', updateVisibility);

  function open() {
    lastFocus = document.activeElement;
    dialog.showModal();
    requestAnimationFrame(() => dialog.classList.add('is-open'));
    closeButton.focus();
  }

  function close() {
    dialog.classList.remove('is-open');
    dialog.classList.add('is-closing');
    const finish = () => {
      dialog.close();
      dialog.classList.remove('is-closing');
      lastFocus?.focus();
    };
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) finish();
    else setTimeout(finish, 180);
  }

  opener.addEventListener('click', open);
  closeButton.addEventListener('click', close);
  dialog.addEventListener('cancel', event => { event.preventDefault(); close(); });
  dialog.addEventListener('click', event => { if (event.target === dialog) close(); });
  dialog.addEventListener('keydown', event => {
    if (event.key !== 'Tab') return;
    const items = [...dialog.querySelectorAll('button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), a[href]')].filter(el => el.getClientRects().length && !el.closest('.honeypot'));
    if (!items.length) return;
    if (event.shiftKey && document.activeElement === items[0]) { event.preventDefault(); items.at(-1).focus(); }
    else if (!event.shiftKey && document.activeElement === items.at(-1)) { event.preventDefault(); items[0].focus(); }
  });

  function renderTurnstile() {
    const slot = dialog.querySelector('.turnstile-slot');
    if (!slot) return;
    const render = () => { if (window.turnstile && !slot.dataset.rendered) { window.turnstile.render(slot, {sitekey: slot.dataset.sitekey}); slot.dataset.rendered = 'true'; } };
    if (window.turnstile) return render();
    const existingScript = document.querySelector('script[data-turnstile]');
    if (existingScript) { existingScript.addEventListener('load', render, {once: true}); return; }
    const script = document.createElement('script');
    script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
    script.async = true;
    script.dataset.turnstile = 'true';
    script.onload = render;
    document.head.append(script);
  }

  document.body.addEventListener('htmx:afterSwap', event => {
    if (event.detail.target?.id !== 'contact-modal-content') return;
    renderTurnstile();
    const target = dialog.querySelector('.modal-feedback') || dialog.querySelector('#id_name');
    target?.focus();
  });
  document.body.addEventListener('htmx:beforeRequest', event => {
    if (event.detail.elt?.id !== 'contact-form') return;
    const form = event.detail.elt;
    if (form.dataset.submitting === 'true') {
      event.preventDefault();
      return;
    }
    form.dataset.submitting = 'true';
    form.setAttribute('aria-busy', 'true');
    const submit = dialog.querySelector('.modal-submit');
    if (submit) {
      submit.disabled = true;
      submit.classList.add('is-sending');
      submit.querySelector('.submit-label').textContent = 'Sending…';
    }
  });
  document.body.addEventListener('htmx:afterRequest', () => {
    const form = dialog.querySelector('#contact-form');
    if (form) {
      delete form.dataset.submitting;
      form.removeAttribute('aria-busy');
    }
    const submit = dialog.querySelector('.modal-submit');
    if (submit) {
      submit.disabled = false;
      submit.classList.remove('is-sending');
      submit.querySelector('.submit-label').textContent = 'Send message';
    }
  });
  function showRequestError(event) {
    if (event.detail.elt?.id !== 'contact-form') return;
    const alert = document.createElement('p');
    alert.className = 'form-alert'; alert.setAttribute('role', 'alert');
    alert.textContent = 'Unable to submit right now. Please email hi@bravetech.rw.';
    dialog.querySelector('#contact-form')?.prepend(alert);
  }
  document.body.addEventListener('htmx:responseError', showRequestError);
  document.body.addEventListener('htmx:sendError', showRequestError);
})();
