from django.contrib import admin
from .models import UserProfile, Category, Product, Order, OrderItem, OrderStatusUpdate

admin.site.register(UserProfile)
admin.site.register(Category)
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(OrderStatusUpdate)
