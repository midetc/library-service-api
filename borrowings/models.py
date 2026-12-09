from django.db import models
from django.conf import settings

class Borrowing(models.Model):
    book = models.ForeignKey(
        "books.Book",
        on_delete=models.PROTECT,
        related_name="borrowings"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="borrowings"
    )
    borrow_date = models.DateField(auto_now_add=True)
    expected_return_date = models.DateField()
    actual_return_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return (
            f"Borrowing #{self.pk} "
            f"(user_id={self.user_id}, book_id={self.book_id})"
        )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    expected_return_date__gte=models.F("borrow_date")
                ),
                name="borrowing_valid_expected_return_date",
            ),
            models.CheckConstraint(
                condition=(
                        models.Q(actual_return_date__isnull=True)
                        | models.Q(
                    actual_return_date__gte=models.F("borrow_date")
                )
                ),
                name="borrowing_valid_actual_return_date",
            ),
        ]