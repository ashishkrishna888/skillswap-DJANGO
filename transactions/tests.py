from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from listings.models import ServiceListing
from .models import CreditTransaction, SwapRequest

User = get_user_model()


class EscrowAndTransactionUnitTests(TestCase):
    def setUp(self):
        self.client = Client()
        # Alice (Requester) has default 3 credits
        self.alice = User.objects.create_user(
            username='alice_requester',
            email='alice@example.com',
            password='Password123!',
            time_credits=3
        )
        # Bob (Provider) has default 3 credits
        self.bob = User.objects.create_user(
            username='bob_provider',
            email='bob@example.com',
            password='Password123!',
            time_credits=3
        )
        # Charlie (Low balance user) has only 1 credit
        self.charlie = User.objects.create_user(
            username='charlie_broke',
            email='charlie@example.com',
            password='Password123!',
            time_credits=1
        )

        self.listing = ServiceListing.objects.create(
            user=self.bob,
            title='Django Masterclass',
            description='Advanced Django and database transactions.',
            listing_type='OFFER',
            category='Tech & Coding',
            estimated_hours=2,
            is_active=True
        )

    def test_insufficient_credits_blocks_request_and_acceptance(self):
        """
        Verify that a user cannot request more credits than they possess,
        and provider acceptance is blocked if requester balance drops.
        """
        # Charlie has 1 credit, tries to request 2 hours
        self.client.login(username='charlie_broke', password='Password123!')
        create_url = reverse('transactions:create_swap', kwargs={'listing_pk': self.listing.pk})
        response = self.client.post(create_url, {
            'hours': 2,
            'message': 'I would love to learn, but only have 1 credit!'
        })
        # Should not redirect (status 200 re-rendering form with validation error)
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'],
            'hours',
            "You only have 1 Time Credits available, but 2 are required for this swap."
        )
        self.assertEqual(SwapRequest.objects.count(), 0)

        # Now test model-level acceptance check: if requester credits drop before accept
        swap = SwapRequest.objects.create(
            listing=self.listing,
            requester=self.alice,
            provider=self.bob,
            hours=3,
            message='Take all my credits'
        )
        # Alice spends credits elsewhere so she now has only 1 credit
        self.alice.time_credits = 1
        self.alice.save()

        # Bob tries to accept -> must raise ValidationError
        with self.assertRaises(ValidationError) as context:
            swap.accept(self.bob)
        self.assertIn("insufficient Time Credits", str(context.exception))

        # Ensure swap status is still PENDING and credits untouched
        swap.refresh_from_db()
        self.assertEqual(swap.status, SwapRequest.STATUS_PENDING)
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.time_credits, 1)

    def test_escrow_hold_on_accept(self):
        """
        Verify that when the provider clicks 'Accept', hours are deducted
        immediately from the requester and held in escrow, with status set to ACCEPTED.
        """
        swap = SwapRequest.objects.create(
            listing=self.listing,
            requester=self.alice,
            provider=self.bob,
            hours=2,
            message='Please teach me Django ORM'
        )
        self.assertEqual(swap.status, SwapRequest.STATUS_PENDING)
        self.assertEqual(self.alice.time_credits, 3)
        self.assertEqual(self.bob.time_credits, 3)

        # Provider accepts
        swap.accept(self.bob)

        # Refresh from database
        swap.refresh_from_db()
        self.alice.refresh_from_db()
        self.bob.refresh_from_db()

        # Status must be ACCEPTED
        self.assertEqual(swap.status, SwapRequest.STATUS_ACCEPTED)
        # Alice's 2 credits were deducted into escrow (3 - 2 = 1)
        self.assertEqual(self.alice.time_credits, 1)
        # Bob has NOT received them yet (still 3)
        self.assertEqual(self.bob.time_credits, 3)
        # No CreditTransaction ledger entry created yet
        self.assertEqual(CreditTransaction.objects.count(), 0)

    def test_final_transfer_on_dual_completion(self):
        """
        Verify that escrowed hours are transferred to the provider's balance
        and a CreditTransaction record is created ONLY when BOTH parties confirm.
        """
        swap = SwapRequest.objects.create(
            listing=self.listing,
            requester=self.alice,
            provider=self.bob,
            hours=2,
            message='Ready to swap'
        )
        # Bob accepts -> Alice credits deducted (3 -> 1)
        swap.accept(self.bob)

        # 1. Only Alice (Requester) marks completed
        swap.mark_completed(self.alice)
        swap.refresh_from_db()
        self.alice.refresh_from_db()
        self.bob.refresh_from_db()

        self.assertTrue(swap.requester_confirmed)
        self.assertFalse(swap.provider_confirmed)
        self.assertEqual(swap.status, SwapRequest.STATUS_ACCEPTED)
        # Bob still hasn't received credits
        self.assertEqual(self.bob.time_credits, 3)
        self.assertEqual(CreditTransaction.objects.count(), 0)

        # 2. Bob (Provider) marks completed
        swap.mark_completed(self.bob)
        swap.refresh_from_db()
        self.alice.refresh_from_db()
        self.bob.refresh_from_db()

        self.assertTrue(swap.provider_confirmed)
        self.assertEqual(swap.status, SwapRequest.STATUS_COMPLETED)

        # Bob's balance now increases by 2 (3 + 2 = 5)
        self.assertEqual(self.bob.time_credits, 5)
        # Alice's balance remains 1
        self.assertEqual(self.alice.time_credits, 1)

        # CreditTransaction double-entry ledger created
        self.assertEqual(CreditTransaction.objects.count(), 1)
        tx = CreditTransaction.objects.first()
        self.assertEqual(tx.sender, self.alice)
        self.assertEqual(tx.receiver, self.bob)
        self.assertEqual(tx.amount, 2)
        self.assertEqual(tx.swap_request, swap)

    def test_refund_escrow_on_decline(self):
        """
        Verify that declining an accepted swap refunds the escrowed credits
        back to the requester.
        """
        swap = SwapRequest.objects.create(
            listing=self.listing,
            requester=self.alice,
            provider=self.bob,
            hours=2,
            message='Will be cancelled'
        )
        # Bob accepts (Alice 3 -> 1)
        swap.accept(self.bob)
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.time_credits, 1)

        # Bob declines/cancels the accepted swap
        swap.decline(self.bob)
        swap.refresh_from_db()
        self.alice.refresh_from_db()
        self.bob.refresh_from_db()

        self.assertEqual(swap.status, SwapRequest.STATUS_DECLINED)
        # Alice gets her 2 escrowed credits back (1 + 2 = 3)
        self.assertEqual(self.alice.time_credits, 3)
        self.assertEqual(self.bob.time_credits, 3)

    def test_flag_dispute_locks_escrow(self):
        """
        Verify that flagging a dispute transitions the swap to DISPUTED status
        and leaves credits locked in escrow.
        """
        swap = SwapRequest.objects.create(
            listing=self.listing,
            requester=self.alice,
            provider=self.bob,
            hours=2,
            message='Disputed service'
        )
        swap.accept(self.bob)
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.time_credits, 1)

        # Alice flags dispute
        swap.flag_dispute(self.alice)
        swap.refresh_from_db()

        self.assertEqual(swap.status, SwapRequest.STATUS_DISPUTED)
        self.alice.refresh_from_db()
        self.bob.refresh_from_db()
        # Escrow remains held
        self.assertEqual(self.alice.time_credits, 1)
        self.assertEqual(self.bob.time_credits, 3)

    def test_my_swaps_dashboard_view_and_post_actions(self):
        """
        Verify My Swaps view displays incoming/outgoing swaps and HTTP POST actions work.
        """
        # Create swap request via view
        self.client.login(username='alice_requester', password='Password123!')
        create_url = reverse('transactions:create_swap', kwargs={'listing_pk': self.listing.pk})
        res = self.client.post(create_url, {
            'hours': 2,
            'message': 'HTTP test swap'
        })
        self.assertEqual(res.status_code, 302)
        swap = SwapRequest.objects.get(listing=self.listing)

        # Bob logs in and checks dashboard
        self.client.login(username='bob_provider', password='Password123!')
        dash_res = self.client.get(reverse('transactions:my_swaps'))
        self.assertEqual(dash_res.status_code, 200)
        self.assertContains(dash_res, 'Swap #')
        self.assertContains(dash_res, 'alice_requester')

        # Bob accepts via POST
        accept_url = reverse('transactions:accept_swap', kwargs={'pk': swap.pk})
        post_accept = self.client.post(accept_url)
        self.assertEqual(post_accept.status_code, 302)

        swap.refresh_from_db()
        self.assertEqual(swap.status, SwapRequest.STATUS_ACCEPTED)


class ReviewAndRecommendationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.alice = User.objects.create_user(
            username='alice_student',
            email='alice@example.com',
            password='Password123!',
            time_credits=3,
            skills_wanted='Spanish, Guitar',
            skills_offered='Python, Django'
        )
        self.bob = User.objects.create_user(
            username='bob_tutor',
            email='bob@example.com',
            password='Password123!',
            time_credits=3,
            skills_wanted='Python',
            skills_offered='Spanish Conversation'
        )

        self.listing_offer = ServiceListing.objects.create(
            user=self.bob,
            title='Conversational Spanish Basics',
            description='Learn spoken Spanish with a native tutor.',
            listing_type='OFFER',
            category='Academics',
            estimated_hours=1,
            is_active=True
        )

        self.listing_request = ServiceListing.objects.create(
            user=self.bob,
            title='Looking for Django ORM Mentor',
            description='Need help optimizing complex Django queries.',
            listing_type='REQUEST',
            category='Tech & Coding',
            estimated_hours=1,
            is_active=True
        )

    def test_review_can_only_be_left_on_completed_swap(self):
        """Verify that reviews are restricted to completed swaps."""
        from .models import Review
        swap = SwapRequest.objects.create(
            listing=self.listing_offer,
            requester=self.alice,
            provider=self.bob,
            hours=1,
            status=SwapRequest.STATUS_ACCEPTED
        )

        # Attempt to create review while still ACCEPTED
        review = Review(
            swap_request=swap,
            reviewer=self.alice,
            reviewee=self.bob,
            rating=5,
            comment='Great session!'
        )
        with self.assertRaises(ValidationError) as ctx:
            review.full_clean()
        self.assertIn("completed swaps", str(ctx.exception))

    def test_review_creation_and_user_average_rating(self):
        """
        Verify review creation on a completed swap, OneToOne constraint,
        and user average rating calculation.
        """
        from .models import Review
        swap = SwapRequest.objects.create(
            listing=self.listing_offer,
            requester=self.alice,
            provider=self.bob,
            hours=1,
            status=SwapRequest.STATUS_COMPLETED,
            requester_confirmed=True,
            provider_confirmed=True
        )

        # Alice reviews Bob via HTTP view
        self.client.login(username='alice_student', password='Password123!')
        review_url = reverse('transactions:leave_review', kwargs={'swap_pk': swap.pk})
        response = self.client.post(review_url, {
            'rating': 5,
            'comment': 'Fantastic Spanish teacher, very patient and helpful!'
        })
        self.assertEqual(response.status_code, 302)

        # Verify Review record exists
        self.assertTrue(Review.objects.filter(swap_request=swap).exists())
        review = Review.objects.get(swap_request=swap)
        self.assertEqual(review.reviewer, self.alice)
        self.assertEqual(review.reviewee, self.bob)
        self.assertEqual(review.rating, 5)

        # Verify Bob's average rating
        self.assertEqual(self.bob.average_rating, 5.0)
        self.assertEqual(self.bob.total_reviews_count, 1)

        # Second review on same swap must fail (OneToOne)
        review2 = Review(
            swap_request=swap,
            reviewer=self.bob,
            reviewee=self.alice,
            rating=4,
            comment='Good student.'
        )
        with self.assertRaises(Exception):
            review2.save()

    def test_automated_skill_matching(self):
        """
        Verify that get_recommended_matches matches:
        1. user.skills_wanted ('Spanish, Guitar') -> Bob's OFFER 'Conversational Spanish Basics'
        2. user.skills_offered ('Python, Django') -> Bob's REQUEST 'Looking for Django ORM Mentor'
        3. Excludes user's own listings.
        """
        from listings.services import get_recommended_matches

        matches = get_recommended_matches(self.alice)

        self.assertTrue(matches['has_matches'])
        self.assertIn(self.listing_offer, matches['offers_for_you'])
        self.assertIn(self.listing_request, matches['requests_you_can_fulfill'])

        # Alice's own listing should not match herself
        own_listing = ServiceListing.objects.create(
            user=self.alice,
            title='Learn Guitar from Alice',
            description='Beginner chords.',
            listing_type='OFFER',
            category='Music & Arts',
            estimated_hours=1,
            is_active=True
        )
        matches_after = get_recommended_matches(self.alice)
        self.assertNotIn(own_listing, matches_after['offers_for_you'])

