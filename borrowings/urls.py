from borrowings.views import BorrowingListRetrieveView

app_name = "borrowings"

urlpatterns = ["", BorrowingListRetrieveView.as_view(), "borrowings"]
