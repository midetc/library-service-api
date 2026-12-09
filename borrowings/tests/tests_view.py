from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from books.models import Book
from borrowings.models import Borrowing
from borrowings.serializers import BorrowingSerializer

User = get_user_model()

BORROWING_LIST_URL = reverse("borrowings:borrowing-list")


def detail_url(borrowing_id):
    return reverse(
        "borrowings:borrowing-detail",
        args=[borrowing_id],
    )


def create_borrowing(
    user,
    book,
    borrow_date,
    expected_return_date,
    actual_return_date=None,
):
    borrowing = Borrowing.objects.create(
        user=user,
        book=book,
        expected_return_date=timezone.localdate(),
    )

    Borrowing.objects.filter(pk=borrowing.pk).update(
        borrow_date=borrow_date,
        expected_return_date=expected_return_date,
        actual_return_date=actual_return_date,
    )

    borrowing.refresh_from_db()

    return borrowing


class BorrowingViewSetTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user1 = User.objects.create_user(
            email="name11@gmail.com",
            password="strong_password_123",
        )
        cls.user2 = User.objects.create_user(
            email="name12@gmail.com",
            password="strong_password_123",
        )
        cls.admin = User.objects.create_user(
            email="name2@gmail.com",
            password="strong_password_123",
            is_staff=True,
        )

        cls.books = [
            Book.objects.create(
                title=title,
                author="Test Author",
                cover="HARD",
                inventory=10,
                daily_fee="5.00",
            )
            for title in [
                "Harry Potter",
                "The Lord of the Rings",
                "Popkin Hopkin",
            ]
        ]

        today = timezone.localdate()

        cls.borrowings = {}

        for user in [cls.user1, cls.user2]:
            cls.borrowings[user.id] = {
                "overdue": create_borrowing(
                    user=user,
                    book=cls.books[0],
                    borrow_date=today - timedelta(days=7),
                    expected_return_date=today - timedelta(days=2),
                ),
                "active": create_borrowing(
                    user=user,
                    book=cls.books[1],
                    borrow_date=today - timedelta(days=7),
                    expected_return_date=today + timedelta(days=5),
                ),
                "returned": create_borrowing(
                    user=user,
                    book=cls.books[2],
                    borrow_date=today - timedelta(days=7),
                    actual_return_date=today - timedelta(days=3),
                    expected_return_date=today - timedelta(days=1),
                ),
            }

    def setUp(self):
        self.client = APIClient()

    def test_borrowing_list_has_no_n_plus_one(self):
        self.client.force_authenticate(user=self.admin)
        with self.assertNumQueries(1):
            response = self.client.get(BORROWING_LIST_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 6)

    def test_anonymous_cannot_get_borrowing_list(self):
        response = self.client.get(BORROWING_LIST_URL)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_anonymous_cannot_get_borrowing_detail(self):
        borrowing = self.borrowings[self.user1.id]["active"]

        response = self.client.get(detail_url(borrowing.id))

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_regular_user_gets_own_borrowing_list(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.get(BORROWING_LIST_URL)

        serialized = BorrowingSerializer(
            self.borrowings[self.user1.id].values(),
            many=True,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertCountEqual(response.data, serialized.data)

    def test_regular_user_gets_own_borrowing_detail(self):
        self.client.force_authenticate(user=self.user1)

        borrowing = self.borrowings[self.user1.id]["active"]

        response = self.client.get(detail_url(borrowing.id))
        serialized = BorrowingSerializer(borrowing)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(response.data, serialized.data)

    def test_regular_user_cannot_get_another_user_detail(self):
        self.client.force_authenticate(user=self.user1)

        borrowing = self.borrowings[self.user2.id]["active"]

        response = self.client.get(detail_url(borrowing.id))

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_admin_gets_all_borrowings(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(BORROWING_LIST_URL)

        serialized = BorrowingSerializer(
            Borrowing.objects.all(),
            many=True,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertCountEqual(response.data, serialized.data)

    def test_admin_can_retrieve_any_borrowing(self):
        self.client.force_authenticate(user=self.admin)

        for user in [self.user1, self.user2]:
            with self.subTest(user_id=user.id):
                borrowing = self.borrowings[user.id]["active"]

                response = self.client.get(
                    detail_url(borrowing.id),
                )
                serialized = BorrowingSerializer(borrowing)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                )
                self.assertEqual(response.data, serialized.data)

    def test_borrowing_detail_contains_nested_book(self):
        self.client.force_authenticate(user=self.user1)

        borrowing = self.borrowings[self.user1.id]["active"]

        response = self.client.get(detail_url(borrowing.id))

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["book"],
            {
                "id": self.books[1].id,
                "title": self.books[1].title,
                "author": self.books[1].author,
                "cover": self.books[1].cover,
                "inventory": self.books[1].inventory,
                "daily_fee": "5.00",
            },
        )

    def test_user_cannot_get_nonexistent_borrowing_detail(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.get(detail_url(999))

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )
