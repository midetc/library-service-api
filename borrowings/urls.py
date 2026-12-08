from rest_framework.routers import DefaultRouter

from books.views import BookViewSet

app_name = "borrowings"

router = DefaultRouter()
router.register("", BookViewSet, basename="book")

urlpatterns = router.urls