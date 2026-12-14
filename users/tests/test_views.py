from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


class RegistrationViewTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="name1@gmail.com",
            password="strong_password_123",
        )
        cls.registration_url = reverse("users:register")

    def test_success_registration_with_correct_data_and_hashable_password(self):
        raw_password = "strong_password_123"
        response = self.client.post(
            self.registration_url,
            data={"email": "name2@gmail.com", "password": raw_password},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        user = User.objects.filter(email="name2@gmail.com").first()
        self.assertIsNotNone(user, "User does not exist in the database")

        self.assertTrue(user.check_password(raw_password))
        self.assertNotIn("password", response.json())

    def test_registration_with_incorrect_email(self):
        response = self.client.post(
            self.registration_url,
            data={
                "email": "q",
                "password": "strong_password_123",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.json())
        self.assertFalse(
            User.objects.filter(email="q").exists(),
        )

    def test_registration_with_incorrect_password(self):
        response = self.client.post(
            self.registration_url,
            data={
                "email": "name3@gmail.com",
                "password": "123",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.json())

    def test_registration_with_existing_email(self):
        response = self.client.post(
            self.registration_url,
            data={
                "email": "name1@gmail.com",
                "password": "strong_password_123",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.json())

    def test_user_cannot_be_staff_and_superuser(self):
        self.client.post(
            self.registration_url,
            data={
                "email": "name5@gmail.com",
                "password": "strong_password_123",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        user = User.objects.get(email="name5@gmail.com")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)


class UserAuthEndpointsTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.password = "strong_password_123"
        cls.user = User.objects.create_user(
            email="auth-user@gmail.com",
            password=cls.password,
        )
        cls.token_url = reverse("users:token_obtain_pair")
        cls.refresh_url = reverse("users:token_refresh")
        cls.me_url = reverse("users:me")

    def setUp(self):
        self.client = APIClient()

    def test_token_and_refresh_endpoints(self):
        token_response = self.client.post(
            self.token_url,
            {"email": self.user.email, "password": self.password},
        )

        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", token_response.data)
        self.assertIn("refresh", token_response.data)

        refresh_response = self.client.post(
            self.refresh_url,
            {"refresh": token_response.data["refresh"]},
        )

        self.assertEqual(refresh_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_response.data)

    def test_me_requires_authorize_header(self):
        access = str(RefreshToken.for_user(self.user).access_token)

        anonymous = self.client.get(self.me_url)
        self.assertEqual(anonymous.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        rejected = self.client.get(self.me_url)
        self.assertEqual(rejected.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials(HTTP_AUTHORIZE=f"Bearer {access}")
        response = self.client.get(self.me_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], self.user.email)
