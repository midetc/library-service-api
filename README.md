# Library Service API

A REST API for managing library inventory, users, and book borrowings.

## Project Status

Under development.

## Tech Stack

- Python 3.12
- Django
- Django REST Framework
- uv

## Getting Started

### 1. Clone the repository

```bash
git clone <repository-url>
cd library-service-api
```

### 2. Install dependencies

```bash
uv sync --locked
```

### 3. Configure environment variables

Create a `.env` file based on `.env.sample` and provide your own configuration values.

### 4. Run the development server

```bash
uv run python manage.py runserver
```

The development server is available at `http://127.0.0.1:8000/`.

Database migrations will be configured after the custom user model is implemented.