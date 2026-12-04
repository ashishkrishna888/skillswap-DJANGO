# SkillSwap — Time-Banking & Community Skill Exchange Platform

[![Django](https://img.shields.io/badge/Django-5.2.19-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)](https://getbootstrap.com/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge)](LICENSE)

## 1. Project Overview

**SkillSwap** is a full-stack **Time-Banking and Community Skill Exchange Platform** built with **Django 5.2**. It solves a common barrier in campus and local communities: students and community members frequently possess valuable skills (coding, music, tutoring, design, fitness) yet lack the disposable income to pay commercial rates for coaching or peer mentoring.

SkillSwap replaces monetary pricing with an egalitarian **1 Hour = 1 Time Credit** model:
- Every hour spent teaching or helping another member earns **1 Time Credit**.
- Every Time Credit can be redeemed for **1 hour** of assistance on any skill offered by anyone else in the community.
- Every newly registered user starts with **3 complimentary Time Credits**, enabling immediate participation without payment gateways or cash transactions.

---

## 2. Core Features Breakdown

- **Custom User Model & 3-Credit Onboarding (`users/`)**:
  - Extends Django's `AbstractUser` (`CustomUser`) with `bio`, `time_credits` (default `3`), `skills_offered`, `skills_wanted`, and `profile_pic`.
  - Registration (`CustomUserCreationForm`), login (`CustomLoginView`), logout (`logout_view`), public/private profile views (`ProfileDetailView`), and profile editing (`ProfileUpdateView` with `LoginRequiredMixin`).
  - Profile pages display offered skills (Mint pills), wanted skills (Lilac pills), live credit balance, computed `average_rating`, and recent peer reviews.

- **Service Listings Marketplace (`listings/`)**:
  - Full CRUD Class-Based Views (`ListingListView`, `ListingDetailView`, `ListingCreateView`, `ListingUpdateView`, `ListingDeleteView`).
  - Strict ownership enforcement via `LoginRequiredMixin` and `UserPassesTestMixin` (non-owners receive HTTP `403 Forbidden` when attempting to edit or delete).
  - Live multi-criteria filtering via `ServiceListingFilter` (`django-filter`) supporting case-insensitive keyword search (`q` across `title` and `description`), `category` (`Tech & Coding`, `Music & Arts`, `Academics`, `Career & Resume`, `Fitness`, `Other`), and `listing_type` (`OFFER` vs. `REQUEST`), paginated at 9 listings per page.

- **Swap Request State Machine (`transactions/`)**:
  - Tracks full swap lifecycles through five states on `SwapRequest`: `PENDING` -> `ACCEPTED` -> `COMPLETED` / `DECLINED` / `DISPUTED`.
  - Prevents self-swaps (`SwapRequest.clean()` and view check) and enforces credit sufficiency in both `SwapRequestForm.clean_hours()` and `create_swap_request`.
  - Dedicated **My Swaps** dashboard (`MySwapsView`) organized into **Incoming Requests**, **Outgoing Requests**, and **Credit History** tabs with summary cards for Available Balance, Credits in Escrow, and Completed Swaps.

- **Atomic Time-Credit Escrow & Double-Entry Ledger (`transactions/models.py`)**:
  - Uses `@transaction.atomic`, `select_for_update()`, and Django `F()` expressions to prevent race conditions and double-spending:
    1. **Escrow Hold on Accept (`SwapRequest.accept`)**: Locks the requester row with `select_for_update()`, verifies balance, deducts `hours` atomically via `F('time_credits') - self.hours`, and transitions status to `ACCEPTED`.
    2. **Dual Completion Transfer (`SwapRequest.mark_completed`)**: Credits are released to the provider (`F('time_credits') + self.hours`) and status becomes `COMPLETED` only after **both** `requester_confirmed` and `provider_confirmed` are `True`.
    3. **Escrow Refund on Decline/Cancel (`SwapRequest.decline`)**: Cancelling or declining an `ACCEPTED` swap atomically refunds escrowed credits to the requester (`F('time_credits') + self.hours`).
    4. **Double-Entry Ledger (`CreditTransaction`)**: Records an immutable transfer entry (`sender`, `receiver`, `amount`, `swap_request`, `timestamp`) upon dual completion.

- **Verified Post-Swap Reviews & Automated Skill Matching**:
  - `Review` holds a `OneToOneField` to `SwapRequest` and validates (`Review.clean()` and `leave_review`) that only participants of a `COMPLETED` swap can submit a 1–5 star rating and comment.
  - `get_recommended_matches(user)` (`listings/services.py`) cross-references `user.skills_wanted` against other users' active `OFFER` listings (`offers_for_you`) and `user.skills_offered` against active `REQUEST` listings (`requests_you_can_fulfill`), surfaced on the Home page.

- **Django Admin Dispute Resolution (`transactions/admin.py`, `users/admin.py`, `listings/admin.py`)**:
  - Customized `ModelAdmin` classes with `list_display`, `list_filter`, and `search_fields` for `CustomUser`, `ServiceListing`, `SwapRequest`, `CreditTransaction`, and `Review`.
  - Custom `SwapRequestAdmin` bulk action **`Resolve Dispute (Refund Requester)`** (`resolve_dispute_refund_requester`) that atomically refunds escrowed credits on `ACCEPTED`/`DISPUTED` swaps and sets status to `DECLINED`.

- **Neobrutalist UI Design System & Zero-Flash Dark Mode (`static/`, `templates/`)**:
  - High-contrast Neobrutalist stylesheet (`static/css/neobrutalism.css`) loaded after Bootstrap 5.3.3, featuring Google Fonts (`Space Grotesk`, `DM Sans`, `Space Mono`), `2.5px` ink borders, zero-blur hard offset shadows, and semantic pastel accents.
  - Inverted high-contrast Dark Mode (`[data-theme="dark"]` with Deep Navy `#10182b` canvas, Dark Slate `#1c283b` surfaces, and crisp Off-White `#e2e8f0` borders/shadows).
  - Zero-flash inline initialization script in `templates/base.html` plus navbar toggle button (`static/js/theme.js`) with `localStorage` (`skillswap-theme`) persistence.

---

## 3. Tech Stack & System Architecture

### Tech Stack

| Layer | Technology / Library | Purpose |
| :--- | :--- | :--- |
| **Backend Framework** | `Django==5.2.19` | MVT architecture, ORM, Auth, Admin, atomic transactions |
| **Database** | SQLite (`db.sqlite3`) | Relational persistence (swappable for PostgreSQL) |
| **Frontend Layout & Icons** | Bootstrap `5.3.3` + Bootstrap Icons `1.11.3` (CDN) | Responsive grid, tabs, dropdowns, modal/alert behavior |
| **Custom Styling & Theme** | `static/css/neobrutalism.css`, `static/js/theme.js` | Neobrutalist design tokens & Zero-Flash Dark Mode switcher |
| **Forms** | `django-crispy-forms==2.7`, `crispy-bootstrap5==2026.9` | Bootstrap 5 form rendering (`CRISPY_TEMPLATE_PACK = 'bootstrap5'`) |
| **Search & Filtering** | `django-filter==26.2` | Query-parameter filtering (`ServiceListingFilter`) |
| **Media Handling** | `pillow==13.0.0` | User `profile_pic` `ImageField` support |

### Project Structure

```text
c:\SkillWiseDjango\
├── config/
│   ├── settings.py                  # Installed apps, AUTH_USER_MODEL, crispy, static & media config
│   ├── urls.py                      # Root URL routing (admin, core, users, listings, transactions)
│   ├── asgi.py / wsgi.py
├── core/
│   ├── urls.py                      # Landing page route ('')
│   ├── views.py                     # home() view with automated skill match recommendations
│   └── templates/core/
│       └── index.html               # Neobrutalist hero, 3-step explainer, Recommended Matches
├── users/
│   ├── admin.py                     # CustomUserAdmin with time_credits, skills & rating column
│   ├── forms.py                     # CustomUserCreationForm, CustomUserProfileUpdateForm
│   ├── models.py                    # CustomUser(AbstractUser) with average_rating & total_reviews_count
│   ├── urls.py                      # Auth & profile routes (/users/...)
│   ├── views.py                     # register_view, CustomLoginView, logout_view, ProfileDetail/Update
│   └── templates/users/
│       ├── login.html
│       ├── register.html
│       ├── profile_detail.html
│       └── profile_form.html
├── listings/
│   ├── admin.py                     # ServiceListingAdmin
│   ├── filters.py                   # ServiceListingFilter (q, category, listing_type)
│   ├── forms.py                     # ServiceListingForm
│   ├── management/commands/
│   │   └── seed_data.py             # Custom `python manage.py seed_data` command
│   ├── models.py                    # ServiceListing model
│   ├── services.py                  # get_recommended_matches() ORM matching engine
│   ├── tests.py                     # 6 end-to-end listing, filter, and permission tests
│   ├── urls.py                      # Marketplace CRUD routes (/listings/...)
│   ├── views.py                     # Listing List/Detail/Create/Update/Delete CBVs
│   └── templates/listings/
│       ├── listing_list.html
│       ├── listing_detail.html
│       ├── listing_form.html
│       ├── listing_confirm_delete.html
│       └── browse.html
├── transactions/
│   ├── admin.py                     # SwapRequestAdmin (+ dispute refund action), CreditTransactionAdmin, ReviewAdmin
│   ├── forms.py                     # SwapRequestForm (credit validation), ReviewForm
│   ├── models.py                    # SwapRequest, CreditTransaction, Review + atomic escrow methods
│   ├── tests.py                     # 9 unit/integration tests for escrow, ledger, reviews & matching
│   ├── urls.py                      # Swap & review workflow routes (/transactions/...)
│   ├── views.py                     # MySwapsView, create_swap_request, accept/decline/complete/dispute, leave_review
│   └── templates/transactions/
│       ├── my_swaps.html
│       ├── swap_request_form.html
│       └── review_form.html
├── static/
│   ├── css/
│   │   ├── neobrutalism.css         # Active Neobrutalist + Dark Mode design system
│   │   └── style.css                # Legacy stylesheet retained in static/css/
│   └── js/
│       └── theme.js                 # Theme toggle logic & localStorage persistence
├── templates/
│   └── base.html                    # Global layout, zero-flash script, sticky navbar, footer
├── media/profiles/                  # Uploaded user profile pictures
├── manage.py
└── requirements.txt
```

---

## 4. Database Schema & Models Summary

| App | Model | Key Fields | Relationships & Constraints |
| :--- | :--- | :--- | :--- |
| `users` | `CustomUser` *(extends `AbstractUser`)* | `username`, `email`, `bio`, `time_credits` (`PositiveIntegerField`, default `3`), `skills_offered` (`CharField(255)`), `skills_wanted` (`CharField(255)`), `profile_pic` (`ImageField`) | `AUTH_USER_MODEL = 'users.CustomUser'`; exposes `@property average_rating` & `total_reviews_count` |
| `listings` | `ServiceListing` | `title` (`CharField(150)`), `description`, `listing_type` (`OFFER` / `REQUEST`), `category` (6 choices), `estimated_hours` (`PositiveIntegerField`, default `1`), `is_active` (`BooleanField`, default `True`), `created_at` | `user` -> `ForeignKey(CustomUser, related_name='listings', on_delete=CASCADE)` |
| `transactions` | `SwapRequest` | `hours` (`PositiveIntegerField`, default `1`), `message`, `status` (`PENDING`, `ACCEPTED`, `COMPLETED`, `DECLINED`, `DISPUTED`), `requester_confirmed`, `provider_confirmed`, `created_at`, `updated_at` | `listing` -> `FK(ServiceListing, related_name='swap_requests')`; `requester` -> `FK(CustomUser, related_name='sent_swaps')`; `provider` -> `FK(CustomUser, related_name='received_swaps')` |
| `transactions` | `CreditTransaction` | `amount` (`PositiveIntegerField`), `timestamp` (`DateTimeField`) | `sender` -> `FK(CustomUser, related_name='credits_sent')`; `receiver` -> `FK(CustomUser, related_name='credits_received')`; `swap_request` -> `FK(SwapRequest, on_delete=SET_NULL, null=True)` |
| `transactions` | `Review` | `rating` (`PositiveSmallIntegerField`, 1–5), `comment`, `created_at` | `swap_request` -> `OneToOneField(SwapRequest, related_name='review')`; `reviewer` -> `FK(CustomUser, related_name='reviews_given')`; `reviewee` -> `FK(CustomUser, related_name='reviews_received')` |

---

## 5. Key URLs / Routes Overview

| Route | Name | Access | Description |
| :--- | :--- | :--- | :--- |
| `/` | `core:home` | Public / Auth | Landing page; displays personalized `Recommended Matches` when logged in |
| `/users/register/` | `users:register` | Guest | Sign up with offered/wanted skills; grants `3` Time Credits |
| `/users/login/` | `users:login` | Guest | User authentication |
| `/users/logout/` | `users:logout` | Authenticated | Logs user out and redirects to `/` |
| `/users/profile/` | `users:profile` | Authenticated | Logged-in user's profile, credit balance, skill pills, and reviews |
| `/users/profile/edit/` | `users:profile_edit` | Authenticated | Update bio, skills, email, and `profile_pic` |
| `/users/profile/<username>/` | `users:profile_detail` | Authenticated | View any community member's profile and ratings |
| `/listings/` & `/listings/browse/` | `listings:list` / `listings:browse` | Public | Paginated service marketplace with `django-filter` search & filters |
| `/listings/new/` | `listings:create` | Authenticated | Create a new `OFFER` or `REQUEST` listing |
| `/listings/<pk>/` | `listings:detail` | Public | View listing details, escrow rules, and author sidebar |
| `/listings/<pk>/edit/` | `listings:update` | Owner Only | Edit own listing (`403` for non-owners) |
| `/listings/<pk>/delete/` | `listings:delete` | Owner Only | Confirm and delete own listing (`403` for non-owners) |
| `/transactions/` | `transactions:my_swaps` | Authenticated | **My Swaps** dashboard (Incoming, Outgoing, Credit History tabs) |
| `/transactions/request/<listing_pk>/` | `transactions:create_swap` | Authenticated | Propose swap hours & message on another user's active listing |
| `/transactions/<pk>/accept/` | `transactions:accept_swap` | Provider (`POST`) | Accepts swap and locks requester's credits in escrow |
| `/transactions/<pk>/decline/` | `transactions:decline_swap` | Participant (`POST`) | Declines/cancels swap; refunds escrow if already `ACCEPTED` |
| `/transactions/<pk>/complete/` | `transactions:complete_swap` | Participant (`POST`) | Records confirmation; transfers credits & logs ledger on dual confirm |
| `/transactions/<pk>/dispute/` | `transactions:dispute_swap` | Participant (`POST`) | Flags `ACCEPTED` swap as `DISPUTED` with escrow frozen |
| `/transactions/<swap_pk>/review/` | `transactions:leave_review` | Participant | Submit 1–5 star review on a `COMPLETED` swap |
| `/admin/` | `admin:index` | Superuser / Staff | Django Admin governance and dispute resolution console |

---

## 6. Local Setup & Installation Guide

### Windows (PowerShell)

```powershell
# 1. Create and activate the virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install project dependencies
pip install -r requirements.txt

# 3. Apply database migrations
python manage.py migrate

# 4. Populate realistic demo users, listings, swaps, and reviews
python manage.py seed_data

# 5. (Optional) Create your own superuser (seed_data already creates 'admin')
python manage.py createsuperuser

# 6. Run the automated test suite (15 tests)
python manage.py test

# 7. Start the development server
python manage.py runserver
```

### Linux / macOS (Bash / Zsh)

```bash
# 1. Create and activate the virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install project dependencies
pip install -r requirements.txt

# 3. Apply database migrations
python manage.py migrate

# 4. Populate realistic demo users, listings, swaps, and reviews
python manage.py seed_data

# 5. (Optional) Create your own superuser (seed_data already creates 'admin')
python manage.py createsuperuser

# 6. Run the automated test suite (15 tests)
python manage.py test

# 7. Start the development server
python manage.py runserver
```

Once running, open **`http://127.0.0.1:8000/`** in your browser (or **`http://127.0.0.1:8000/admin/`** for the Admin dashboard).

---

## 7. Demo Accounts Table

All accounts below are created/reset cleanly by `python manage.py seed_data`:

| Username | Password | Role | Starting Credits | Skills Offered | Skills Wanted |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **`admin`** | `demo1234` | Superuser / Staff | 10 hrs | Platform Admin, Time Banking Governance | Community Feedback |
| **`maya_coder`** | `demo1234` | Student | 4 hrs | Python, React, Data Structures, Web Scraping | UI/UX Design, Spanish, Acoustic Guitar |
| **`liam_music`** | `demo1234` | Student | 3 hrs | Acoustic Guitar, Music Production, Piano Chords | Calculus, Python, Resume Writing |
| **`sophia_design`** | `demo1234` | Student | 5 hrs | Figma UI/UX, Graphic Design, Brand Identity, Illustration | Python, Web Development, Public Speaking |
| **`ethan_math`** | `demo1234` | Student | 2 hrs | Calculus, Linear Algebra, Statistics, SAT Math | Acoustic Guitar, Fitness Training, React |
| **`zoe_fitness`** | `demo1234` | Student | 4 hrs | 5K Running Coaching, HIIT Workouts, Mobility Training, Nutrition Basics | Graphic Design, French, Data Structures |

**Pre-seeded Swap States (from `seed_data`)**:
- **Swap #1 (`COMPLETED`)**: `ethan_math` -> `liam_music` (`Acoustic Guitar Fundamentals & Chord Progression`, 1 hr) + `CreditTransaction` + 5-star `Review` for `liam_music`.
- **Swap #2 (`COMPLETED`)**: `maya_coder` -> `sophia_design` (`Figma Portfolio Review & Mobile UI Wireframing`, 2 hrs) + `CreditTransaction` + 5-star `Review` for `sophia_design`.
- **Swap #3 (`ACCEPTED` / In Escrow)**: `ethan_math` (`requester_confirmed=True`) -> `maya_coder` (`provider_confirmed=False`) (`Python & Django Full-Stack Web Development Mentoring`, 2 hrs).
- **Swap #4 (`PENDING`)**: `liam_music` -> `zoe_fitness` (`Couch-to-5K Running Schedule & Pacing Strategy`, 1 hr).

---

## 8. Academic / Technical Highlights

- **MVT Architecture & Modular App Separation**: Cleanly decoupled into `core` (landing/matching), `users` (auth/profiles), `listings` (marketplace/filtering), and `transactions` (state machine/escrow/reviews).
- **Class-Based Views & Access Control Mixins**: `ListView`, `DetailView`, `CreateView`, `UpdateView`, `DeleteView`, and `TemplateView` paired with `LoginRequiredMixin` and `UserPassesTestMixin` (`test_func`) for row-level authorization.
- **Concurrency-Safe Financial Logic**: Atomic escrow holds, refunds, and releases protected by `@transaction.atomic`, `select_for_update()` row locking, and database-level `F()` arithmetic expressions.
- **Declarative Query Filtering & Dynamic ORM Matching**: `django-filter` `FilterSet` with custom `Q(...)` search alongside dynamic `reduce(operator.or_, ...)` skill matching in `listings/services.py`.
- **Custom Management Command & Admin Actions**: Reproducible demo seeding via `BaseCommand` (`seed_data.py`) and custom bulk dispute resolution actions in `SwapRequestAdmin`.
- **Automated Test Suite**: 15 tests across `listings/tests.py` (6 tests) and `transactions/tests.py` (9 tests) verifying permissions, filtering, insufficient-credit guardrails, escrow hold/release/refund, double-entry ledger creation, review restrictions, and automated skill matching.
