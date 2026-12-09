from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema_view, extend_schema, OpenApiResponse
from rest_framework import viewsets

from borrowings.models import Borrowing
from borrowings.serializers import BorrowingSerializer


@extend_schema_view(
    list=extend_schema(
        summary="List borrowings",
        description=(
                "Retrieve borrowing records. "
                "Regular users can access only their own borrowings. "
                "Admin users can access all borrowing records."
        ),
        responses={
            200: BorrowingSerializer(many=True),
            401: OpenApiResponse(
                description="Authentication required.",
            ),
        },
    ),
    retrieve=extend_schema(
        summary="Retrieve a borrowing",
        description=(
                "Retrieve a specific borrowing by ID, "
                "including detailed book information. "
                "Regular users can access only their own borrowings. "
                "Admin users can access any borrowing."
        ),
        responses={
            200: BorrowingSerializer,
            401: OpenApiResponse(
                description="Authentication required.",
            ),
            404: OpenApiResponse(
                description="Borrowing not found.",
            ),
        },
    ),
)
class BorrowingViewSet(
    viewsets.ReadOnlyModelViewSet,
):
    serializer_class = BorrowingSerializer
    queryset = Borrowing.objects.select_related("book")

    def get_queryset(self) -> QuerySet:
        queryset = super().get_queryset()

        if not self.request.user.is_staff:
            queryset = queryset.filter(user=self.request.user)

        return queryset
