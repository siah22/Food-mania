from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('checkout/', views.checkout, name='checkout'),

    path('profile/', views.profile_view, name='profile_view'),

    # Customer
    path('my-orders/', views.customer_dashboard, name='customer_dashboard'),
    path('order/<uuid:pk>/', views.order_detail, name='order_detail'),
    path('order/<uuid:pk>/cancel/', views.cancel_order, name='cancel_order'),
    path('order/<uuid:pk>/status/', views.order_status_api, name='order_status_api'),

    # Staff
    path('staff/', views.staff_dashboard, name='staff_dashboard'),
    path('staff/accept/<uuid:pk>/', views.accept_delivery, name='accept_delivery'),
    path('staff/confirm/<uuid:pk>/', views.confirm_delivery, name='confirm_delivery'),
    path('staff/prepare/<uuid:pk>/', views.mark_preparing, name='mark_preparing'),
    path('staff/ready/<uuid:pk>/', views.mark_ready, name='mark_ready'),
    path('staff/cancel-prep/<uuid:pk>/', views.kitchen_cancel_order, name='kitchen_cancel_order'),
    path('staff/cancel-delivery/<uuid:pk>/', views.cancel_delivery_assignment, name='cancel_delivery_assignment'),

    # Admin
    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/users/', views.manage_users, name='manage_users'),
    path('admin-panel/users/add/', views.add_staff, name='add_staff'),
    path('admin-panel/users/delete/<int:pk>/', views.delete_user, name='delete_user'),
    path('admin-panel/products/', views.manage_products, name='manage_products'),
    path('admin-panel/products/add/', views.add_product, name='add_product'),
    path('admin-panel/products/category/add/', views.add_category, name='add_category'),
    path('admin-panel/products/delete/<uuid:pk>/', views.delete_product, name='delete_product'),
    path('admin-panel/products/toggle/<uuid:pk>/', views.toggle_product, name='toggle_product'),
    path('admin-panel/products/upload-image/<uuid:pk>/', views.upload_product_image, name='upload_product_image'),
    path('admin-panel/orders/', views.admin_orders, name='admin_orders'),
]
