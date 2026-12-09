from rest_framework.routers import DefaultRouter

from borrowings.views import BorrowingViewSet

app_name = "books"

router = DefaultRouter()
router.register("", BorrowingViewSet, basename="borrowing")
urlpatterns = router.urls
