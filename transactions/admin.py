from django.contrib import admin
from django.db import transaction
from django.db.models import F
from .models import SwapRequest, CreditTransaction, Review


@admin.register(SwapRequest)
class SwapRequestAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'listing',
        'requester',
        'provider',
        'hours',
        'status',
        'requester_confirmed',
        'provider_confirmed',
        'created_at',
    )
    list_filter = ('status', 'requester_confirmed', 'provider_confirmed', 'created_at')
    search_fields = (
        'listing__title',
        'requester__username',
        'provider__username',
        'message',
    )
    actions = ['resolve_dispute_refund_requester']

    @admin.action(description="Resolve Dispute (Refund Requester)")
    def resolve_dispute_refund_requester(self, request, queryset):
        from users.models import CustomUser
        refunded_count = 0

        for swap in queryset:
            if swap.status in [SwapRequest.STATUS_ACCEPTED, SwapRequest.STATUS_DISPUTED]:
                with transaction.atomic():
                    CustomUser.objects.filter(pk=swap.requester_id).update(
                        time_credits=F('time_credits') + swap.hours
                    )
                    swap.status = SwapRequest.STATUS_DECLINED
                    swap.save(update_fields=['status', 'updated_at'])
                refunded_count += 1
            elif swap.status == SwapRequest.STATUS_PENDING:
                swap.status = SwapRequest.STATUS_DECLINED
                swap.save(update_fields=['status', 'updated_at'])
                refunded_count += 1

        self.message_user(
            request,
            f"Successfully resolved and refunded {refunded_count} swap request(s)."
        )


@admin.register(CreditTransaction)
class CreditTransactionAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'timestamp',
        'sender',
        'receiver',
        'amount',
        'swap_request',
    )
    list_filter = ('timestamp',)
    search_fields = (
        'sender__username',
        'receiver__username',
        'swap_request__listing__title',
    )


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'swap_request',
        'reviewer',
        'reviewee',
        'rating',
        'created_at',
    )
    list_filter = ('rating', 'created_at')
    search_fields = (
        'reviewer__username',
        'reviewee__username',
        'comment',
        'swap_request__listing__title',
    )
