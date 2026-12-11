from django.db import transaction
from django.db.models import QuerySet, F, ProtectedError
from django.utils import timezone
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    OpenApiResponse,
    OpenApiExample,
)
from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from books.models import Book
from borrowings.models import Borrowing
from borrowings.serializers import BorrowingSerializer, BorrowingCreateSerializer


@extend_schema_view(
    create=extend_schema(
        summary="Create a borrowing",
        description=(
                "Create a borrowing for the authenticated user. "
                "The book must be available in stock. "
                "The expected return date cannot be in the past. "
                "Upon successful creation, the book inventory "
                "is decreased by one."
        ),
        request=BorrowingCreateSerializer,
        responses={
            201: BorrowingSerializer,
            400: OpenApiResponse(
                description=(
                        "Invalid book ID, unavailable book, "
                        "or invalid expected return date."
                ),
                examples=[
                    OpenApiExample(
                        "Book is out of stock",
                        value={
                            "book": [
                                "Book is out of stock.",
                            ],
                        },
                        response_only=True,
                    ),
                    OpenApiExample(
                        "Invalid return date",
                        value={
                            "expected_return_date": [
                                "Expected return date cannot be in the past.",
                            ],
                        },
                        response_only=True,
                    ),
                    OpenApiExample(
                        "Book does not exist",
                        value={
                            "book": [
                                'Invalid pk "999" - object does not exist.',
                            ],
                        },
                        response_only=True,
                    ),
                ],
            ),
            401: OpenApiResponse(
                description="Authentication credentials were not provided.",
            ),
        },
    ),
    return_borrowing=extend_schema(
        summary="Return a borrowing",
        description=(
                "Return a previously borrowed book. "
                "Regular users can return only their own borrowings, "
                "while administrators can return any borrowing. "
                "Upon successful return, the actual return date is set "
                "to the current date and the book inventory is increased by one. "
                "A borrowing cannot be returned twice."
        ),
        request=None,
        responses={
            200: BorrowingSerializer,
            400: OpenApiResponse(
                description="The borrowing has already been returned.",
                examples=[
                    OpenApiExample(
                        "Borrowing already returned",
                        value={
                            "detail": "Borrowing already returned.",
                        },
                        response_only=True,
                    ),
                ],
            ),
            401: OpenApiResponse(
                description="Authentication required.",
            ),
            404: OpenApiResponse(
                description=("Borrowing does not exist or belongs " "to another user."),
            ),
        },
    ),
)
class BorrowingViewSet(
    mixins.CreateModelMixin,
    viewsets.ReadOnlyModelViewSet,
):
    queryset = Borrowing.objects.select_related("book")

    def get_queryset(self) -> QuerySet:
        queryset = super().get_queryset()

        if not self.request.user.is_staff:
            queryset = queryset.filter(user=self.request.user)

        return queryset

    def get_serializer_class(self):
        if self.action == "create":
            return BorrowingCreateSerializer

        return BorrowingSerializer

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError({
                "detail": "Cannot delete a book with existing borrowings."
            })

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        serializer.instance.book.refresh_from_db()
        response_serializer = BorrowingSerializer(
            serializer.instance,
            context=self.get_serializer_context(),
        )
        headers = self.get_success_headers(serializer.data)
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )

    @action(
        detail=True,
        methods=["post"],
        url_path="return",
    )
    def return_borrowing(self, request, pk=None):
        borrowing = self.get_object()

        with transaction.atomic():

            updated = Borrowing.objects.filter(
                pk=borrowing.pk,
                actual_return_date__isnull=True,
            ).update(
                actual_return_date=timezone.localdate(),
            )
            if updated == 0:
                raise ValidationError({"detail": "Borrowing already returned."})
            Book.objects.filter(
                pk=borrowing.book_id,
            ).update(
                inventory=F("inventory") + 1,
            )
            borrowing.refresh_from_db()

            response_data = self.get_serializer(borrowing).data
        return Response(response_data, status=status.HTTP_200_OK)
