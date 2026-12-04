from django.shortcuts import render
from listings.services import get_recommended_matches


def home(request):
    matches = None
    if request.user.is_authenticated:
        matches = get_recommended_matches(request.user)
    return render(request, 'core/index.html', {'matches': matches})
