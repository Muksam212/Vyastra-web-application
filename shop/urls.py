from django.urls import path
from . import views


urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('services/', views.services, name='services'),
    path('products/', views.products, name='products'),
    path('products/<slug:slug>/', views.product_detail, name='product_detail'),
    path('contact/', views.contact, name='contact'),
    path('success/', views.success, name='success'),
    path('cart/add/<slug:slug>/', views.add_to_cart, name='add-to-cart'),
    path('cart/data/', views.cart_data, name='cart-data'),
    path('cart/update/', views.update_cart, name='cart-update'),
    path('cart/remove/', views.remove_from_cart, name='cart-remove'),
    path('wishlist/', views.wishlist, name='wishlist'),
    path('wishlist/toggle/<slug:slug>/', views.toggle_wishlist, name='wishlist-toggle'),


    path('checkout/', views.checkout, name='checkout'),

    path("strip/success/", views.stripe_payment_success, name = "stripe-payment-success"),

    #My order
    path("my/order/", views.my_order, name = "my-order"),

    path('testimonial/', views.testimonial, name = 'testimonial'),

    path("order/details/<int:id>/", views.orderDetails, name = "order-details")
]
