import operator
from functools import reduce
from django.db.models import Q
from .models import ServiceListing


def get_recommended_matches(user):
    """
    Finds active skill listings matching the user's profile:
    1. 'offers_for_you': Active 'OFFER' listings from other users that match skills
       the user wants (user.skills_wanted).
    2. 'requests_you_can_fulfill': Active 'REQUEST' listings from other users that match
       skills the user offers (user.skills_offered).
    """
    if not user or not user.is_authenticated:
        return {
            'offers_for_you': ServiceListing.objects.none(),
            'requests_you_can_fulfill': ServiceListing.objects.none(),
            'has_matches': False,
            'wanted_skills': [],
            'offered_skills': [],
        }

    wanted_skills = [
        s.strip() for s in (user.skills_wanted or '').split(',') if s.strip()
    ]
    offered_skills = [
        s.strip() for s in (user.skills_offered or '').split(',') if s.strip()
    ]

    offers_for_you = ServiceListing.objects.none()
    if wanted_skills:
        wanted_queries = [
            Q(title__icontains=skill) | Q(description__icontains=skill) | Q(category__icontains=skill)
            for skill in wanted_skills
        ]
        q_wanted = reduce(operator.or_, wanted_queries)
        offers_for_you = (
            ServiceListing.objects.filter(
                is_active=True,
                listing_type=ServiceListing.TYPE_OFFER
            )
            .exclude(user=user)
            .filter(q_wanted)
            .select_related('user')
            .distinct()[:6]
        )

    requests_you_can_fulfill = ServiceListing.objects.none()
    if offered_skills:
        offered_queries = [
            Q(title__icontains=skill) | Q(description__icontains=skill) | Q(category__icontains=skill)
            for skill in offered_skills
        ]
        q_offered = reduce(operator.or_, offered_queries)
        requests_you_can_fulfill = (
            ServiceListing.objects.filter(
                is_active=True,
                listing_type=ServiceListing.TYPE_REQUEST
            )
            .exclude(user=user)
            .filter(q_offered)
            .select_related('user')
            .distinct()[:6]
        )

    has_matches = offers_for_you.exists() or requests_you_can_fulfill.exists()

    return {
        'offers_for_you': offers_for_you,
        'requests_you_can_fulfill': requests_you_can_fulfill,
        'has_matches': has_matches,
        'wanted_skills': wanted_skills,
        'offered_skills': offered_skills,
    }
