"""
MockTools — Account Views
Django 6 with django-mongodb-backend.
Uses django.contrib.auth natively: authenticate(), login(), logout().
"""
import re

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.conf import settings
from django_ratelimit.decorators import ratelimit

from .models import User, AuditLog
from .emails import send_password_reset_email


def _validate_password(pw: str) -> list:
    errors = []
    if len(pw) < 10:
        errors.append("Password must be at least 10 characters.")
    if not re.search(r'[A-Z]', pw):
        errors.append("Password must contain an uppercase letter.")
    if not re.search(r'[a-z]', pw):
        errors.append("Password must contain a lowercase letter.")
    if not re.search(r'\d', pw):
        errors.append("Password must contain a number.")
    if not re.search(r'[!@#$%^&*(),.?\":{}|<>]', pw):
        errors.append("Password must contain a special character.")
    return errors


# ── Register ──────────────────────────────────────────────────────────────────

@ratelimit(key='ip', rate='5/m', method='POST', block=True)
@csrf_protect
@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect('/dashboard/')

    if request.method == 'GET':
        return render(request, 'accounts/register.html')

    data       = request.POST
    errors     = {}
    username   = data.get('username', '').strip()
    email      = data.get('email', '').strip().lower()
    first_name = data.get('first_name', '').strip()
    last_name  = data.get('last_name', '').strip()
    password   = data.get('password', '')
    confirm    = data.get('confirm_password', '')

    if not username or len(username) < 3:
        errors['username'] = 'Username must be at least 3 characters.'
    elif not re.match(r'^[a-zA-Z0-9_]+$', username):
        errors['username'] = 'Username may only contain letters, numbers, underscores.'
    elif User.objects.filter(username__iexact=username).exists():
        errors['username'] = 'Username already taken.'

    if not email:
        errors['email'] = 'Email is required.'
    elif User.objects.filter(email=email).exists():
        errors['email'] = 'An account with this email already exists.'

    pw_errors = _validate_password(password)
    if pw_errors:
        errors['password'] = pw_errors[0]
    elif password != confirm:
        errors['confirm_password'] = 'Passwords do not match.'

    if errors:
        return render(request, 'accounts/register.html', {
            'errors': errors, 'form': data
        })

    user = User(
        username=username,
        email=email,
        first_name=first_name,
        last_name=last_name,
    )
    user.set_password(password)
    user.save()

    return render(request, 'accounts/register_success.html', {'user': user})


# ── Login ─────────────────────────────────────────────────────────────────────

@ratelimit(key='ip', rate='10/m', method='POST', block=True)
@csrf_protect
@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect('/dashboard/')

    if request.method == 'GET':
        return render(request, 'accounts/login.html', {
            'next': request.GET.get('next', '/dashboard/')
        })

    identifier = request.POST.get('identifier', '').strip().lower()
    password   = request.POST.get('password', '')
    next_url   = request.POST.get('next', '/dashboard/')

    # Prevent open-redirect: only allow relative (same-origin) URLs
    if not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = '/dashboard/'

    # Support login via email or username
    try:
        user_obj = (
            User.objects.get(email=identifier)
            if '@' in identifier
            else User.objects.get(username__iexact=identifier)
        )
        username = user_obj.username
    except User.DoesNotExist:
        username = identifier

    user = authenticate(request, username=username, password=password)

    if user is None:
        return render(request, 'accounts/login.html', {
            'error': 'Invalid credentials. Please try again.',
            'next': next_url,
        })

    if not user.is_active:
        return render(request, 'accounts/login.html', {
            'error': 'Your account has been deactivated.',
            'next': next_url,
        })

    login(request, user)
    from django.utils import timezone as _tz
    user.last_login_at = _tz.now()
    user.save(update_fields=['last_login_at'])
    return redirect(next_url)


# ── Logout ────────────────────────────────────────────────────────────────────

@login_required
@require_http_methods(["POST"])
def logout_view(request):
    logout(request)
    return redirect('/accounts/login/')



# ── Password Reset — Request ──────────────────────────────────────────────────

@ratelimit(key='ip', rate='5/m', method='POST', block=True)
@csrf_protect
@require_http_methods(["GET", "POST"])
def password_reset_request(request):
    if request.method == 'GET':
        return render(request, 'accounts/password_reset_request.html')

    email = request.POST.get('email', '').strip().lower()
    try:
        user = User.objects.get(email=email)
        raw_token = user.generate_reset_token()
        reset_url = f"{settings.SITE_URL}/accounts/password-reset/{raw_token}/"
        try:
            send_password_reset_email(user, reset_url)
        except Exception:
            pass
    except User.DoesNotExist:
        pass  # Anti-enumeration: always show success

    return render(request, 'accounts/password_reset_sent.html')


# ── Password Reset — Confirm ──────────────────────────────────────────────────

@csrf_protect
@require_http_methods(["GET", "POST"])
def password_reset_confirm(request, token):
    import hashlib
    hashed = hashlib.sha256(token.encode()).hexdigest()
    try:
        user = User.objects.get(reset_token=hashed)
    except User.DoesNotExist:
        return render(request, 'accounts/password_reset_invalid.html')

    if not user.verify_reset_token(token):
        return render(request, 'accounts/password_reset_invalid.html')

    if request.method == 'GET':
        return render(request, 'accounts/password_reset_confirm.html',
                      {'token': token})

    password = request.POST.get('password', '')
    confirm  = request.POST.get('confirm_password', '')
    errors   = _validate_password(password)

    if errors:
        return render(request, 'accounts/password_reset_confirm.html',
                      {'token': token, 'error': errors[0]})
    if password != confirm:
        return render(request, 'accounts/password_reset_confirm.html',
                      {'token': token, 'error': 'Passwords do not match.'})

    user.set_password(password)
    user.clear_reset_token()
    user.save()
    return redirect('/accounts/login/?reset=1')


# ── Profile ───────────────────────────────────────────────────────────────────

@login_required
@csrf_protect
@require_http_methods(["GET", "POST"])
def profile(request):
    user = request.user
    success = None

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'profile':
            user.first_name = request.POST.get('first_name', '').strip()[:64]
            user.last_name  = request.POST.get('last_name', '').strip()[:64]
            user.save(update_fields=['first_name', 'last_name'])
            success = 'profile'

    logs = AuditLog.objects.filter(user=user).order_by('-timestamp')[:200]
    return render(request, 'accounts/profile.html', {'success': success, 'logs': logs})


# ── Set Theme (AJAX) ──────────────────────────────────────────────────────────

@csrf_protect
@login_required
@require_http_methods(["POST"])
def set_theme(request):
    from django.http import JsonResponse
    theme = request.POST.get('theme', '').strip()
    valid = {'ember','midnight','terminal','arctic','rose','dracula','abyss','sage','sunset','cyberpunk'}
    if theme not in valid:
        return JsonResponse({'success': False, 'error': 'Invalid theme.'}, status=400)
    request.user.theme = theme
    request.user.save(update_fields=['theme'])
    return JsonResponse({'success': True})


# ── User search ───────────────────────────────────────────────────────────────

@login_required
def user_search(request):
    """Return up to 10 usernames matching the query prefix (excludes the requester)."""
    from django.http import JsonResponse
    q = request.GET.get('q', '').strip()
    if len(q) < 2:
        return JsonResponse({'users': []})
    # Case-insensitive prefix match
    matches = (
        User.objects
        .filter(username__istartswith=q, is_active=True)
        .exclude(pk=request.user.pk)
        .values('username')
        [:10]
    )
    return JsonResponse({'users': [m['username'] for m in matches]})
