from rest_framework import serializers

from books.models import Book


from drf_spectacular.utils import (
    OpenApiExample,
    extend_schema_serializer,
)
from rest_framework import serializers

from books.models import Book


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "Book example",
            value={
                "title": "Clean Code",
                "author": "Robert C. Martin",
                "cover": "HARD",
                "inventory": 10,
                "daily_fee": "5.00",
            },
            request_only=True,
        ),
        OpenApiExample(
            "Book response",
            value={
                "id": 1,
                "title": "Clean Code",
                "author": "Robert C. Martin",
                "cover": "HARD",
                "inventory": 10,
                "daily_fee": "5.00",
            },
            response_only=True,
        ),
    ]
)
class BookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = [
            "id",
            "title",
            "author",
            "cover",
            "inventory",
            "daily_fee",
        ]