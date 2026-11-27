function getCookie(name) {
    let value = null;
    if (document.cookie) document.cookie.split(';').forEach(cookie => {
        cookie = cookie.trim();
        if (cookie.startsWith(name + '=')) value = decodeURIComponent(cookie.substring(name.length + 1));
    });
    return value;
}

function showAlert(type, message, title) {
    if (typeof Swal === 'undefined') return;
    const icon = type === 'success' ? 'success' : type === 'warning' ? 'warning' : 'error';
    return Swal.fire({ icon, title: title || (icon === 'success' ? 'Success' : 'Error'), text: message, confirmButtonColor: '#111827' });
}

function updateNavbarCartCount(count) {
    const el = document.getElementById('cartCount');
    if (el) el.textContent = count ?? 0;
}

async function postForm(url, data) {
    const response = await fetch(url, {
        method: 'POST', credentials: 'same-origin',
        headers: {'X-CSRFToken': getCookie('csrftoken'), 'X-Requested-With': 'XMLHttpRequest', 'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8'},
        body: new URLSearchParams(data).toString()
    });
    let json = {};
    try { json = await response.json(); } catch (_) {}
    if (response.status === 401 || response.status === 403) {
        showAlert('error', json.message || 'Please log in first', 'Login Required').then(() => { window.location.href = '/accounts/login/?next=' + encodeURIComponent(window.location.pathname); });
        return null;
    }
    if (!response.ok) throw new Error(json.message || `Request failed: ${response.status}`);
    return json;
}

async function loadCart() {
    try {
        const response = await fetch('/cart/data/', {credentials: 'same-origin', headers: {'X-Requested-With': 'XMLHttpRequest'}});
        const data = await response.json();
        updateNavbarCartCount(data.cart_count || 0);
        if (data.authenticated !== false) {
            renderCart(data.items || [], data.total || '0');
            renderCheckout(data.items || [], data.total || '0');
        }
        return data;
    } catch (error) { console.error(error); }
}

async function addToCart(slug, size = 'S') {
    try {
        const data = await postForm(`/cart/add/${encodeURIComponent(slug)}/`, {size});
        if (!data) return;
        updateNavbarCartCount(data.cart_count);
        renderCart(data.items, data.total);
        renderCheckout(data.items, data.total);
        showAlert('success', data.message, 'Added to Cart');
    } catch (error) { showAlert('error', error.message || 'Could not add item to cart'); }
}

