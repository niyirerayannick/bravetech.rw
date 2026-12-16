// Keep fragment submissions accessible and prevent double-clicks during the request.
document.addEventListener('htmx:beforeRequest', e => {const form=e.target.closest?.('form'); if(form?.id==='inquiry-form'){const button=form.querySelector('button[type=submit]');if(button)button.disabled=true;}});
document.addEventListener('htmx:afterRequest', e => {const button=document.querySelector('#inquiry-form button[type=submit]');if(button)button.disabled=false;});
document.addEventListener('htmx:afterSwap', e => {if(e.target.id==='inquiry-panel'){const status=e.target.querySelector('[role=status]');if(status){status.tabIndex=-1;status.focus();}}});
document.addEventListener('htmx:responseError', e => {if(e.target.id==='inquiry-form') alert('Unable to submit right now. Please email hi@bravetech.rw.');});
