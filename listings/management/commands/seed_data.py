from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from listings.models import ServiceListing
from transactions.models import SwapRequest, CreditTransaction, Review

User = get_user_model()


class Command(BaseCommand):
    help = "Seed realistic academic demo users, listings, swaps, and reviews for SkillSwap."

    def handle(self, *args, **options):
        self.stdout.write("Seeding SkillSwap demo database...")

        # 1. Superuser for Admin demo
        admin_user, admin_created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@skillswap.edu',
                'is_staff': True,
                'is_superuser': True,
                'time_credits': 10,
                'bio': 'System administrator and community time-bank coordinator.',
                'skills_offered': 'Platform Admin, Time Banking Governance',
                'skills_wanted': 'Community Feedback',
            }
        )
        if admin_created:
            admin_user.set_password('demo1234')
            admin_user.save()
            self.stdout.write("Created superuser: admin / demo1234")
        else:
            admin_user.set_password('demo1234')
            admin_user.save()

        # 2. Five realistic student users
        students_data = [
            {
                'username': 'maya_coder',
                'email': 'maya@campus.edu',
                'bio': '3rd-year CS major. Loves building full-stack web apps and explaining data structures over coffee.',
                'skills_offered': 'Python, React, Data Structures, Web Scraping',
                'skills_wanted': 'UI/UX Design, Spanish, Acoustic Guitar',
                'time_credits': 4,
            },
            {
                'username': 'liam_music',
                'email': 'liam@campus.edu',
                'bio': 'Music production and composition major. Playing acoustic and electric guitar for 9 years.',
                'skills_offered': 'Acoustic Guitar, Music Production, Piano Chords',
                'skills_wanted': 'Calculus, Python, Resume Writing',
                'time_credits': 3,
            },
            {
                'username': 'sophia_design',
                'email': 'sophia@campus.edu',
                'bio': 'Visual communication & interaction design senior. Specializing in Figma prototypes and brand aesthetics.',
                'skills_offered': 'Figma UI/UX, Graphic Design, Brand Identity, Illustration',
                'skills_wanted': 'Python, Web Development, Public Speaking',
                'time_credits': 5,
            },
            {
                'username': 'ethan_math',
                'email': 'ethan@campus.edu',
                'bio': 'Applied Mathematics senior & STEM peer tutor. I make derivatives and linear algebra intuitive.',
                'skills_offered': 'Calculus, Linear Algebra, Statistics, SAT Math',
                'skills_wanted': 'Acoustic Guitar, Fitness Training, React',
                'time_credits': 2,
            },
            {
                'username': 'zoe_fitness',
                'email': 'zoe@campus.edu',
                'bio': 'Kinesiology major and certified campus peer trainer. Helping students stay healthy during exam season.',
                'skills_offered': '5K Running Coaching, HIIT Workouts, Mobility Training, Nutrition Basics',
                'skills_wanted': 'Graphic Design, French, Data Structures',
                'time_credits': 4,
            },
        ]

        users = {}
        for s in students_data:
            user, created = User.objects.get_or_create(
                username=s['username'],
                defaults={
                    'email': s['email'],
                    'bio': s['bio'],
                    'skills_offered': s['skills_offered'],
                    'skills_wanted': s['skills_wanted'],
                    'time_credits': s['time_credits'],
                }
            )
            user.set_password('demo1234')
            user.time_credits = s['time_credits']
            user.bio = s['bio']
            user.skills_offered = s['skills_offered']
            user.skills_wanted = s['skills_wanted']
            user.save()
            users[s['username']] = user

        self.stdout.write(f"Updated {len(users)} student demo accounts (password: demo1234).")

        # 3. Thirteen diverse ServiceListings
        listings_data = [
            # Tech & Coding
            {
                'username': 'maya_coder',
                'title': 'Python & Django Full-Stack Web Development Mentoring',
                'description': 'I will walk you through building your first Django web application, understanding ORM models, views, templates, and REST APIs. Perfect for beginners or juniors looking to level up.',
                'listing_type': ServiceListing.TYPE_OFFER,
                'category': 'Tech & Coding',
                'estimated_hours': 2,
            },
            {
                'username': 'maya_coder',
                'title': 'React Component Architecture & State Management',
                'description': 'Hands-on frontend pairing covering hooks (useState, useEffect), props passing, custom hooks, and cleanly connecting to backend REST endpoints.',
                'listing_type': ServiceListing.TYPE_OFFER,
                'category': 'Tech & Coding',
                'estimated_hours': 1,
            },
            {
                'username': 'maya_coder',
                'title': 'Technical Coding Interview Prep & Big-O Complexity',
                'description': 'Practice whiteboarding and LeetCode problems (two pointers, trees, graphs) with actionable feedback on algorithmic thinking and clean syntax.',
                'listing_type': ServiceListing.TYPE_OFFER,
                'category': 'Tech & Coding',
                'estimated_hours': 2,
            },
            # Music & Arts
            {
                'username': 'liam_music',
                'title': 'Acoustic Guitar Fundamentals & Chord Progression',
                'description': 'Learn standard open chords (G, C, D, Em), smooth transitions, fingerpicking patterns, and your favorite acoustic songs in a patient 1-on-1 session.',
                'listing_type': ServiceListing.TYPE_OFFER,
                'category': 'Music & Arts',
                'estimated_hours': 1,
            },
            {
                'username': 'liam_music',
                'title': 'Home Studio Beat Production in Ableton & Logic',
                'description': 'Intro to digital audio workstations (DAW), drum programming, MIDI sampling, and basic EQ/compression techniques for bedroom producers.',
                'listing_type': ServiceListing.TYPE_OFFER,
                'category': 'Music & Arts',
                'estimated_hours': 2,
            },
            {
                'username': 'sophia_design',
                'title': 'Figma Portfolio Review & Mobile UI Wireframing',
                'description': 'Get constructive feedback on your app design, typography, spacing hierarchies, and responsive Auto Layout systems in Figma.',
                'listing_type': ServiceListing.TYPE_OFFER,
                'category': 'Music & Arts',
                'estimated_hours': 2,
            },
            {
                'username': 'sophia_design',
                'title': 'Custom Digital Logo & Sticker Design Workshop',
                'description': 'Learn vector illustration basics in Illustrator or Figma to create crisp, scalable badges, icons, and personal brand logos.',
                'listing_type': ServiceListing.TYPE_OFFER,
                'category': 'Music & Arts',
                'estimated_hours': 1,
            },
            # Academics
            {
                'username': 'ethan_math',
                'title': 'Multivariable Calculus & Differential Equations Tutoring',
                'description': 'Demystifying partial derivatives, double integrals, gradients, and separable ODEs with clear geometric intuition and practice problems.',
                'listing_type': ServiceListing.TYPE_OFFER,
                'category': 'Academics',
                'estimated_hours': 1,
            },
            {
                'username': 'ethan_math',
                'title': 'Linear Algebra Matrix Operations & Vector Spaces',
                'description': 'Master eigenvalues, eigenvectors, matrix rank, dot products, and transformations for linear algebra and machine learning foundations.',
                'listing_type': ServiceListing.TYPE_OFFER,
                'category': 'Academics',
                'estimated_hours': 2,
            },
            {
                'username': 'liam_music',
                'title': 'Looking for Conversational French Tutor',
                'description': 'Preparing for an exchange semester in Lyon. Seeking a friendly conversation partner for weekly dialogue and pronunciation practice.',
                'listing_type': ServiceListing.TYPE_REQUEST,
                'category': 'Academics',
                'estimated_hours': 1,
            },
            # Career & Resume
            {
                'username': 'maya_coder',
                'title': 'Tech Resume Critique & GitHub Profile Polish',
                'description': 'Make your projects and bullet points stand out to hiring managers. We will review resume layout, active verbs, and README portfolio clarity.',
                'listing_type': ServiceListing.TYPE_OFFER,
                'category': 'Career & Resume',
                'estimated_hours': 1,
            },
            # Fitness
            {
                'username': 'zoe_fitness',
                'title': 'Couch-to-5K Running Schedule & Pacing Strategy',
                'description': 'Build endurance safely without shin splints or burnout. We will analyze your foot strike, warm-up routine, and design a balanced weekly plan.',
                'listing_type': ServiceListing.TYPE_OFFER,
                'category': 'Fitness',
                'estimated_hours': 1,
            },
            {
                'username': 'zoe_fitness',
                'title': 'Dorm-Friendly Core & Functional Mobility Routine',
                'description': 'No gym equipment needed! 45 minutes of posture-correcting mobility, hip flexor stretches, and core stabilization for students studying long hours.',
                'listing_type': ServiceListing.TYPE_OFFER,
                'category': 'Fitness',
                'estimated_hours': 1,
            },
        ]

        listings = {}
        for item in listings_data:
            user = users[item['username']]
            listing, _ = ServiceListing.objects.get_or_create(
                title=item['title'],
                defaults={
                    'user': user,
                    'description': item['description'],
                    'listing_type': item['listing_type'],
                    'category': item['category'],
                    'estimated_hours': item['estimated_hours'],
                    'is_active': True,
                }
            )
            listings[item['title']] = listing

        self.stdout.write(f"Seeded {len(listings)} active service listings.")

        # 4. Realistic Swap Requests & Escrow states
        l_guitar = listings.get('Acoustic Guitar Fundamentals & Chord Progression')
        l_figma = listings.get('Figma Portfolio Review & Mobile UI Wireframing')
        l_python = listings.get('Python & Django Full-Stack Web Development Mentoring')
        l_running = listings.get('Couch-to-5K Running Schedule & Pacing Strategy')

        ethan = users['ethan_math']
        liam = users['liam_music']
        maya = users['maya_coder']
        sophia = users['sophia_design']
        zoe = users['zoe_fitness']

        # Swap 1: COMPLETED (Ethan learned Guitar from Liam)
        if l_guitar:
            s1, _ = SwapRequest.objects.get_or_create(
                listing=l_guitar,
                requester=ethan,
                provider=liam,
                hours=1,
                defaults={
                    'message': 'Hi Liam! Always wanted to learn acoustic guitar chords. Free this weekend?',
                    'status': SwapRequest.STATUS_COMPLETED,
                    'requester_confirmed': True,
                    'provider_confirmed': True,
                }
            )
            CreditTransaction.objects.get_or_create(
                swap_request=s1,
                defaults={
                    'sender': ethan,
                    'receiver': liam,
                    'amount': 1,
                }
            )
            Review.objects.get_or_create(
                swap_request=s1,
                defaults={
                    'reviewer': ethan,
                    'reviewee': liam,
                    'rating': 5,
                    'comment': 'Liam is an incredible teacher! In just one hour I learned 4 major chords and smooth transitions. Very patient and motivating.',
                }
            )

        # Swap 2: COMPLETED (Maya received UI design critique from Sophia)
        if l_figma:
            s2, _ = SwapRequest.objects.get_or_create(
                listing=l_figma,
                requester=maya,
                provider=sophia,
                hours=2,
                defaults={
                    'message': 'Hi Sophia! Building a new web app and would love your eye on our Figma component hierarchy.',
                    'status': SwapRequest.STATUS_COMPLETED,
                    'requester_confirmed': True,
                    'provider_confirmed': True,
                }
            )
            CreditTransaction.objects.get_or_create(
                swap_request=s2,
                defaults={
                    'sender': maya,
                    'receiver': sophia,
                    'amount': 2,
                }
            )
            Review.objects.get_or_create(
                swap_request=s2,
                defaults={
                    'reviewer': maya,
                    'reviewee': sophia,
                    'rating': 5,
                    'comment': 'Sophia gave brilliant feedback on my mobile app designs. The wireframes now look polished, accessible, and production-ready!',
                }
            )

        # Swap 3: ACCEPTED (Currently in Escrow: Ethan learning Django from Maya)
        if l_python:
            s3, _ = SwapRequest.objects.get_or_create(
                listing=l_python,
                requester=ethan,
                provider=maya,
                hours=2,
                defaults={
                    'message': 'Hey Maya! Working on a Python research project and need help structuring database models.',
                    'status': SwapRequest.STATUS_ACCEPTED,
                    'requester_confirmed': True,
                    'provider_confirmed': False,
                }
            )

        # Swap 4: PENDING (Liam requesting running advice from Zoe)
        if l_running:
            s4, _ = SwapRequest.objects.get_or_create(
                listing=l_running,
                requester=liam,
                provider=zoe,
                hours=1,
                defaults={
                    'message': 'Hi Zoe! Looking to train for the campus 5K next month. Would love your guidance on warm-ups and weekly pacing.',
                    'status': SwapRequest.STATUS_PENDING,
                }
            )

        self.stdout.write(self.style.SUCCESS("Demo database successfully initialized and ready for presentation!"))
