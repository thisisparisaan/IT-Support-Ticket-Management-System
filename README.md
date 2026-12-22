# IT Support Ticket Management System

A full-stack IT support ticket management application built with Django and Django REST Framework. It provides separate workflows for customers, support experts, and administrators through a server-rendered web interface and a JWT-authenticated REST API.

## Features

- Role-based accounts: customer, expert, and admin
- Customer ticket creation and tracking
- Ticket assignment and status updates
- Ticket comments and conversation history
- IT support category management
- Seeded IT support categories
- Django web interface with English and Persian language support
- REST API with JWT authentication
- Role-aware API permissions
- PostgreSQL database support

## Technology Stack

- Python 3.13
- Django 6.1
- Django REST Framework
- Simple JWT
- PostgreSQL
- HTML, CSS, and Django templates

## User Roles

### Customer

- Register for an account
- Create support tickets
- View only their own tickets
- Add comments to their tickets

### Expert

- View assigned tickets
- Update ticket status
- Add comments to assigned tickets

### Administrator

- View all tickets
- Assign tickets to experts
- Update ticket status
- Manage ticket categories

## Screenshots

### Dashboard
![Ticket dashboard showing sample support tickets](screenshots/MainDash.png)

### Ticket Details
![Ticket details with status and comments](screenshots/TicketCreation.png)

### Admin Response
![Admin view of the ticket](screenshots/AdminRes.png)

## Getting Started

### 1. Prerequisites

Install:

- Python 3.13
- PostgreSQL
- Git

### 2. Clone the Repository

```bash
git clone https://github.com/thisisparisaan/IT-Support-Ticket-Management-System.git
cd IT-Support-Ticket-Management-System
```

### 3. Create and Activate a Virtual Environment

Windows:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Create a PostgreSQL Database

Create a PostgreSQL database and a database user with permission to access it.

For example:

```sql
CREATE DATABASE ticket_management;
CREATE USER ticket_user WITH PASSWORD 'change-this-password';
GRANT ALL PRIVILEGES ON DATABASE ticket_management TO ticket_user;
```

### 6. Configure Environment Variables

Copy the example environment file:

Windows:

```powershell
Copy-Item .env.example .env
```

macOS/Linux:

```bash
cp .env.example .env
```

Update `.env` with your values:

```dotenv
SECRET_KEY=generate-a-unique-secret-key
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
DB_NAME=ticket_management
DB_USER=ticket_user
DB_PASSWORD=change-this-password
DB_HOST=localhost
DB_PORT=5432
```

Generate a Django secret key in Python:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 7. Apply Database Migrations

```bash
python manage.py migrate
```

The category migration automatically creates the default IT support categories.

### 8. Create an Administrator

```bash
python manage.py createsuperuser
```

Set the role to `ADMIN` from the Django admin page if needed.

### 9. Start the Development Server

```bash
python manage.py runserver
```

Open:

- Application: http://127.0.0.1:8000/
- Login: http://127.0.0.1:8000/login/
- Django admin: http://127.0.0.1:8000/admin/

## Running Tests

```bash
python manage.py test
```

## REST API

The API uses JWT authentication. Obtain an access and refresh token from:

```text
POST /api/token/
```

Include the access token in protected requests:

```text
Authorization: Bearer <access-token>
```

Refresh an access token from:

```text
POST /api/token/refresh/
```

### Main API Routes

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/register/` | Register a customer account |
| POST | `/api/token/` | Obtain JWT tokens |
| POST | `/api/token/refresh/` | Refresh a JWT access token |
| GET, POST | `/api/tickets/` | List or create tickets |
| GET, PATCH, DELETE | `/api/tickets/<id>/` | Retrieve, update, or delete a ticket |
| GET, POST | `/api/categories/` | List or create categories |
| GET, PATCH, DELETE | `/api/categories/<id>/` | Retrieve, update, or delete a category |
| GET, POST | `/api/tickets/<ticket_id>/comments/` | List or add ticket comments |

## Project Structure

```text
accounts/       Custom user model and account API
config/         Django project settings and URL configuration
support/        Ticket comments
tickets/        Ticket and category models, API, permissions, and migrations
web/            Server-rendered interface and web views
manage.py       Django management entry point
requirements.txt
.env.example
```

## Environment and Security

- Never commit `.env` or real database credentials.
- Use a strong, unique `SECRET_KEY`.
- Set `DEBUG=False` in production.
- Add production domains to `ALLOWED_HOSTS`.
- Change the example database password before use.


