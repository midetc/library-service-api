from datetime import timedelta
from unittest.mock import patch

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


def return_url(borrowing_id):
    return reverse(
        "borrowings:borrowing-return-borrowing",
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

    def test_is_active_true_returns_borrowings_not_returned_yet(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.get(BORROWING_LIST_URL, {"is_active": "true"})

        own = self.borrowings[self.user1.id]
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertCountEqual(
            [item["id"] for item in response.data],
            [own["overdue"].id, own["active"].id],
        )

    def test_is_active_false_returns_returned_borrowings(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(BORROWING_LIST_URL, {"is_active": "false"})

        returned_ids = [
            self.borrowings[user.id]["returned"].id for user in (self.user1, self.user2)
        ]

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertCountEqual(
            [item["id"] for item in response.data],
            returned_ids,
        )

    def test_admin_can_filter_borrowings_by_user_id(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            BORROWING_LIST_URL,
            {"user_id": self.user2.id, "is_active": "true"},
        )

        own = self.borrowings[self.user2.id]
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertCountEqual(
            [item["id"] for item in response.data],
            [own["overdue"].id, own["active"].id],
        )

    def test_regular_user_cannot_filter_borrowings_by_another_user_id(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.get(
            BORROWING_LIST_URL,
            {"user_id": self.user2.id},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertCountEqual(
            [item["id"] for item in response.data],
            [borrowing.id for borrowing in self.borrowings[self.user1.id].values()],
        )

    def test_invalid_borrowing_filters_return_400(self):
        self.client.force_authenticate(user=self.admin)

        invalid_user = self.client.get(BORROWING_LIST_URL, {"user_id": "abc"})
        self.assertEqual(invalid_user.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("user_id", invalid_user.data)

        invalid_active = self.client.get(BORROWING_LIST_URL, {"is_active": "maybe"})
        self.assertEqual(invalid_active.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("is_active", invalid_active.data)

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


class BorrowingCreateTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="name@gmail.com",
            password="strong_password_123",
        )

        cls.books = [
            Book.objects.create(
                title=title,
                author="Test Author",
                cover="HARD",
                inventory=inventory,
                daily_fee="5.00",
            )
            for title, inventory in [
                ("Harry Potter", 10),
                ("The Lord of the Rings", 1),
                ("Popkin Hopkin", 0),
            ]
        ]

    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_user_can_create_borrowing(self):
        book = self.books[0]
        initial_count = Borrowing.objects.count()
        initial_inventory = book.inventory
        expected_return_date = timezone.localdate() + timedelta(days=5)

        response = self.client.post(
            BORROWING_LIST_URL,
            {
                "book": book.id,
                "expected_return_date": expected_return_date,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Borrowing.objects.count(), initial_count + 1)

        borrowing = Borrowing.objects.get(id=response.data["id"])

        self.assertEqual(borrowing.user, self.user)
        self.assertEqual(borrowing.book, book)
        self.assertEqual(
            borrowing.expected_return_date,
            expected_return_date,
        )
        self.assertEqual(borrowing.borrow_date, timezone.localdate())
        self.assertIsNone(borrowing.actual_return_date)

        book.refresh_from_db()

        self.assertEqual(book.inventory, initial_inventory - 1)
        self.assertEqual(
            response.data["book"]["inventory"],
            book.inventory,
        )

    def test_user_can_borrow_last_available_book(self):
        book = self.books[1]
        initial_count = Borrowing.objects.count()

        response = self.client.post(
            BORROWING_LIST_URL,
            {
                "book": book.id,
                "expected_return_date": timezone.localdate() + timedelta(days=5),
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Borrowing.objects.count(), initial_count + 1)

        borrowing = Borrowing.objects.get(id=response.data["id"])

        self.assertEqual(borrowing.book, book)

        book.refresh_from_db()
        self.assertEqual(book.inventory, 0)

    def test_user_cannot_borrow_out_of_stock_book(self):
        book = self.books[2]
        initial_count = Borrowing.objects.count()
        initial_inventory = book.inventory

        response = self.client.post(
            BORROWING_LIST_URL,
            {
                "book": book.id,
                "expected_return_date": timezone.localdate() + timedelta(days=5),
            },
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("book", response.data)
        self.assertEqual(Borrowing.objects.count(), initial_count)

        book.refresh_from_db()
        self.assertEqual(book.inventory, initial_inventory)

    def test_user_cannot_borrow_nonexistent_book(self):
        initial_count = Borrowing.objects.count()

        response = self.client.post(
            BORROWING_LIST_URL,
            {
                "book": 999,
                "expected_return_date": timezone.localdate() + timedelta(days=5),
            },
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("book", response.data)
        self.assertEqual(Borrowing.objects.count(), initial_count)

    def test_expected_return_date_cannot_be_in_past(self):
        book = self.books[0]
        initial_count = Borrowing.objects.count()
        initial_inventory = book.inventory

        response = self.client.post(
            BORROWING_LIST_URL,
            {
                "book": book.id,
                "expected_return_date": timezone.localdate() - timedelta(days=1),
            },
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("expected_return_date", response.data)
        self.assertEqual(Borrowing.objects.count(), initial_count)

        book.refresh_from_db()
        self.assertEqual(book.inventory, initial_inventory)

    def test_expected_return_date_can_be_today(self):
        book = self.books[0]
        today = timezone.localdate()
        initial_count = Borrowing.objects.count()
        initial_inventory = book.inventory

        response = self.client.post(
            BORROWING_LIST_URL,
            {
                "book": book.id,
                "expected_return_date": today,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Borrowing.objects.count(), initial_count + 1)

        borrowing = Borrowing.objects.get(id=response.data["id"])
        self.assertEqual(borrowing.expected_return_date, today)

        book.refresh_from_db()
        self.assertEqual(book.inventory, initial_inventory - 1)

    def test_anonymous_cannot_create_borrowing(self):
        self.client.logout()

        book = self.books[0]
        initial_count = Borrowing.objects.count()
        initial_inventory = book.inventory

        response = self.client.post(
            BORROWING_LIST_URL,
            {
                "book": book.id,
                "expected_return_date": timezone.localdate(),
            },
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(Borrowing.objects.count(), initial_count)

        book.refresh_from_db()
        self.assertEqual(book.inventory, initial_inventory)

    def test_user_cannot_assign_another_borrowing_owner(self):
        user2 = User.objects.create_user(
            email="name2@gmail.com",
            password="strong_password_123",
        )

        response = self.client.post(
            BORROWING_LIST_URL,
            {
                "book": self.books[0].id,
                "user": user2.id,
                "expected_return_date": timezone.localdate(),
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        borrowing = Borrowing.objects.get(id=response.data["id"])

        self.assertEqual(borrowing.user, self.user)
        self.assertEqual(response.data["user"], self.user.id)

    def test_inventory_rollback_on_borrowing_creation_failure(self):
        book = self.books[0]
        initial_inventory = book.inventory
        initial_borrowing_count = Borrowing.objects.count()
        with patch.object(
            Borrowing.objects,
            "create",
            side_effect=RuntimeError("Something went wrong"),
        ):
            with self.assertRaises(RuntimeError):
                self.client.post(
                    BORROWING_LIST_URL,
                    {
                        "book": self.books[0].id,
                        "expected_return_date": timezone.localdate(),
                    },
                )
        self.assertEqual(Borrowing.objects.count(), initial_borrowing_count)

        book.refresh_from_db()
        self.assertEqual(book.inventory, initial_inventory)


class BorrowingReturnTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user1 = User.objects.create_user(
            email="user1@gmail.com",
            password="strong_password_123",
        )
        cls.user2 = User.objects.create_user(
            email="user2@gmail.com",
            password="strong_password_123",
        )
        cls.admin = User.objects.create_user(
            email="admin@gmail.com",
            password="strong_password_123",
            is_staff=True,
        )

        cls.book = Book.objects.create(
            title="Harry Potter",
            author="J. K. Rowling",
            cover="HARD",
            inventory=8,
            daily_fee="5.00",
        )

        today = timezone.localdate()

        cls.borrowing1 = create_borrowing(
            user=cls.user1,
            book=cls.book,
            borrow_date=today - timedelta(days=3),
            expected_return_date=today + timedelta(days=4),
        )

        cls.borrowing2 = create_borrowing(
            user=cls.user2,
            book=cls.book,
            borrow_date=today - timedelta(days=7),
            expected_return_date=today - timedelta(days=2),
        )

    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=self.user1)

    def test_user_cannot_return_another_user_borrowing(self):
        initial_inventory = self.book.inventory

        response = self.client.post(
            return_url(self.borrowing2.id),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.borrowing2.refresh_from_db()
        self.book.refresh_from_db()

        self.assertIsNone(self.borrowing2.actual_return_date)
        self.assertEqual(self.book.inventory, initial_inventory)

    def test_admin_can_return_any_borrowing(self):
        self.client.force_authenticate(user=self.admin)

        initial_inventory = self.book.inventory

        response = self.client.post(
            return_url(self.borrowing2.id),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.borrowing2.refresh_from_db()
        self.book.refresh_from_db()

        self.assertEqual(
            self.borrowing2.actual_return_date,
            timezone.localdate(),
        )
        self.assertEqual(
            self.book.inventory,
            initial_inventory + 1,
        )

    def test_anonymous_cannot_return_borrowing(self):
        self.client.logout()

        initial_inventory = self.book.inventory

        response = self.client.post(
            return_url(self.borrowing1.id),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.borrowing1.refresh_from_db()
        self.book.refresh_from_db()

        self.assertIsNone(self.borrowing1.actual_return_date)
        self.assertEqual(self.book.inventory, initial_inventory)

    def test_user_cannot_return_nonexistent_borrowing(self):
        initial_inventory = self.book.inventory
        initial_count = Borrowing.objects.count()

        response = self.client.post(return_url(999))

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.book.refresh_from_db()

        self.assertEqual(self.book.inventory, initial_inventory)
        self.assertEqual(Borrowing.objects.count(), initial_count)

    def test_user_can_return_own_borrowing(self):
        initial_inventory = self.book.inventory
        initial_count = Borrowing.objects.count()
        response = self.client.post(return_url(self.borrowing1.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.borrowing1.refresh_from_db()
        self.book.refresh_from_db()

        self.assertEqual(self.borrowing1.actual_return_date, timezone.localdate())
        self.assertEqual(self.book.inventory, initial_inventory + 1)
        self.assertEqual(Borrowing.objects.count(), initial_count)
        self.assertEqual(response.data["id"], self.borrowing1.id)

        self.assertEqual(
            response.data["actual_return_date"],
            self.borrowing1.actual_return_date.isoformat(),
        )

        self.assertEqual(
            response.data["book"]["inventory"],
            self.book.inventory,
        )
        self.borrowing2.refresh_from_db()
        self.assertIsNone(self.borrowing2.actual_return_date)

    def test_user_cannot_return_borrowing_twice(self):
        initial_inventory = self.book.inventory
        initial_count = Borrowing.objects.count()

        url = return_url(self.borrowing1.id)

        first_response = self.client.post(url)
        self.assertEqual(first_response.status_code, status.HTTP_200_OK)

        self.borrowing1.refresh_from_db()
        self.book.refresh_from_db()

        first_return_date = self.borrowing1.actual_return_date

        self.assertEqual(first_return_date, timezone.localdate())
        self.assertEqual(self.book.inventory, initial_inventory + 1)

        second_response = self.client.post(url)

        self.assertEqual(
            second_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            second_response.data["detail"],
            "Borrowing already returned.",
        )

        self.borrowing1.refresh_from_db()
        self.book.refresh_from_db()

        self.assertEqual(self.book.inventory, initial_inventory + 1)
        self.assertEqual(
            self.borrowing1.actual_return_date,
            first_return_date,
        )
        self.assertEqual(Borrowing.objects.count(), initial_count)

    def test_return_rollback_on_inventory_update_failure(self):
        initial_inventory = self.book.inventory
        initial_count = Borrowing.objects.count()

        with patch.object(Book.objects, "filter") as mocked_filter:
            mocked_filter.return_value.update.side_effect = RuntimeError(
                "Inventory update failed",
            )

            with self.assertRaisesRegex(
                RuntimeError,
                "Inventory update failed",
            ):
                self.client.post(return_url(self.borrowing1.id))

            mocked_filter.assert_called_once_with(
                pk=self.book.id,
            )
            mocked_filter.return_value.update.assert_called_once()

        self.borrowing1.refresh_from_db()
        self.book.refresh_from_db()

        self.assertIsNone(self.borrowing1.actual_return_date)
        self.assertEqual(self.book.inventory, initial_inventory)
        self.assertEqual(Borrowing.objects.count(), initial_count)
