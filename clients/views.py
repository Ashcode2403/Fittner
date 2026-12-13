from rest_framework import generics
from django.shortcuts import render
from accounts.permissions import IsClient
from .models import ClientProfile
from .serializers import ClientProfileSerializer


class ClientProfileView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ClientProfileSerializer
    permission_classes = [IsClient]

    def get_object(self):
        profile, _ = ClientProfile.objects.get_or_create(user=self.request.user)
        return profile


# ── HTML page views ───────────────────────────────────────────────────────────

def client_profile_page(request):
    return render(request, 'client/profile.html')

def client_browse_trainers_page(request):
    return render(request, 'client/browse_trainers.html')

def client_trainer_details_page(request, id):
    return render(request, 'client/trainer_details.html', {'id': id, 'trainer_id': id})

def client_browse_gyms_page(request):
    return render(request, 'client/browse_gyms.html')

def client_gym_details_page(request, id):
    return render(request, 'client/gym_details.html', {'id': id, 'gym_id': id})

def client_bookings_page(request):
    return render(request, 'client/bookings.html')

def client_booking_detail_page(request, id):
    return render(request, 'client/booking_detail.html', {'id': id, 'booking_id': id})

def client_book_trainer_page(request, trainer_id):
    return render(request, 'client/book_trainer.html', {'trainer_id': trainer_id})

def client_checkout_page(request, booking_id):
    return render(request, 'client/checkout.html')

def client_payments_page(request):
    return render(request, 'client/payments.html')

def client_invoices_page(request):
    return render(request, 'client/invoices.html')

def client_invoice_detail_page(request, id):
    return render(request, 'client/invoice_detail.html')

def client_chat_list_page(request):
    return render(request, 'client/chat_list.html')

def client_chat_window_page(request, id):
    return render(request, 'client/chat_window.html')

def client_notifications_page(request):
    return render(request, 'client/notifications.html')

def client_membership_page(request):
    return render(request, 'client/membership.html')

def client_feed_page(request):
    return render(request, 'client/feed.html')