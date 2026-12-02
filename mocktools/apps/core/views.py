from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from apps.tools.registry import get_tools_for_user


def index(request):
    if request.user.is_authenticated:
        return redirect('/dashboard/')
    return redirect('/accounts/login/')


@login_required
def dashboard(request):
    tools = get_tools_for_user(request.user)
    request._user_tools_cache = tools
    favorites  = set(request.user.favorite_tools or [])
    categories = sorted({t['category'] for t in tools})
    return render(request, 'core/dashboard.html', {
        'tools':      tools,
        'favorites':  favorites,
        'categories': categories,
    })
