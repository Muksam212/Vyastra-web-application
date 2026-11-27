from django.conf import settings
from django.db import models


class Product(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, null=True, blank=False)
    category = models.CharField(max_length=100, default='Fashion')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField()
    icon = models.CharField(max_length=10, default='👕')
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    is_featured = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_trending = models.BooleanField(default = False)

    def __str__(self):
        return f"{self.name}"


class ContactUs(models.Model):
    name = models.CharField(max_length=100, null=True, blank=True)
    email = models.EmailField(unique=True, null=True, blank=False)
    message = models.TextField(null=True, blank=False)

    def __str__(self):
        return f"{self.name}"


class Wishlist(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='wishlist_items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='wishlisted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'product'], name='unique_user_product_wishlist')
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user} - {self.product}"


#Creating the product image

class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete = models.CASCADE, related_name = "images")
    image = models.ImageField(upload_to="products/")

    def __str__(self):
        return f"{self.product.name} Image"



#Order and Order items

class Order(models.Model):

    # =========================
    # ORDER STATUS
    # =========================
    ORDER_STATUS_CHOICES = [
        ('pending', 'Order Placed'),
        ('confirmed', 'Order Confirmed'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('out_for_delivery', 'Out for Delivery'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    #Integration of payment

    PAYMENT_METHOD_CHOICES = [
        ('cod', 'Cash on Delivery'),
        ('stripe', 'Stripe'),
    ]

    PAYMENT_STATUS_CHOICE = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]



    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='cod'
    )

    # Stripe Checkout Session
    stripe_checkout_session_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        unique=True
    )

    # Stripe Payment Intent
    stripe_payment_intent_id = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )



     # Order tracking status
    ordery_tracking_status = models.CharField(
        max_length=30,
        choices=ORDER_STATUS_CHOICES,
        default='pending',
        null = True
    )

    is_paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICE,
        default='pending'
    )

    def __str__(self):
        return f"Order #{self.id} - {self.user}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items"
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT
    )
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"




#Testimonials 
class Testimonials(models.Model):
    name = models.CharField(max_length=50, null = True, blank = False)
    photo = models.ImageField(upload_to="customer/profile/", null = True, blank = False)
    description = models.TextField(null = True, blank = False)
    rating = models.PositiveIntegerField(default = 5)
    is_verified = models.BooleanField(default = False)
    created_at = models.DateTimeField(auto_now_add = True, null = True, blank = False)


    def __str__(self):
        return f"{self.name}"