from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from .models import ServiceListing

User = get_user_model()


class ServiceListingEndToEndTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user1 = User.objects.create_user(
            username='sam_teacher',
            email='sam@example.com',
            password='Password123!',
            skills_offered='Python, Django',
            skills_wanted='Guitar'
        )
        self.user2 = User.objects.create_user(
            username='charlie_student',
            email='charlie@example.com',
            password='Password123!',
            skills_offered='Guitar',
            skills_wanted='Python'
        )

    def test_user_creation_default_credits(self):
        """Verify that newly created users receive 3 Time Credits by default."""
        self.assertEqual(self.user1.time_credits, 3)
        self.assertEqual(self.user2.time_credits, 3)

    def test_create_listing_via_post(self):
        """Verify authenticated user can post a new skill listing."""
        self.client.login(username='sam_teacher', password='Password123!')
        create_url = reverse('listings:create')

        response = self.client.post(create_url, {
            'title': 'Learn Python & Django Backend Development',
            'description': 'Comprehensive 1-on-1 tutoring covering models, views, and templates.',
            'listing_type': 'OFFER',
            'category': 'Tech & Coding',
            'estimated_hours': 2,
            'is_active': True,
        })
        self.assertEqual(response.status_code, 302)

        listing = ServiceListing.objects.get(title='Learn Python & Django Backend Development')
        self.assertEqual(listing.user, self.user1)
        self.assertEqual(listing.listing_type, 'OFFER')
        self.assertEqual(listing.category, 'Tech & Coding')
        self.assertEqual(listing.estimated_hours, 2)

    def test_edit_listing_by_owner(self):
        """Verify only the owner can edit their listing."""
        listing = ServiceListing.objects.create(
            user=self.user1,
            title='Intro to Web Dev',
            description='Original description text.',
            listing_type='OFFER',
            category='Tech & Coding',
            estimated_hours=1
        )

        # Owner logs in and edits
        self.client.login(username='sam_teacher', password='Password123!')
        edit_url = reverse('listings:update', kwargs={'pk': listing.pk})
        response = self.client.post(edit_url, {
            'title': 'Intro to Web Dev (Updated & Expanded)',
            'description': 'Updated description covering full stack basics.',
            'listing_type': 'OFFER',
            'category': 'Tech & Coding',
            'estimated_hours': 3,
            'is_active': True,
        })
        self.assertEqual(response.status_code, 302)

        listing.refresh_from_db()
        self.assertEqual(listing.title, 'Intro to Web Dev (Updated & Expanded)')
        self.assertEqual(listing.estimated_hours, 3)

    def test_unauthorized_user_cannot_edit_or_delete(self):
        """Verify UserPassesTestMixin prevents non-owners from editing or deleting."""
        listing = ServiceListing.objects.create(
            user=self.user1,
            title='Guitar Lessons',
            description='Learn acoustic guitar chords.',
            listing_type='OFFER',
            category='Music & Arts',
            estimated_hours=1
        )

        # User2 logs in and tries to edit User1's listing
        self.client.login(username='charlie_student', password='Password123!')
        edit_url = reverse('listings:update', kwargs={'pk': listing.pk})
        response = self.client.post(edit_url, {
            'title': 'Hacked Listing Title',
            'description': 'Malicious overwrite',
            'listing_type': 'OFFER',
            'category': 'Music & Arts',
            'estimated_hours': 10,
        })
        self.assertEqual(response.status_code, 403)

        # User2 tries to delete User1's listing
        delete_url = reverse('listings:delete', kwargs={'pk': listing.pk})
        response = self.client.post(delete_url)
        self.assertEqual(response.status_code, 403)

        # Confirm listing still exists and was not modified
        listing.refresh_from_db()
        self.assertEqual(listing.title, 'Guitar Lessons')

    def test_filtering_and_keyword_search(self):
        """Verify filtering by category, listing_type, and search keyword."""
        l1 = ServiceListing.objects.create(
            user=self.user1,
            title='Django REST Framework APIs',
            description='Deep dive into serializers and viewsets.',
            listing_type='OFFER',
            category='Tech & Coding',
            estimated_hours=2
        )
        l2 = ServiceListing.objects.create(
            user=self.user1,
            title='Spanish Conversation Practice',
            description='Practice talking with a native speaker.',
            listing_type='OFFER',
            category='Academics',
            estimated_hours=1
        )
        l3 = ServiceListing.objects.create(
            user=self.user2,
            title='Need Help Building a Django App',
            description='Looking for assistance with Django models and database setup.',
            listing_type='REQUEST',
            category='Tech & Coding',
            estimated_hours=2
        )

        browse_url = reverse('listings:list')

        # Filter by category: Tech & Coding
        res_tech = self.client.get(browse_url, {'category': 'Tech & Coding'})
        self.assertEqual(res_tech.status_code, 200)
        self.assertIn(l1, res_tech.context['listings'])
        self.assertIn(l3, res_tech.context['listings'])
        self.assertNotIn(l2, res_tech.context['listings'])

        # Filter by listing_type: REQUEST
        res_req = self.client.get(browse_url, {'listing_type': 'REQUEST'})
        self.assertEqual(res_req.status_code, 200)
        self.assertIn(l3, res_req.context['listings'])
        self.assertNotIn(l1, res_req.context['listings'])

        # Search by keyword: 'Spanish'
        res_kw = self.client.get(browse_url, {'q': 'Spanish'})
        self.assertEqual(res_kw.status_code, 200)
        self.assertIn(l2, res_kw.context['listings'])
        self.assertNotIn(l1, res_kw.context['listings'])
        self.assertNotIn(l3, res_kw.context['listings'])

        # Search by keyword: 'serializers' in description
        res_desc = self.client.get(browse_url, {'q': 'serializers'})
        self.assertEqual(res_desc.status_code, 200)
        self.assertIn(l1, res_desc.context['listings'])
        self.assertNotIn(l2, res_desc.context['listings'])

    def test_delete_listing_by_owner(self):
        """Verify owner can successfully delete their listing."""
        listing = ServiceListing.objects.create(
            user=self.user1,
            title='Temporary Listing to Delete',
            description='Will be removed.',
            listing_type='REQUEST',
            category='Fitness',
            estimated_hours=1
        )

        self.client.login(username='sam_teacher', password='Password123!')
        delete_url = reverse('listings:delete', kwargs={'pk': listing.pk})
        response = self.client.post(delete_url)
        self.assertEqual(response.status_code, 302)
        self.assertFalse(ServiceListing.objects.filter(pk=listing.pk).exists())
