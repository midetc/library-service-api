from rest_framework.routers import DefaultRouter

from books.views import BookViewSet
from borrowings.views import BorrowingViewSet

app_name = "books"

router = DefaultRouter()
router.register("", BookViewSet, basename="book")
router.register("", BorrowingViewSet, basename="borrowing")
urlpatterns = router.urls