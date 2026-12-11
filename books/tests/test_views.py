from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from books.models import Book
from books.serializers import BookSerializer

User = get_user_model()

BOOK_LIST_URL = reverse("books:book-list")


def detail_url(book_id):
    return reverse("books:book-detail", args=[book_id])


class BookModelViewSetTest(TestCase):

    def setUp(self):
        self.client = APIClient()

    @classmethod
    def setUpTestData(cls) -> None:
        cls.admin = User.objects.create_user(
            email="admin@admin.com",
            password="admin",
            is_staff=True,
        )

        cls.user = User.objects.create_user(
            email="user@user.com",
            password="user",
        )

        cls.book1 = Book.objects.create(
            title="Harry Potter",
            author="J. K. Rowling",
            cover="HARD",
            inventory=10,
            daily_fee="5.00",
        )

        cls.book2 = Book.objects.create(
            title="Harry Potter 2",
            author="J. K. Rowling",
            cover="HARD",
            inventory=9,
            daily_fee="6.00",
        )

    def test_list_books(self):
        response = self.client.get(BOOK_LIST_URL)
        books = BookSerializer(
            [self.book1, self.book2],
            many=True,
        ).data

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertCountEqual(response.data, books)

    def test_retrieve_book(self):
        response = self.client.get(detail_url(self.book1.id))
        serializer = BookSerializer(instance=self.book1)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(serializer.data, response.data)

    def test_retrieve_nonexistent_book(self):
        response = self.client.get(detail_url(999))

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_admin_can_create_book(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            BOOK_LIST_URL,
            {
                "title": "New Book",
                "author": "New Author",
                "cover": "HARD",
                "inventory": 10,
                "daily_fee": "5.00",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Book.objects.count(), 3)

        book = Book.objects.get(id=response.data["id"])

        self.assertEqual(book.title, "New Book")
        self.assertEqual(book.inventory, 10)

    def test_admin_can_partial_update_book(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            detail_url(self.book1.id),
            {
                "title": "Updated Book",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Updated Book")

        self.book1.refresh_from_db()

        self.assertEqual(self.book1.title, "Updated Book")
        self.assertEqual(self.book1.inventory, 10)
        self.assertEqual(self.book1.author, "J. K. Rowling")

    def test_admin_can_update_book(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.put(
            detail_url(self.book1.id),
            {
                "title": "Fully Updated Book",
                "author": "Updated Author",
                "cover": "SOFT",
                "inventory": 90,
                "daily_fee": "6.00",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Fully Updated Book")

        self.book1.refresh_from_db()

        self.assertEqual(self.book1.title, "Fully Updated Book")
        self.assertEqual(self.book1.inventory, 90)
        self.assertEqual(self.book1.author, "Updated Author")
        self.assertEqual(self.book1.daily_fee, Decimal("6.00"))
        self.assertEqual(self.book1.cover, "SOFT")

    def test_admin_can_delete_book(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.delete(
            detail_url(self.book1.id),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Book.objects.filter(id=self.book1.id).exists(),
        )

    def test_anonymous_cannot_create_book(self):
        response = self.client.post(
            BOOK_LIST_URL,
            {
                "title": "New Book",
                "author": "New Author",
                "cover": "HARD",
                "inventory": 10,
                "daily_fee": "5.00",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_anonymous_cannot_update_book(self):
        response = self.client.patch(
            detail_url(self.book1.id),
            {
                "title": "Updated Book",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.book1.refresh_from_db()
        self.assertEqual(self.book1.title, "Harry Potter")
        self.assertEqual(Book.objects.count(), 2)

    def test_anonymous_cannot_delete_book(self):
        response = self.client.delete(
            detail_url(self.book1.id),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(Book.objects.count(), 2)
        self.assertTrue(Book.objects.filter(id=self.book1.id).exists())

    def test_regular_user_cannot_create_book(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            BOOK_LIST_URL,
            {
                "title": "New Book",
                "author": "New Author",
                "cover": "HARD",
                "inventory": 10,
                "daily_fee": "5.00",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(Book.objects.count(), 2)

    def test_regular_user_cannot_partial_update_book(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            detail_url(self.book1.id),
            {
                "title": "Updated Book",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.book1.refresh_from_db()
        self.assertEqual(self.book1.title, "Harry Potter")

    def test_regular_user_cannot_update_book(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.put(
            detail_url(self.book1.id),
            {
                "title": "Updated Book",
                "author": "Updated Author",
                "cover": "SOFT",
                "inventory": 10,
                "daily_fee": "5.00",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.book1.refresh_from_db()
        self.assertEqual(self.book1.title, "Harry Potter")

    def test_regular_user_cannot_delete_book(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.delete(
            detail_url(self.book1.id),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(Book.objects.count(), 2)
        self.assertTrue(Book.objects.filter(id=self.book1.id).exists())

    def test_create_book_with_negative_inventory(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            BOOK_LIST_URL,
            {
                "title": "New Book",
                "author": "New Author",
                "cover": "HARD",
                "inventory": -10,
                "daily_fee": "5.00",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("inventory", response.data)
        self.assertEqual(Book.objects.count(), 2)

    def test_create_book_with_invalid_daily_fee(self):
        self.client.force_authenticate(user=self.admin)

        for invalid_fee in ["0.00", "-0.01"]:
            with self.subTest(daily_fee=invalid_fee):
                response = self.client.post(
                    BOOK_LIST_URL,
                    {
                        "title": "New Book",
                        "author": "New Author",
                        "cover": "HARD",
                        "inventory": 10,
                        "daily_fee": invalid_fee,
                    },
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn("daily_fee", response.data)
                self.assertEqual(Book.objects.count(), 2)

    def test_create_book_with_invalid_cover(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            BOOK_LIST_URL,
            {
                "title": "New Book",
                "author": "New Author",
                "cover": "FAKE",
                "inventory": 10,
                "daily_fee": "10.00",
            },
        )
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("cover", response.data)
        self.assertEqual(Book.objects.count(), 2)
