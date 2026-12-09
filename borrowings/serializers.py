from drf_spectacular.utils import (
    OpenApiExample,
    extend_schema_serializer,
)
from rest_framework import serializers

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
