from rest_framework import generics
from accounts.permissions import IsClient

from .models import Invoice
from .serializers import InvoiceSerializer


class InvoiceListView(generics.ListAPIView):
    serializer_class = InvoiceSerializer
    permission_classes = [IsClient]

    def get_queryset(self):
        return (
            Invoice.objects
            .filter(client=self.request.user)
            .select_related(
                'client',
                'booking',
                'booking__trainer__user',
                'booking__service',
                'payment',
            )
            .order_by('-created_at')
        )


class InvoiceDetailView(generics.RetrieveAPIView):
    serializer_class = InvoiceSerializer
    permission_classes = [IsClient]

    def get_queryset(self):
        return (
            Invoice.objects
            .filter(client=self.request.user)
            .select_related(
                'client',
                'booking',
                'booking__trainer__user',
                'booking__service',
                'payment',
            )
        )