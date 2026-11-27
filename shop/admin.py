from django.contrib import admin
from .models import ContactUs, Product, Wishlist, ProductImage, Order, OrderItem, Testimonials

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'is_featured','is_trending')
    list_filter = ('category', 'is_featured')
    search_fields = ('name', 'description')

@admin.register(ContactUs)
class ContactUsAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'message')
    search_fields = ('name', 'email')

@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'created_at')
    search_fields = ('user__username', 'user__email', 'product__name')
    list_filter = ('created_at',)


admin.site.register([ProductImage, OrderItem, Order, Testimonials])