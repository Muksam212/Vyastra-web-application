from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ContactUsForm
from .models import *

from django.core.mail import send_mail
from django.conf import settings
from decimal import Decimal
from django.urls import reverse

from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404


#Adding the pagination
from django.core.paginator import Paginator


import logging
logger = logging.getLogger(__name__)


#importing the stripe for the international payment
import stripe





stripe.api_key = f"{settings.STRIPE_SECRET_KEY}"



def home(request):
    products = Product.objects.filter(category='Fashion', is_featured=True)[:4]
    trending_products = Product.objects.filter(category = 'Fashion', is_trending = True)[:4]
    wishlist_ids = set(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True)) if request.user.is_authenticated else set()
    user_testimonial = Testimonials.objects.all()
    return render(request, 'shop/home.html', {'products': products, 'wishlist_ids': wishlist_ids,'trending_products':trending_products,"user_testimonial":user_testimonial})


def products(request):
    product_list = Product.objects.filter(category='Fashion')
    wishlist_ids = set(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True)) if request.user.is_authenticated else set()
    return render(request, 'shop/products.html', {'products': product_list, 'wishlist_ids': wishlist_ids})


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    is_wishlisted = request.user.is_authenticated and Wishlist.objects.filter(user=request.user, product=product).exists()
    return render(request, 'shop/product_detail.html', {'product': product, 'is_wishlisted': is_wishlisted})


def about(request):
    return render(request, 'shop/about.html')


def services(request):
    return render(request, 'shop/services.html')


def contact(request):
    if request.method == 'POST':
        form = ContactUsForm(request.POST)
        if form.is_valid():
            contact = form.save()

            send_mail(
                subject='Your Inquiry Has Been Received',
                message=f"""
                    Hello {contact.name},

                    Thank you for contacting us.

                    We have received your inquiry and will get back to you as soon as possible.

                    Your message:
                    {contact.message}

                    Regards,
                    Vystra
                    """,
                from_email=f"{settings.EMAIL_HOST_USER}",  # Uses DEFAULT_FROM_EMAIL
                recipient_list=[contact.email],
                fail_silently=True,
            )

            messages.success(request, 'Inquiry sent successfully. A confirmation email has been sent.')
            return redirect('contact')

        messages.error(request, 'Inquiry has been already sent')

    else:
        form = ContactUsForm()

    return render(request, 'shop/contact.html', {'form': form})




