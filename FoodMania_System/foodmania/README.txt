===================================================
  THE FOOD MANIA — Restaurant Management System
  Makulu, Dodoma, Tanzania
===================================================

QUICK START
-----------
1. Install requirements:
   pip install -r requirements.txt

2. Run migrations:
   python manage.py migrate

3. Create first admin account:
   python setup_admin.py

4. Start the server:
   python manage.py runserver

5. Open browser: http://127.0.0.1:8000/

DEFAULT ADMIN LOGIN
-------------------
  Username : admin
  Password : admin123
  URL      : http://127.0.0.1:8000/admin-panel/

  ⚠️  Change password after first login!

USER ROLES
----------
  Customer  — Register/login to browse menu and order
  Kitchen   — See and manage incoming orders
  Delivery  — Accept and confirm deliveries, enter amount paid
  Admin     — Full control: users, menu, orders, dashboard

HOW TO ADD STAFF
----------------
  Login as admin → admin-panel/users/ → fill the Add Staff form
  Choose role: Kitchen Staff / Delivery Staff / Admin

HOW ORDERING WORKS
------------------
  1. Customer browses menu → adds to cart
  2. Clicks checkout → enters Dodoma Mjini address
  3. System calculates delivery time from Makulu
  4. Kitchen sees order → marks "Preparing"
  5. Delivery staff picks up → accepts delivery
  6. Delivery staff arrives → confirms + enters amount paid
  7. Customer's order page auto-updates to "Delivered"
  8. Admin sees payment in dashboard

CANCELLATION POLICY
-------------------
  Customer can cancel ONLY if:
  - Order is still pending/confirmed AND
  - Delivery timeline has expired (delivery is late)
  Cancelled orders are kept in records.

DELIVERY COVERAGE
-----------------
  Dodoma Mjini only. Areas covered:
  Makulu, Kikuyu, Nzuguni, Ipagala, Chamwino,
  Nkuhungu, Miyuji, Vinogelo, Kikombo, Ilazo,
  Msalato, Chidachi, Mvumi, Chinangali, and more.

===================================================
