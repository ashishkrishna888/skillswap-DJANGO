from django.urls import path
from . import views

app_name = 'transactions'

urlpatterns = [
    path('', views.MySwapsView.as_view(), name='my_swaps'),
    path('request/<int:listing_pk>/', views.create_swap_request, name='create_swap'),
    path('<int:pk>/accept/', views.accept_swap, name='accept_swap'),
    path('<int:pk>/decline/', views.decline_swap, name='decline_swap'),
    path('<int:pk>/complete/', views.complete_swap, name='complete_swap'),
    path('<int:pk>/dispute/', views.dispute_swap, name='dispute_swap'),
    path('<int:swap_pk>/review/', views.leave_review, name='leave_review'),
]