#Payment 
@login_required
def checkout(request):

    if request.method == 'POST':

        name = request.POST.get('name')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        city = request.POST.get('city')
        postcode = request.POST.get('postcode')

        # Payment method selected by customer
        payment_method = request.POST.get('payment_method')

        # Customer email
        customer_email = request.user.email

        # ------------------------------------------------
        # CASH ON DELIVERY
        # ------------------------------------------------
        if payment_method == 'cod':

            # Get cart from Django session
            cart, _ = _normalise_cart(
                request.session.get('cart', {})
            )

            # Calculate total using actual database prices
            total_amount = Decimal('0.00')

            # --------------------------------------------
            # Create COD Order in database
            # --------------------------------------------
            order = Order.objects.create(
                user=request.user,
                total_amount=Decimal('0.00'),
                payment_method='cod',
                is_paid=False,
                status='pending',
            )

            # Create OrderItems
            for slug, item in cart.items():

                product = Product.objects.filter(slug=slug).first()

                # Skip invalid/deleted products
                if not product:
                    continue

                quantity = int(item['quantity'])

                # IMPORTANT:
                # Get actual price from the database
                item_price = product.price

                # Create OrderItem
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    price=item_price
                )

                # Calculate total
                total_amount += item_price * quantity

            # Update order total
            order.total_amount = total_amount
            order.save()

            # --------------------------------------------
            # Send confirmation email
            # --------------------------------------------
            send_mail(
                subject='Vystra - Your COD Order Has Been Received',
                message=f"""
Hello {name},

Thank you for your order with Vystra!

Your Cash on Delivery order has been successfully received.

Order ID:
#{order.id}

Order Total:
£{total_amount:.2f}

Delivery Details:
------------------
Name: {name}
Phone: {phone}
Address: {address}
City: {city}
Postcode: {postcode}

Payment Method:
Cash on Delivery

Payment Status:
Pending

Please keep the payment ready when your order is delivered.

Thank you for shopping with Vystra!

Best regards,
Vystra Team
                """,
                from_email=None,
                recipient_list=[customer_email],
                fail_silently=False,
            )

            messages.success(
                request,
                f'Your COD order #{order.id} has been placed successfully. '
                'A confirmation email has been sent.'
            )

            return redirect('checkout')


        # ------------------------------------------------
        # STRIPE
        # ------------------------------------------------
        elif payment_method == 'stripe':

            cart, _ = _normalise_cart(request.session.get('cart',{}))

            if not cart:
                messages.error(request, "Your cart is empty")
                return redirect("")
            # Create Stripe Checkout Session
            session = stripe.checkout.Session.create(

                payment_method_types=['card'],

                mode='payment',

                customer_email=customer_email,

                line_items=[
                    {
                        'price_data': {
                            'currency': 'gbp',

                            'product_data': {
                                'name': 'Vystra Order',
                            },

                            # Replace this with your actual cart total
                            'unit_amount': 1000,
                        },

                        'quantity': 1,
                    }
                ],

                metadata={
                    'user_id': str(request.user.id),
                    'name': name,
                    'phone': phone,
                    'address': address,
                    'city': city,
                    'postcode': postcode,
                    'user_id': request.user.id,
                },

               success_url=request.build_absolute_uri(
                    reverse('stripe-payment-success')
                ) + '?session_id={CHECKOUT_SESSION_ID}',
                cancel_url=request.build_absolute_uri(
                    ''
                ),
            )

            return redirect(session.url)


        # ------------------------------------------------
        # INVALID PAYMENT METHOD
        # ------------------------------------------------
        else:

            messages.error(
                request,
                'Please select a valid payment method.'
            )

            return redirect('checkout')

    return render(request, 'shop/checkout.html')







def success(request):
    return render(request, 'shop/success.html')


def _normalise_cart(cart):
    changed = False
    normalised = {}
    for slug, value in cart.items():
        try:
            if isinstance(value, dict):
                quantity = max(1, int(value.get('quantity', 1)))
                size = str(value.get('size', 'S')).upper()
            else:
                quantity = max(1, int(value))
                size = 'S'
                changed = True
        except (TypeError, ValueError):
            quantity, size = 1, 'S'
            changed = True
        if size not in ('S', 'M', 'L'):
            size = 'S'
            changed = True
        normalised[str(slug)] = {'quantity': quantity, 'size': size}
    return normalised, changed


def _cart_count(cart):
    return sum(int(item['quantity']) for item in cart.values())


def _cart_items(cart):
    items = []
    total = 0
    for slug, item in cart.items():
        product = Product.objects.filter(slug=slug).first()
        if not product:
            continue
        quantity = int(item['quantity'])
        subtotal = product.price * quantity
        total += subtotal
        items.append({
            'slug': product.slug,
            'name': product.name,
            'price': str(product.price),
            'quantity': quantity,
            'size': item['size'],
            'subtotal': str(subtotal),
            'image': product.image.url if product.image else '',
            'icon': product.icon,
        })
    return items, total


def _cart_response(request, message=''):
    cart, changed = _normalise_cart(request.session.get('cart', {}))
    if changed:
        request.session['cart'] = cart
        request.session.modified = True
    items, total = _cart_items(cart)
    return JsonResponse({'success': True, 'message': message, 'items': items, 'total': str(total), 'cart_count': _cart_count(cart)})


