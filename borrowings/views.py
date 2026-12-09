from django.db.models import QuerySet
from rest_framework import viewsets

from borrowings.models import Borrowing
from borrowings.serializers import BorrowingSerializer


class BorrowingViewSet(
    viewsets.ReadOnlyModelViewSet,
):
    serializer_class = BorrowingSerializer

    def get_queryset(self) -> QuerySet:
        queryset = Borrowing.objects.select_related("book")

        if not self.request.user.is_staff:
            queryset = queryset.filter(user=self.request.user)

        return queryset
