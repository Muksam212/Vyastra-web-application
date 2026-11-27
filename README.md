# Vystra Django Templates

Django-ready conversion of the Vystra COD fashion website.

## Includes
- `{% extends %}` and `{% block %}` template inheritance
- `{% include %}` for navbar, footer, cart drawer and product cards
- Django Register, Login and Logout
- CSRF-protected authentication forms
- Django admin/product model foundation
- Fashion-only catalogue
- COD checkout page protected with `@login_required`
- Post Office delivery wording
- Existing Vystra CSS/JS UI

## Setup

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ and add Fashion products at http://127.0.0.1:8000/admin/.

Note: the current cart/order interaction is still client-side JavaScript. For production, create Django Cart/Order/OrderItem models and save COD orders server-side.
