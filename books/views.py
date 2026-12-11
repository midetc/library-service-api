from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    OpenApiResponse,
)
from rest_framework import viewsets

from books.models import Book
from books.serializers import BookSerializer
from common.permissions import IsAdminOrReadOnly


@extend_schema_view(
    list=extend_schema(
        summary="List books",
        description="Retrieve all available book records. Public access.",
        responses={200: BookSerializer(many=True)},
    ),
    retrieve=extend_schema(
        summary="Retrieve a book",
        description="Retrieve a specific book by ID. Public access.",
        responses={
            200: BookSerializer,
            404: OpenApiResponse(description="Book not found."),
        },
    ),
    create=extend_schema(
        summary="Create a book",
        description="Create a new book. Admin access only.",
        responses={
            201: BookSerializer,
            400: OpenApiResponse(description="Invalid input data."),
            401: OpenApiResponse(description="Authentication required."),
            403: OpenApiResponse(description="Permission denied."),
        },
    ),
    update=extend_schema(
        summary="Update a book",
        description="Update all writable book fields. Admin access only.",
        responses={
            200: BookSerializer,
            400: OpenApiResponse(description="Invalid input data."),
            401: OpenApiResponse(description="Authentication required."),
            403: OpenApiResponse(description="Permission denied."),
            404: OpenApiResponse(description="Book not found."),
        },
    ),
    partial_update=extend_schema(
        summary="Partially update a book",
        description="Update selected book fields. Admin access only.",
        responses={
            200: BookSerializer,
            400: OpenApiResponse(description="Invalid input data."),
            401: OpenApiResponse(description="Authentication required."),
            403: OpenApiResponse(description="Permission denied."),
            404: OpenApiResponse(description="Book not found."),
        },
    ),
    destroy=extend_schema(
        summary="Delete a book",
        description="Delete a book by ID. Admin access only.",
        responses={
            204: OpenApiResponse(description="Book deleted successfully."),
            401: OpenApiResponse(description="Authentication required."),
            403: OpenApiResponse(description="Permission denied."),
            404: OpenApiResponse(description="Book not found."),
        },
    ),
)
class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    permission_classes = [IsAdminOrReadOnly]
