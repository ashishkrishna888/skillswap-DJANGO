from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from django.views.generic import (
    ListView,
    DetailView,
    CreateView,
    UpdateView,
    DeleteView,
)

from .filters import ServiceListingFilter
from .forms import ServiceListingForm
from .models import ServiceListing


class ListingListView(ListView):
    model = ServiceListing
    template_name = 'listings/listing_list.html'
    context_object_name = 'listings'
    paginate_by = 9

    def get_queryset(self):
        queryset = ServiceListing.objects.filter(is_active=True).select_related('user')
        self.filterset = ServiceListingFilter(self.request.GET, queryset=queryset)
        return self.filterset.qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter'] = self.filterset
        context['total_count'] = self.filterset.qs.count()
        return context


class ListingDetailView(DetailView):
    model = ServiceListing
    template_name = 'listings/listing_detail.html'
    context_object_name = 'listing'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.is_authenticated:
            context['is_owner'] = (self.object.user == self.request.user)
        else:
            context['is_owner'] = False
        return context


class ListingCreateView(LoginRequiredMixin, CreateView):
    model = ServiceListing
    form_class = ServiceListingForm
    template_name = 'listings/listing_form.html'

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, "Your skill listing has been posted successfully!")
        return super().form_valid(form)


class ListingUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = ServiceListing
    form_class = ServiceListingForm
    template_name = 'listings/listing_form.html'

    def test_func(self):
        listing = self.get_object()
        return listing.user == self.request.user

    def form_valid(self, form):
        messages.success(self.request, "Your skill listing has been updated successfully!")
        return super().form_valid(form)


class ListingDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = ServiceListing
    template_name = 'listings/listing_confirm_delete.html'
    success_url = reverse_lazy('listings:list')

    def test_func(self):
        listing = self.get_object()
        return listing.user == self.request.user

    def form_valid(self, form):
        messages.info(self.request, "Listing has been deleted successfully.")
        return super().form_valid(form)
