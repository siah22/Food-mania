from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid
import math


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('customer', 'Customer'),
        ('kitchen', 'Kitchen Staff'),
        ('delivery', 'Delivery Staff'),
        ('admin', 'Admin'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} ({self.role})"

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_staff_member(self):
        return self.role in ['kitchen', 'delivery']

    @property
    def is_delivery(self):
        return self.role == 'delivery'

    @property
    def is_kitchen(self):
        return self.role == 'kitchen'

    @property
    def is_customer(self):
        return self.role == 'customer'


class Category(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, default='🍽️')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name


class Product(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('preparing', 'Preparing'),
        ('ready', 'Ready for Pickup'),
        ('out_for_delivery', 'Out for Delivery'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    delivery_address = models.TextField()
    delivery_area = models.CharField(max_length=200)
    customer_lat = models.FloatField(null=True, blank=True)
    customer_lng = models.FloatField(null=True, blank=True)
    estimated_minutes = models.IntegerField(default=45)
    # items subtotal (food only)
    subtotal_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    # delivery fee
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    # grand total = subtotal + delivery_fee
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    delivery_staff = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='deliveries'
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    ready_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Order #{str(self.id)[:8]} - {self.customer.username}"

    @property
    def short_id(self):
        return str(self.id)[:8].upper()

    @property
    def deadline(self):
        if self.confirmed_at:
            return self.confirmed_at + timezone.timedelta(minutes=self.estimated_minutes)
        return self.created_at + timezone.timedelta(minutes=self.estimated_minutes + 10)

    @property
    def is_overdue(self):
        return timezone.now() > self.deadline and self.status not in ['delivered', 'cancelled']

    @property
    def minutes_remaining(self):
        diff = (self.deadline - timezone.now()).total_seconds() / 60
        return max(0, int(diff))

    @property
    def can_be_cancelled_by_customer(self):
        return self.status in ['pending', 'confirmed'] and self.is_overdue

    @property
    def can_be_cancelled_by_kitchen(self):
        # Kitchen can cancel a meal in an emergency any time before it's
        # handed off to a delivery rider.
        return self.status in ['pending', 'confirmed', 'preparing']

    @property
    def can_be_cancelled_by_delivery(self):
        # Delivery staff can drop an assignment in an emergency while it's
        # still with them (it goes back into the ready pool for pickup).
        return self.status == 'out_for_delivery'

    def calculate_delivery_time(self, restaurant_lat, restaurant_lng):
        if self.customer_lat and self.customer_lng:
            R = 6371
            lat1, lng1 = math.radians(restaurant_lat), math.radians(restaurant_lng)
            lat2, lng2 = math.radians(self.customer_lat), math.radians(self.customer_lng)
            dlat = lat2 - lat1
            dlng = lng2 - lng1
            a = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlng/2)**2
            distance_km = R * 2 * math.asin(math.sqrt(a))
            self.estimated_minutes = int(15 + distance_km * 5)
        else:
            self.estimated_minutes = 45
        self.save()


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity}x {self.product.name}"

    @property
    def subtotal(self):
        return self.unit_price * self.quantity


class OrderStatusUpdate(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='updates')
    status = models.CharField(max_length=20)
    message = models.CharField(max_length=300)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.order.short_id} - {self.status}"