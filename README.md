# Library Service API

A RESTful API for managing a library, including books,
users, and borrowings. Built with Django REST Framework.

## Features

- User registration and JWT authentication.
- User profile management.
- Books CRUD operations.
- Role-based access control.
- Book borrowing and returning.
- Automatic book inventory management.
- Protection against double returns and overselling.
- Atomic database transactions.
- Interactive Swagger API documentation.
- Automated API and business logic tests.

## Tech Stack

- Python
- Django
- Django REST Framework
- Simple JWT
- drf-spectacular
- SQLite
- uv
- Coverage.py

## Installation

Clone the repository:

```bash
git clone <repository-url>
cd library-service-api
```

Install dependencies:

```bash
uv sync
```

Create a `.env` file based on `.env.sample`
and configure the environment variables.

Apply database migrations:

```bash
uv run python manage.py migrate
```

Create a superuser:

```bash
uv run python manage.py createsuperuser
```

Start the development server:

```bash
uv run python manage.py runserver
```

The API will be available at:

http://127.0.0.1:8000/

## API Endpoints

### Users

| Method    | Endpoint                    | Description           |
|-----------|-----------------------------|-----------------------|
| POST      | `/api/users/`               | Register a user       |
| POST      | `/api/users/token/`         | Obtain JWT tokens     |
| POST      | `/api/users/token/refresh/` | Refresh access token  |
| GET       | `/api/users/me/`            | Retrieve user profile |
| PUT/PATCH | `/api/users/me/`            | Update user profile   |

### Books

| Method    | Endpoint           | Description     |
|-----------|--------------------|-----------------|
| GET       | `/api/books/`      | List books      |
| GET       | `/api/books/{id}/` | Retrieve a book |
| POST      | `/api/books/`      | Create a book   |
| PUT/PATCH | `/api/books/{id}/` | Update a book   |
| DELETE    | `/api/books/{id}/` | Delete a book   |

### Borrowings

| Method | Endpoint                       | Description          |
|--------|--------------------------------|----------------------|
| GET    | `/api/borrowings/`             | List borrowings      |
| GET    | `/api/borrowings/{id}/`        | Retrieve a borrowing |
| POST   | `/api/borrowings/`             | Create a borrowing   |
| POST   | `/api/borrowings/{id}/return/` | Return a book        |

## Permissions

| Operation             | Anonymous | User | Admin |
|-----------------------|-----------|------|-------|
| View books            | Yes       | Yes  | Yes   |
| Manage books          | No        | No   | Yes   |
| Create borrowings     | No        | Yes  | Yes   |
| View own borrowings   | No        | Yes  | Yes   |
| View all borrowings   | No        | No   | Yes   |
| Return own borrowings | No        | Yes  | Yes   |
| Return any borrowing  | No        | No   | Yes   |

## Authentication

The API uses JWT authentication.

Include the access token in the Authorization header:

```http
Authorization: Bearer <access_token>
```

## Business Logic

### Borrowing a Book

- Only authenticated users can borrow books.
- The expected return date cannot be in the past.
- A book must have at least one available copy.
- Inventory is decreased by one after successful borrowing.
- The borrowing is automatically assigned to the current user.

### Returning a Book

- Users can return their own borrowings.
- Administrators can return any borrowing.
- The actual return date is automatically set.
- Book inventory is increased by one.
- A borrowing cannot be returned twice.

### Data Integrity and Concurrency

The application uses:

- Atomic database transactions to prevent partial updates.
- Conditional database updates to prevent overselling
  and concurrent double returns.
- Django F expressions to avoid lost inventory updates.
- Database constraints to enforce valid borrowing dates.
- Protected foreign keys to preserve borrowing history.

## API Documentation

Interactive API documentation is available through Swagger UI.

- Swagger UI: `/api/doc/swagger/`
- OpenAPI schema: `/api/schema/`

Validate the OpenAPI schema:

```bash
uv run python manage.py spectacular --validate
```

## Testing

Run all tests:

```bash
uv run python manage.py test
```

Run tests with coverage:

```bash
uv run coverage run --source=users,books,borrowings,common manage.py test
uv run coverage report -m
```

Generate an HTML coverage report:

```bash
uv run coverage html
```

The test suite covers:

- User registration and authentication permissions.
- Books CRUD operations.
- Role-based access control.
- Borrowing creation and validation.
- Inventory management.
- Book returns and double return prevention.
- Transaction rollback.
- N+1 query prevention.

## Project Structure

```text
library-service-api/
├── books/
├── borrowings/
├── users/
├── common/
├── config/
├── .env.sample
├── manage.py
├── pyproject.toml
├── uv.lock
└── README.md
```

## Development Workflow

The project follows GitHub Flow:

- Feature branches for individual tasks.
- Pull requests for merging changes into main.
- Trello for task management.
- Automated tests before merging changes.

## Project Status

The core library management functionality is implemented.
The project focuses on REST API development, database
consistency, access control, and automated testing.