def cart_data(request):
    if not request.user.is_authenticated:
        return JsonResponse({'success': True, 'items': [], 'total': '0.00', 'cart_count': 0, 'authenticated': False})
    return _cart_response(request)


def _require_ajax_login(request):
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'authenticated': False, 'message': 'Please log in to use your cart and wishlist.'}, status=401)
    return None


def add_to_cart(request, slug):
    auth_error = _require_ajax_login(request)
    if auth_error:
        return auth_error
    product = get_object_or_404(Product, slug=slug)
    cart, _ = _normalise_cart(request.session.get('cart', {}))
    size = request.POST.get('size', 'S').upper()
    if size not in ('S', 'M', 'L'):
        size = 'S'
    if slug in cart:
        cart[slug]['quantity'] += 1
        if request.POST.get('size'):
            cart[slug]['size'] = size
    else:
        cart[slug] = {'quantity': 1, 'size': size}
    request.session['cart'] = cart
    request.session.modified = True
    return _cart_response(request, f'{product.name} added to cart')


def update_cart(request):
    auth_error = _require_ajax_login(request)
    if auth_error:
        return auth_error
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'POST request required'}, status=405)
    slug = request.POST.get('slug', '')
    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        return JsonResponse({'success': False, 'message': 'Invalid quantity'}, status=400)
    size = request.POST.get('size', 'S').upper()
    if size not in ('S', 'M', 'L'):
        size = 'S'
    cart, _ = _normalise_cart(request.session.get('cart', {}))
    if slug not in cart:
        return JsonResponse({'success': False, 'message': 'Item is not in your cart'}, status=404)
    if quantity <= 0:
        del cart[slug]
    else:
        cart[slug] = {'quantity': quantity, 'size': size}
    request.session['cart'] = cart
    request.session.modified = True
    return _cart_response(request, 'Cart updated')


def remove_from_cart(request):
    auth_error = _require_ajax_login(request)
    if auth_error:
        return auth_error
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'POST request required'}, status=405)
    slug = request.POST.get('slug', '')
    cart, _ = _normalise_cart(request.session.get('cart', {}))
    cart.pop(slug, None)
    request.session['cart'] = cart
    request.session.modified = True
    return _cart_response(request, 'Item removed from cart')


@login_required

def wishlist(request):
    items = Wishlist.objects.filter(user=request.user).select_related('product')
    return render(request, 'shop/wishlist.html', {'wishlist_items': items})


@login_required

def toggle_wishlist(request, slug):
    auth_error = _require_ajax_login(request)
    if auth_error:
        return auth_error
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'POST request required'}, status=405)
    product = get_object_or_404(Product, slug=slug)
    item = Wishlist.objects.filter(user=request.user, product=product).first()
    if item:
        item.delete()
        return JsonResponse({'success': True, 'wishlisted': False, 'message': f'{product.name} removed from wishlist'})
    Wishlist.objects.create(user=request.user, product=product)
    return JsonResponse({'success': True, 'wishlisted': True, 'message': f'{product.name} added to wishlist'})


