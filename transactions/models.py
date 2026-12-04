from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models, transaction
from django.db.models import F


class SwapRequest(models.Model):
    STATUS_PENDING = 'PENDING'
    STATUS_ACCEPTED = 'ACCEPTED'
    STATUS_COMPLETED = 'COMPLETED'
    STATUS_DECLINED = 'DECLINED'
    STATUS_DISPUTED = 'DISPUTED'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_ACCEPTED, 'Accepted (In Escrow)'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_DECLINED, 'Declined'),
        (STATUS_DISPUTED, 'Disputed'),
    ]

    listing = models.ForeignKey(
        'listings.ServiceListing',
        on_delete=models.CASCADE,
        related_name='swap_requests'
    )
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_swaps'
    )
    provider = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_swaps'
    )
    hours = models.PositiveIntegerField(
        default=1,
        help_text="Number of time credits (hours) to exchange."
    )
    message = models.TextField(
        help_text="Proposal details, meeting preferences, and scheduling."
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING
    )
    requester_confirmed = models.BooleanField(default=False)
    provider_confirmed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Swap #{self.pk}: {self.requester.username} -> {self.provider.username} ({self.hours} hrs - {self.status})"

    def clean(self):
        super().clean()
        if self.requester_id and self.provider_id and self.requester_id == self.provider_id:
            raise ValidationError("You cannot request a swap with yourself.")

    @transaction.atomic
    def accept(self, user):
        """
        Provider accepts the swap request.
        Deducts credits from requester immediately into escrow.
        """
        if user != self.provider:
            raise ValidationError("Only the assigned provider can accept this swap request.")
        if self.status != self.STATUS_PENDING:
            raise ValidationError(f"Cannot accept swap request with status '{self.status}'.")

        # Lock requester record to avoid race conditions
        from users.models import CustomUser
        requester = CustomUser.objects.select_for_update().get(pk=self.requester_id)

        if requester.time_credits < self.hours:
            raise ValidationError(
                f"Requester '{requester.username}' has insufficient Time Credits ({requester.time_credits} available, {self.hours} required)."
            )

        # Atomic deduction holding credits in escrow
        CustomUser.objects.filter(pk=requester.pk).update(
            time_credits=F('time_credits') - self.hours
        )

        self.status = self.STATUS_ACCEPTED
        self.save(update_fields=['status', 'updated_at'])

    @transaction.atomic
    def mark_completed(self, user):
        """
        Requester or provider confirms completion.
        When BOTH confirm: transfer escrowed credits to provider and create CreditTransaction.
        """
        if self.status != self.STATUS_ACCEPTED:
            raise ValidationError("Swap must be in ACCEPTED status to mark as completed.")

        if user == self.requester:
            self.requester_confirmed = True
        elif user == self.provider:
            self.provider_confirmed = True
        else:
            raise ValidationError("Only participants can mark this swap as completed.")

        # Check if both have confirmed
        if self.requester_confirmed and self.provider_confirmed:
            from users.models import CustomUser
            # Transfer escrowed credits to provider
            CustomUser.objects.filter(pk=self.provider_id).update(
                time_credits=F('time_credits') + self.hours
            )

            self.status = self.STATUS_COMPLETED

            # Record in double-entry ledger
            CreditTransaction.objects.create(
                sender=self.requester,
                receiver=self.provider,
                amount=self.hours,
                swap_request=self
            )

        self.save()

    @transaction.atomic
    def decline(self, user):
        """
        Decline a pending request, or cancel an accepted swap.
        If accepted, refunds escrowed credits back to the requester.
        """
        if user != self.provider and user != self.requester:
            raise ValidationError("Only participants can decline or cancel this swap.")

        if self.status not in [self.STATUS_PENDING, self.STATUS_ACCEPTED]:
            raise ValidationError(f"Cannot decline swap in '{self.status}' status.")

        # If already accepted, credits are in escrow -> refund requester
        if self.status == self.STATUS_ACCEPTED:
            from users.models import CustomUser
            CustomUser.objects.filter(pk=self.requester_id).update(
                time_credits=F('time_credits') + self.hours
            )

        self.status = self.STATUS_DECLINED
        self.save(update_fields=['status', 'updated_at'])

    @transaction.atomic
    def flag_dispute(self, user):
        """
        Flag a dispute if expectations were not met.
        Locks escrow credits until community/admin resolution.
        """
        if user != self.provider and user != self.requester:
            raise ValidationError("Only participants can flag a dispute.")

        if self.status != self.STATUS_ACCEPTED:
            raise ValidationError("Disputes can only be raised on accepted swaps.")

        self.status = self.STATUS_DISPUTED
        self.save(update_fields=['status', 'updated_at'])


class CreditTransaction(models.Model):
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='credits_sent'
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='credits_received'
    )
    amount = models.PositiveIntegerField(
        help_text="Time Credits transferred (1 Credit = 1 Hour)."
    )
    swap_request = models.ForeignKey(
        SwapRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='credit_transactions'
    )
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"[{self.timestamp.strftime('%Y-%m-%d %H:%M')}] {self.sender.username} sent {self.amount} credits to {self.receiver.username}"


class Review(models.Model):
    RATING_CHOICES = [(i, f"{i} Star{'s' if i > 1 else ''}") for i in range(1, 6)]

    swap_request = models.OneToOneField(
        SwapRequest,
        on_delete=models.CASCADE,
        related_name='review'
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reviews_given'
    )
    reviewee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reviews_received'
    )
    rating = models.PositiveSmallIntegerField(
        choices=RATING_CHOICES,
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Rating from 1 to 5."
    )
    comment = models.TextField(
        help_text="Detailed feedback about the exchange experience."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Review #{self.pk}: {self.reviewer.username} -> {self.reviewee.username} ({self.rating}/5)"

    def clean(self):
        super().clean()
        if hasattr(self, 'swap_request') and self.swap_request:
            if self.swap_request.status != SwapRequest.STATUS_COMPLETED:
                raise ValidationError("Reviews can only be submitted for completed swaps.")
            participants = [self.swap_request.requester_id, self.swap_request.provider_id]
            if self.reviewer_id and self.reviewer_id not in participants:
                raise ValidationError("Reviewer must be a participant in this swap.")
            if self.reviewee_id and self.reviewee_id not in participants:
                raise ValidationError("Reviewee must be a participant in this swap.")
        if self.reviewer_id and self.reviewee_id and self.reviewer_id == self.reviewee_id:
            raise ValidationError("You cannot review yourself.")