function renderCart(items, total) {
    const container = document.getElementById('cartItems');
    const totalElement = document.getElementById('cartTotal');
    if (!container) return;

    if (!items.length) {
        container.innerHTML = '<div class="empty-cart"><p>Your cart is empty.</p><a href="/products/" class="small-btn">Shop Products</a></div>';
    } else {
        container.innerHTML = `<div class="cart-list">${items.map(item => `
        <div class="cart-line" data-slug="${escapeHtml(item.slug)}">
            <div class="thumb">${item.image ? `<img src="${escapeHtml(item.image)}" alt="${escapeHtml(item.name)}">` : escapeHtml(item.icon || '👕')}</div>
            <div class="cart-line-info"><strong>${escapeHtml(item.name)}</strong><div>£${Number(item.price).toLocaleString('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</div>
                <label>Size <select class="cart-size" data-slug="${escapeHtml(item.slug)}"><option value="S" ${item.size === 'S' ? 'selected' : ''}>Small</option><option value="M" ${item.size === 'M' ? 'selected' : ''}>Medium</option><option value="L" ${item.size === 'L' ? 'selected' : ''}>Large</option></select></label>
                <div class="qty"><button type="button" class="qty-minus" data-slug="${escapeHtml(item.slug)}">−</button><span>${item.quantity}</span><button type="button" class="qty-plus" data-slug="${escapeHtml(item.slug)}">+</button><button type="button" class="cart-remove" data-slug="${escapeHtml(item.slug)}">Remove</button></div>
            </div><strong class="line-subtotal">£${Number(item.subtotal).toLocaleString('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</strong>
        </div>`).join('')}</div>`;

        container.querySelectorAll('.cart-size').forEach(el => el.addEventListener('change', () => updateCartItem(el.dataset.slug, null, el.value)));
        container.querySelectorAll('.qty-minus').forEach(el => el.addEventListener('click', () => changeQuantity(el.dataset.slug, -1)));
        container.querySelectorAll('.qty-plus').forEach(el => el.addEventListener('click', () => changeQuantity(el.dataset.slug, 1)));
        container.querySelectorAll('.cart-remove').forEach(el => el.addEventListener('click', () => removeCartItem(el.dataset.slug)));
    }

    if (totalElement) totalElement.textContent = `£${Number(total).toLocaleString('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function changeQuantity(slug, amount) {
    const line = document.querySelector(`.cart-line[data-slug="${CSS.escape(slug)}"]`);
    if (!line) return;
    const quantity = parseInt(line.querySelector('.qty span').textContent, 10) + amount;
    updateCartItem(slug, quantity, line.querySelector('.cart-size').value);
}

async function updateCartItem(slug, quantity, size) {
    const line = document.querySelector(`.cart-line[data-slug="${CSS.escape(slug)}"]`);
    if (quantity === null) quantity = parseInt(line.querySelector('.qty span').textContent, 10);
    if (!size) size = line?.querySelector('.cart-size')?.value || 'S';
    try {
        const data = await postForm('/cart/update/', {slug, quantity, size});
        if (!data) return;
        updateNavbarCartCount(data.cart_count);
        renderCart(data.items, data.total);
        renderCheckout(data.items, data.total);
    } catch (error) { showAlert('error', error.message || 'Could not update cart'); }
}

async function removeCartItem(slug) {
    try {
        const data = await postForm('/cart/remove/', {slug});
        if (!data) return;
        updateNavbarCartCount(data.cart_count); renderCart(data.items, data.total); renderCheckout(data.items, data.total);
        showAlert('success', data.message, 'Cart Updated');
    } catch (error) { showAlert('error', error.message || 'Could not remove item'); }
}

function renderCheckout(items, total) {
    const container = document.getElementById('checkoutItems'),
        totalElement = document.getElementById('checkoutTotal');

    if (!container) return;

    container.innerHTML = items.length
        ? items.map(item => `
            <div class="cart-line">
                <div class="cart-line-info">
                    <strong>${escapeHtml(item.name)}</strong>
                    <div>Size: ${sizeName(item.size)} · Qty: ${item.quantity}</div>
                </div>
                <strong>£${Number(item.subtotal).toLocaleString('en-GB', {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                })}</strong>
            </div>
        `).join('')
        : '<p>Your cart is empty.</p>';

    if (totalElement) {
        totalElement.textContent = `£${Number(total).toLocaleString('en-GB', {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        })}`;
    }
}
function sizeName(size) { return ({S:'Small',M:'Medium',L:'Large'})[size] || 'Small'; }
function escapeHtml(value) { return String(value ?? '').replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c])); }

function setupCartDrawer() {
    const cartBtn = document.getElementById('cartBtn'), drawer = document.getElementById('cartDrawer'), close = document.getElementById('closeCart');
    if (!drawer) return;
    cartBtn?.addEventListener('click', () => { if (document.body.dataset.authenticated !== 'true') { window.location.href='/accounts/login/?next=/products/'; return; } drawer.classList.add('open'); loadCart(); });
    close?.addEventListener('click', () => drawer.classList.remove('open'));
}

function setupWishlist() {
    document.querySelectorAll('.wishlist-toggle').forEach(button => button.addEventListener('click', async () => {
        try {
            const data = await postForm(`/wishlist/toggle/${encodeURIComponent(button.dataset.slug)}/`, {});
            if (!data) return;
            document.querySelectorAll(`.wishlist-toggle[data-slug="${CSS.escape(button.dataset.slug)}"]`).forEach(btn => {
                btn.classList.toggle('is-wishlisted', data.wishlisted);
                if (btn.classList.contains('detail-heart')) btn.textContent = data.wishlisted ? '♥ Remove from Wishlist' : '♡ Add to Wishlist';
                else btn.textContent = data.wishlisted ? '♥' : '♡';
            });
            const count = document.getElementById('wishlistCount');
            if (count) count.textContent = Number(count.textContent || 0) + (data.wishlisted ? 1 : -1);
            if (!data.wishlisted && document.getElementById(`wishlist-product-${CSS.escape(button.dataset.slug)}`)) {
                document.getElementById(`wishlist-product-${CSS.escape(button.dataset.slug)}`).remove();
                if (!document.querySelector('#wishlistGrid .product')) document.getElementById('wishlistGrid').innerHTML = '<div class="empty-state"><h2>Your wishlist is empty</h2><p>Save products you love and find them here.</p><a class="btn primary" href="/products/">Browse Products</a></div>';
            }
            showAlert('success', data.message, 'Wishlist Updated');
        } catch (error) { showAlert('error', error.message || 'Could not update wishlist'); }
    }));
}



function setupMyOrderList() {
    document.querySelectorAll('.wishlist-toggle').forEach(button => button.addEventListener('click', async () => {
        try {
            const data = await postForm(`my/order/`, {});
            if (!data) return;
            document.querySelectorAll(`.wishlist-toggle[data-slug="${CSS.escape(button.dataset.slug)}"]`).forEach(btn => {
                btn.classList.toggle('is-wishlisted', data.wishlisted);
                if (btn.classList.contains('detail-heart')) btn.textContent = data.wishlisted ? '♥ Remove from Wishlist' : '♡ Add to Wishlist';
                else btn.textContent = data.wishlisted ? '♥' : '♡';
            });
            const count = document.getElementById('order_count');
            if (count) count.textContent = Number(count.textContent || 0) + (data.wishlisted ? 1 : -1);
            if (!data.wishlisted && document.getElementById(`wishlist-product-${CSS.escape(button.dataset.slug)}`)) {
                document.getElementById(`wishlist-product-${CSS.escape(button.dataset.slug)}`).remove();
                if (!document.querySelector('#wishlistGrid .product')) document.getElementById('wishlistGrid').innerHTML = '<div class="empty-state"><h2>Your wishlist is empty</h2><p>Save products you love and find them here.</p><a class="btn primary" href="/products/">Browse Products</a></div>';
            }
            showAlert('success', data.message, 'Wishlist Updated');
        } catch (error) { showAlert('error', error.message || 'Could not update wishlist'); }
    }));
}




function setupSearchAndSort() {
    const searchInput = document.getElementById('searchInput'), sortSelect = document.getElementById('sortSelect'), grid = document.getElementById('productGrid');
    if (!grid) return;
    const products = () => Array.from(grid.querySelectorAll('.product'));
    searchInput?.addEventListener('input', () => { const term=(searchInput.value||'').toLowerCase().trim(); products().forEach(p => p.style.display=p.textContent.toLowerCase().includes(term)?'':'none'); });
    sortSelect?.addEventListener('change', () => { const val=sortSelect.value; if(val==='default')return; products().sort((a,b)=>{const d=parseFloat(a.dataset.price)-parseFloat(b.dataset.price);return val==='high'?-d:d;}).forEach(p=>grid.appendChild(p)); });
}

document.addEventListener('DOMContentLoaded', () => { setupCartDrawer(); setupWishlist(); setupSearchAndSort(); loadCart(); });




const profileButton = document.querySelector(".profile-dropdown-btn");
const profileDropdown = document.querySelector(".profile-dropdown");

if (profileButton && profileDropdown) {

    profileButton.addEventListener("click", function (event) {

        event.stopPropagation();

        profileDropdown.classList.toggle("open");

    });

    document.addEventListener("click", function (event) {

        if (!profileDropdown.contains(event.target)) {
            profileDropdown.classList.remove("open");
        }

    });

}