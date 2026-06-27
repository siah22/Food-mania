"""
Run this once after migrations to create the first admin:
  python setup_admin.py
"""
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth.models import User
from restaurant.models import UserProfile

username = 'admin'
password = 'admin123'
email = 'admin@foodmania.co.tz'

if not User.objects.filter(username=username).exists():
    user = User.objects.create_superuser(username=username, email=email, password=password)
    user.first_name = 'Admin'
    user.last_name = 'FoodMania'
    user.save()
    # Update or create profile with admin role
    UserProfile.objects.update_or_create(user=user, defaults={'role': 'admin'})
    print(f"✅ Admin created — username: {username} | password: {password}")
else:
    user = User.objects.get(username=username)
    UserProfile.objects.update_or_create(user=user, defaults={'role': 'admin'})
    print(f"✅ Admin already exists — profile updated to admin role")