@login_required
def stripe_payment_success(request):
 
    # ------------------------------------------------
    # GET STRIPE CHECKOUT SESSION ID
    # ------------------------------------------------
    session_id = request.GET.get('session_id')
 
    if not session_id:
        messages.error(request, 'Invalid payment session.')
        return redirect('checkout')
 
    # ------------------------------------------------
    # RETRIEVE CHECKOUT SESSION FROM STRIPE
    # ------------------------------------------------
    try:
        session = stripe.checkout.Session.retrieve(session_id)
    except stripe.StripeError:
        messages.error(request, 'Unable to verify your Stripe payment.')
        return redirect('checkout')
 
    # Convert StripeObject -> plain dict (StripeObject has no .get())
    metadata = session.metadata.to_dict() if session.metadata else {}
 
    # ------------------------------------------------
    # SECURITY CHECK
    # Make sure this Stripe session belongs to the
    # currently logged-in user
    # ------------------------------------------------
    if str(metadata.get('user_id')) != str(request.user.id):
        messages.error(
            request,
            'You are not authorised to access this payment.'
        )
        return redirect('checkout')
 
    # ------------------------------------------------
    # CHECK PAYMENT STATUS
    # ------------------------------------------------
    if session.payment_status != 'paid':
        messages.error(request, 'Payment was not completed.')
        return redirect('checkout')
 
    # ------------------------------------------------
    # READ DETAILS FROM METADATA
    # ------------------------------------------------
    name = metadata.get('name', '')
    phone = metadata.get('phone', '')
    address = metadata.get('address', '')
    city = metadata.get('city', '')
    postcode = metadata.get('postcode', '')
 
    # Use Stripe's own total (in pence) rather than trusting metadata
    total_amount = Decimal(session.amount_total) / Decimal('100')
 
    # ------------------------------------------------
    # CREATE ORDER (safe against duplicates)
    # Requires Order.stripe_checkout_session_id to exist;
    # ideally with unique=True so the DB enforces it.
    # ------------------------------------------------
    order, created = Order.objects.get_or_create(
        stripe_checkout_session_id=session.id,
        defaults={
            'user': request.user,
            'total_amount': total_amount,
            'payment_method': 'stripe',
            'is_paid': True,
            'status': 'paid',
        },
    )
 
    if not created:
        messages.success(
            request,
            f'Payment already processed for order #{order.id}.'
        )
        return redirect('order-success', order_id=order.id)
 
    # ------------------------------------------------
    # SEND CONFIRMATION EMAIL
    # A mail failure must not break the page after
    # the customer has already paid and the order exists.
    # ------------------------------------------------
    try:
        send_mail(
            subject='Vystra - Payment Successful',
            message=f"""
Hello {name},
 
Thank you for your order with Vystra!
 
Your Stripe payment has been successfully completed.
 
Order ID:
#{order.id}
 
Order Total:
£{total_amount:.2f}
 
Payment Method:
Stripe
 
Payment Status:
Paid
 
Delivery Details:
------------------
Name: {name}
Phone: {phone}
Address: {address}
City: {city}
Postcode: {postcode}
 
Your order is now being processed.
 
Thank you for shopping with Vystra!
 
Best regards,
Vystra Team
            """,
            from_email=None,
            recipient_list=[request.user.email],
            fail_silently=False,
        )
    except Exception:
        logger.exception('Failed to send confirmation email for order %s', order.id)
 
    # ------------------------------------------------
    # SUCCESS
    # ------------------------------------------------
    messages.success(
        request,
        f'Payment successful! Your order #{order.id} has been confirmed.'
    )
 
    return render(
        request,
        'shop/payment_success.html',
        {
            'order': order,
            'name': name,
            'total_amount': total_amount,
        },
    )


import json

#for AI chatbot system 
@require_POST
def chatbot(request):

    data = json.loads(request.body)

    message = data.get("message", "").strip()

    if not message:
        return JsonResponse({
            "response": "Please enter a message."
        })

    # AI API call will go here

    response = "You said: " + message

    return JsonResponse({
        "response": response
    })

#Customer order to view themself

@login_required
def my_order(request):
    order = Order.objects.filter(user = request.user).order_by("-created_at")

    paginator = Paginator(order, 4) #4 orders page 
    page_number = request.GET.get("page")
    order = paginator.get_page(page_number)

    context = {"order":order}
    return render(request,  "shop/my_order.html", context)


#Testimonial
def testimonial(request):
    user_testimonial = Testimonials.objects.all().filter(is_verified = True)
    context = {"user_testimonial":user_testimonial}
    return render(request, "shop/testimonial.html", context)


#Order details
def orderDetails(request, id):

    order_details = get_object_or_404(
        Order,
        id=id,
        user=request.user
    )

    context = {
        "order_details": order_details
    }

    return render(
        request,
        "shop/order_details.html",
        context
    )
