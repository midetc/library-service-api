from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from books.models import Book
from borrowings.models import Borrowing

User = get_user_model()


class BorrowingModelTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="user@gmail.com",
            password="strong_password_123",
        )

        cls.book = Book.objects.create(
            title="Harry Potter",
            author="J. K. Rowling",
            cover="HARD",
            inventory=10,
            daily_fee="5.00",
        )

    def setUp(self):
        self.today = timezone.localdate()

    def test_expected_return_date_cannot_be_before_borrow_date(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Borrowing.objects.create(
                    user=self.user,
                    book=self.book,
                    expected_return_date=self.today - timedelta(days=1),
                )

        self.assertEqual(Borrowing.objects.count(), 0)

    def test_expected_return_date_can_equal_borrow_date(self):
        borrowing = Borrowing.objects.create(
            user=self.user,
            book=self.book,
            expected_return_date=self.today,
        )

        borrowing.refresh_from_db()

        self.assertEqual(
            borrowing.expected_return_date,
            borrowing.borrow_date,
        )

    def test_expected_return_date_can_be_after_borrow_date(self):
        borrowing = Borrowing.objects.create(
            user=self.user,
            book=self.book,
            expected_return_date=self.today + timedelta(days=1),
        )

        borrowing.refresh_from_db()

        self.assertGreater(
            borrowing.expected_return_date,
            borrowing.borrow_date,
        )

    def test_actual_return_date_cannot_be_before_borrow_date(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Borrowing.objects.create(
                    user=self.user,
                    book=self.book,
                    expected_return_date=self.today + timedelta(days=1),
                    actual_return_date=self.today - timedelta(days=1),
                )

        self.assertEqual(Borrowing.objects.count(), 0)

    def test_actual_return_date_can_equal_borrow_date(self):
        borrowing = Borrowing.objects.create(
            user=self.user,
            book=self.book,
            expected_return_date=self.today + timedelta(days=1),
            actual_return_date=self.today,
        )

        borrowing.refresh_from_db()

        self.assertEqual(
            borrowing.actual_return_date,
            borrowing.borrow_date,
        )

    def test_actual_return_date_can_be_after_borrow_date(self):
        borrowing = Borrowing.objects.create(
            user=self.user,
            book=self.book,
            expected_return_date=self.today + timedelta(days=2),
        )

        Borrowing.objects.filter(pk=borrowing.pk).update(
            borrow_date=self.today - timedelta(days=1),
            actual_return_date=self.today,
        )

        borrowing.refresh_from_db()

        self.assertGreater(
            borrowing.actual_return_date,
            borrowing.borrow_date,
        )

    def test_actual_return_date_can_be_null(self):
        borrowing = Borrowing.objects.create(
            user=self.user,
            book=self.book,
            expected_return_date=self.today + timedelta(days=1),
        )

        borrowing.refresh_from_db()

        self.assertIsNone(borrowing.actual_return_date)
