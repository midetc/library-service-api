from datetime import date

from django.db import transaction
from django.db.models import F
from django.utils import timezone
from drf_spectacular.utils import (
    OpenApiExample,
    extend_schema_serializer,
)
from rest_framework import serializers

from books.models import Book
from books.serializers import BookSerializer
from .models import Borrowing


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "Borrowing example",
            value={
                "id": 1,
                "book": {
                    "id": 3,
                    "title": "Harry Potter",
                    "author": "J. K. Rowling",
                    "cover": "HARD",
                    "inventory": 9,
                    "daily_fee": "5.00",
                },
                "user": 5,
                "borrow_date": "2026-12-09",
                "expected_return_date": "2026-12-20",
                "actual_return_date": None,
            },
            response_only=True,
        ),
    ],
)
class BorrowingSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)

    class Meta:
        model = Borrowing
        fields = [
            "id",
            "book",
            "user",
            "borrow_date",
            "expected_return_date",
            "actual_return_date",
        ]
        read_only_fields = fields


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "Create borrowing",
            value={
                "book": 1,
                "expected_return_date": "2027-01-15",
            },
            request_only=True,
        ),
    ],
)
class BorrowingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Borrowing
        fields = [
            "book",
            "expected_return_date",
        ]

    def validate_expected_return_date(self, value: date) -> date:
        if value < timezone.localdate():
            raise serializers.ValidationError(
                "Expected return date cannot be in the past.",
            )

        return value

    def create(self, validated_data):
        with transaction.atomic():
            book = validated_data["book"]
            updated = Book.objects.filter(
                pk=book.pk,
                inventory__gt=0,
            ).update(
                inventory=F("inventory") - 1,
            )
            if updated == 0:
                raise serializers.ValidationError({"book": "Book is out of stock."})
            return super().create(validated_data)
