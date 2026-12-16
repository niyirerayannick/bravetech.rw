import time
import hashlib
import json
import urllib.parse
import urllib.request
from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.http import FileResponse, Http404
from pathlib import Path
from .models import WebsiteSettings
from django.shortcuts import render, redirect
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.cache import never_cache
from .forms import InquiryForm, ContactForm
from .contact_mail import send_inquiry_email

def context(form=None):
    return {'form':form if form is not None else InquiryForm(),'address':settings.COMPANY_ADDRESS}

@require_GET
def home(request):
    return render(request,'website/home.html',context())

@require_POST
def inquire(request):
    form = InquiryForm(request.POST)
    if form.is_valid():
        if time.time() - request.session.get('last_inquiry',0) < 30:
            form.add_error(None,'Please wait a moment before submitting another inquiry.')
        else:
            form.save()
            request.session['last_inquiry'] = time.time()
            if request.headers.get('HX-Request') == 'true':
                return render(request,'website/inquiry_success.html')
            return redirect('thanks')
    if request.headers.get('HX-Request') == 'true':
        return render(request,'website/inquiry_form.html',context(form))
    return render(request,'website/home.html',context(form))

@require_GET
def thanks(request):
    return render(request,'website/home.html',{**context(),'submitted':True})

@require_GET
def health(request):
    return HttpResponse('ok',content_type='text/plain')

@require_GET
def brand_media(request, kind):
    site = WebsiteSettings.current()
    field = site.company_logo if kind == 'logo' else site.favicon if kind == 'favicon' else None
    if not field:
        raise Http404
    content_types = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.ico': 'image/x-icon'}
    suffix = Path(field.name).suffix.lower()
    if suffix not in content_types:
        raise Http404
    try:
        response = FileResponse(field.open('rb'), content_type=content_types[suffix])
    except FileNotFoundError:
        raise Http404
    response['Cache-Control'] = 'public, max-age=300'
    return response


@require_GET
@never_cache
def contact_modal(request):
    return render(request, 'website/contact_modal_form.html', {'form': ContactForm(), 'turnstile_site_key': settings.TURNSTILE_SITE_KEY})


def _turnstile_valid(request):
    if not settings.TURNSTILE_SITE_KEY and not settings.TURNSTILE_SECRET_KEY:
        return True
    if not settings.TURNSTILE_SITE_KEY or not settings.TURNSTILE_SECRET_KEY:
        return False
    token = request.POST.get('cf-turnstile-response', '')
    if not token:
        return False
    data = urllib.parse.urlencode({'secret': settings.TURNSTILE_SECRET_KEY, 'response': token, 'remoteip': request.META.get('REMOTE_ADDR', '')}).encode()
    try:
        with urllib.request.urlopen('https://challenges.cloudflare.com/turnstile/v0/siteverify', data=data, timeout=5) as response:
            return json.load(response).get('success') is True
    except Exception:
        return False


@require_POST
@never_cache
def contact_submit(request):
    form = ContactForm(request.POST)
    context = {'form': form, 'turnstile_site_key': settings.TURNSTILE_SITE_KEY}
    if not form.is_valid():
        return render(request, 'website/contact_modal_form.html', context)
    if not _turnstile_valid(request):
        form.add_error(None, 'Please complete the security check and try again.')
        return render(request, 'website/contact_modal_form.html', context)

    identity = f"{request.META.get('REMOTE_ADDR', '')}|{form.cleaned_data['email'].lower()}".encode()
    rate_key = 'contact-rate-' + hashlib.sha256(identity).hexdigest()
    if cache.get(rate_key, 0) >= settings.CONTACT_RATE_LIMIT_COUNT:
        form.add_error(None, 'Too many messages have been submitted. Please try again later.')
        return render(request, 'website/contact_modal_form.html', context)
    fingerprint = identity + f"|{form.cleaned_data['subject']}|{form.cleaned_data['message']}".encode()
    duplicate_key = 'contact-duplicate-' + hashlib.sha256(fingerprint).hexdigest()
    if not cache.add(duplicate_key, True, timeout=120):
        form.add_error(None, 'This message was already submitted. Please wait before trying again.')
        return render(request, 'website/contact_modal_form.html', context)
    cache.set(rate_key, cache.get(rate_key, 0) + 1, timeout=settings.CONTACT_RATE_LIMIT_SECONDS)
    inquiry = form.save()
    if send_inquiry_email(inquiry):
        return render(request, 'website/contact_modal_success.html', {'inquiry': inquiry})
    return render(request, 'website/contact_modal_failed.html', {'inquiry': inquiry})
