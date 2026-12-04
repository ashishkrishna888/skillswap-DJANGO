from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import TemplateView

from listings.models import ServiceListing
from listings.services import get_recommended_matches
from .forms import SwapRequestForm, ReviewForm
from .models import CreditTransaction, SwapRequest, Review


class MySwapsView(LoginRequiredMixin, TemplateView):
    template_name = 'transactions/my_swaps.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        context['incoming_swaps'] = (
            user.received_swaps.all()
            .select_related('listing', 'requester')
        )
        context['outgoing_swaps'] = (
            user.sent_swaps.all()
            .select_related('listing', 'provider')
        )
        context['transactions'] = (
            CreditTransaction.objects.filter(Q(sender=user) | Q(receiver=user))
            .select_related('sender', 'receiver', 'swap_request__listing')
        )

        # Counters for UI badges
        context['pending_incoming_count'] = context['incoming_swaps'].filter(
            status=SwapRequest.STATUS_PENDING
        ).count()
        context['active_swaps_count'] = (
            context['incoming_swaps'].filter(status=SwapRequest.STATUS_ACCEPTED).count()
            + context['outgoing_swaps'].filter(status=SwapRequest.STATUS_ACCEPTED).count()
        )
        # Escrow & Completed counters
        context['escrow_credits'] = sum(
            s.hours for s in context['outgoing_swaps'].filter(status=SwapRequest.STATUS_ACCEPTED)
        )
        context['completed_swaps_count'] = (
            context['incoming_swaps'].filter(status=SwapRequest.STATUS_COMPLETED).count()
            + context['outgoing_swaps'].filter(status=SwapRequest.STATUS_COMPLETED).count()
        )
        context['matches'] = get_recommended_matches(user)

        return context


@login_required
def create_swap_request(request, listing_pk):
    listing = get_object_or_404(ServiceListing, pk=listing_pk, is_active=True)

    if listing.user == request.user:
        messages.warning(request, "You cannot initiate a swap request on your own listing.")
        return redirect('listings:detail', pk=listing.pk)

    if request.user.time_credits < 1:
        messages.error(
            request,
            "You have 0 Time Credits available. You need at least 1 credit to request a swap. "
            "Try offering help on other listings to earn more credits!"
        )
        return redirect('listings:detail', pk=listing.pk)

    if request.method == 'POST':
        form = SwapRequestForm(request.POST, requester=request.user, listing=listing)
        if form.is_valid():
            swap = form.save(commit=False)
            swap.listing = listing
            swap.requester = request.user
            swap.provider = listing.user
            swap.save()
            messages.success(
                request,
                f"Swap request sent to {listing.user.username}! "
                f"{swap.hours} credit(s) will be placed in escrow once accepted."
            )
            return redirect('transactions:my_swaps')
    else:
        form = SwapRequestForm(
            initial={'hours': listing.estimated_hours},
            requester=request.user,
            listing=listing
        )

    return render(
        request,
        'transactions/swap_request_form.html',
        {'form': form, 'listing': listing}
    )


@login_required
def accept_swap(request, pk):
    if request.method != 'POST':
        return redirect('transactions:my_swaps')

    swap = get_object_or_404(SwapRequest, pk=pk)
    try:
        swap.accept(request.user)
        messages.success(
            request,
            f"You accepted the swap with {swap.requester.username}! "
            f"{swap.hours} Time Credit(s) are now locked in escrow."
        )
    except ValidationError as e:
        messages.error(request, str(e.message if hasattr(e, 'message') else e))

    return redirect('transactions:my_swaps')


@login_required
def decline_swap(request, pk):
    if request.method != 'POST':
        return redirect('transactions:my_swaps')

    swap = get_object_or_404(SwapRequest, pk=pk)
    try:
        was_accepted = (swap.status == SwapRequest.STATUS_ACCEPTED)
        swap.decline(request.user)
        if was_accepted:
            messages.info(request, f"Swap declined/cancelled. {swap.hours} credit(s) refunded to {swap.requester.username}.")
        else:
            messages.info(request, f"Swap request from {swap.requester.username} was declined.")
    except ValidationError as e:
        messages.error(request, str(e.message if hasattr(e, 'message') else e))

    return redirect('transactions:my_swaps')


@login_required
def complete_swap(request, pk):
    if request.method != 'POST':
        return redirect('transactions:my_swaps')

    swap = get_object_or_404(SwapRequest, pk=pk)
    try:
        swap.mark_completed(request.user)
        if swap.status == SwapRequest.STATUS_COMPLETED:
            messages.success(
                request,
                f"Both participants marked the swap as completed! "
                f"{swap.hours} Time Credit(s) were transferred to {swap.provider.username}."
            )
        else:
            messages.info(
                request,
                "You marked the swap as completed. Awaiting the other participant's confirmation to finalize credit transfer."
            )
    except ValidationError as e:
        messages.error(request, str(e.message if hasattr(e, 'message') else e))

    return redirect('transactions:my_swaps')


@login_required
def dispute_swap(request, pk):
    if request.method != 'POST':
        return redirect('transactions:my_swaps')

    swap = get_object_or_404(SwapRequest, pk=pk)
    try:
        swap.flag_dispute(request.user)
        messages.warning(
            request,
            f"Swap #{swap.pk} has been flagged for dispute. Escrow credits remain locked pending review."
        )
    except ValidationError as e:
        messages.error(request, str(e.message if hasattr(e, 'message') else e))

    return redirect('transactions:my_swaps')


@login_required
def leave_review(request, swap_pk):
    swap = get_object_or_404(SwapRequest, pk=swap_pk)

    if swap.status != SwapRequest.STATUS_COMPLETED:
        messages.error(request, "Reviews can only be submitted after a swap is completed.")
        return redirect('transactions:my_swaps')

    if request.user not in [swap.requester, swap.provider]:
        messages.error(request, "You are not a participant in this swap.")
        return redirect('transactions:my_swaps')

    if hasattr(swap, 'review'):
        messages.info(request, "A review has already been submitted for this swap.")
        return redirect('transactions:my_swaps')

    reviewee = swap.provider if request.user == swap.requester else swap.requester

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.swap_request = swap
            review.reviewer = request.user
            review.reviewee = reviewee
            try:
                review.full_clean()
                review.save()
                messages.success(
                    request,
                    f"Thank you! Your review for {reviewee.username} has been published."
                )
                return redirect('users:profile_detail', username=reviewee.username)
            except ValidationError as e:
                messages.error(request, str(e.message if hasattr(e, 'message') else e))
    else:
        form = ReviewForm()

    return render(
        request,
        'transactions/review_form.html',
        {
            'form': form,
            'swap': swap,
            'reviewee': reviewee,
        }
    )
