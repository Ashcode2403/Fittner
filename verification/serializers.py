from rest_framework import serializers

from .models import VerificationRequest


class VerificationRequestSerializer(
    serializers.ModelSerializer
):

    class Meta:
        model = VerificationRequest

        fields = [
            'id',
            'user',
            'verification_type',
            'document',
            'document_name',
            'payment_fee_paid',
            'status',
            'admin_notes',
            'reviewed_at',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'user',
            'payment_fee_paid',
            'status',
            'admin_notes',
            'reviewed_at',
            'created_at',
            'updated_at',
        ]

    def validate_document(self, value):
        max_size = 10 * 1024 * 1024

        if value.size > max_size:
            raise serializers.ValidationError(
                'Document size cannot exceed 10 MB.'
            )

        return value

    def validate(self, attrs):
        request = self.context.get('request')
        user = request.user
        verification_type = attrs.get('verification_type')

        if verification_type == 'TRAINER' and user.role != 'TRAINER':
            raise serializers.ValidationError({
                'verification_type':
                    'Only trainers can submit trainer verification.'
            })

        if verification_type == 'GYM' and user.role != 'GYM':
            raise serializers.ValidationError({
                'verification_type':
                    'Only gym users can submit gym verification.'
            })

        pending_request_exists = VerificationRequest.objects.filter(
            user=user,
            verification_type=verification_type,
            status=VerificationRequest.Status.PENDING,
            payment_fee_paid=True,
        ).exists()

        if pending_request_exists:
            raise serializers.ValidationError({
                'verification_type':
                    'You already have a pending verification request.'
            })

        return attrs
