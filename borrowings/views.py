from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema_view, extend_schema, OpenApiResponse
from rest_framework import viewsets, mixins, status
from rest_framework.response import Response

from borrowings.models import Borrowing
from borrowings.serializers import BorrowingSerializer, BorrowingCreateSerializer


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

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        serializer.instance.book.refresh_from_db()
        response_serializer = BorrowingSerializer(
            serializer.instance,
            context=self.get_serializer_context(), )
        headers = self.get_success_headers(serializer.data)
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )
