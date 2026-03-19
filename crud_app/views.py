from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.db.models import Q, Count, Sum, F
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from .models import Item, ItemImage, Category, Cart, UserProfile, CartItem
from .forms import ItemForm, UserRegistrationForm, UserProfileForm, SellerApplicationForm
from django.contrib.admin.views.decorators import staff_member_required
from django.utils import timezone
from decimal import Decimal
import json

def cart_count(request):
    """Context processor to provide cart count to all templates"""
    if request.user.is_authenticated:
        count = CartItem.objects.filter(user=request.user).count()
    else:
        count = 0
    return {'cart_count': count}

def home(request):
    return redirect('item-list')  # Redirect home to shop page

class ItemListView(ListView):  
    model = Item
    template_name = 'crud_app/item_list.html'
    context_object_name = 'items'
    paginate_by = 12

    def get_queryset(self):
        queryset = Item.objects.filter(is_available=True).prefetch_related('images')
        
        # Handle search
        q = self.request.GET.get('q')
        category = self.request.GET.get('category')
        min_price = self.request.GET.get('min_price')
        max_price = self.request.GET.get('max_price')
        sort = self.request.GET.get('sort')
        
        if q:
            queryset = queryset.filter(
                Q(title__icontains=q) |
                Q(description__icontains=q) |
                Q(category__name__icontains=q)
            )
        
        if category:
            queryset = queryset.filter(category__slug=category)
            
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
            
        if max_price:
            queryset = queryset.filter(price__lte=max_price)
            
        if sort:
            if sort == 'price_low':
                queryset = queryset.order_by('price')
            elif sort == 'price_high':
                queryset = queryset.order_by('-price')
            elif sort == 'newest':
                queryset = queryset.order_by('-created_date')
            elif sort == 'popular':
                queryset = queryset.order_by('-views')
        else:
            queryset = queryset.order_by('-created_date')  
                
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['search_query'] = self.request.GET.get('q', '')
        context['selected_category'] = self.request.GET.get('category', '')
        context['min_price'] = self.request.GET.get('min_price', '')
        context['max_price'] = self.request.GET.get('max_price', '')
        context['sort'] = self.request.GET.get('sort', '')
        if self.request.user.is_authenticated:
            context['cart_count'] = Cart.objects.filter(user=self.request.user).count()
            # Get user's items for the dashboard section
            context['user_items'] = Item.objects.filter(owner=self.request.user)
        return context

class ItemDetailView(DetailView):
    model = Item
    template_name = 'crud_app/item_detail.html'

    def get_queryset(self):
        return Item.objects.filter(is_available=True).prefetch_related('images')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Check if user is the owner
        context['is_owner'] = self.request.user == self.object.owner
        # Increment view count
        self.object.views += 1
        self.object.save()
        # Get related items
        context['related_items'] = Item.objects.filter(
            category=self.object.category,
            is_available=True
        ).exclude(id=self.object.id)[:4]
        return context

@login_required
@require_POST
def add_to_cart(request, item_id):
    if request.method == 'POST':
        item = get_object_or_404(Item, pk=item_id)
        cart_item, created = CartItem.objects.get_or_create(
            user=request.user,
            item=item,
            defaults={'quantity': 1}
        )
        
        if not created:
            cart_item.quantity += 1
            cart_item.save()
            
        return JsonResponse({'success': True})
    return JsonResponse({'success': False, 'message': 'Invalid request method'})

@login_required
def view_cart(request):
    cart_items = CartItem.objects.filter(user=request.user)
    subtotal = sum(item.item.price * item.quantity for item in cart_items)
    shipping = Decimal('50.00')  # Fixed shipping cost as Decimal
    total = subtotal + shipping
    
    context = {
        'cart_items': cart_items,
        'subtotal': subtotal,
        'shipping': shipping,
        'total': total,
    }
    return render(request, 'crud_app/cart.html', context)

@login_required
def update_cart(request, item_id):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            action = data.get('action')
            cart_item = get_object_or_404(CartItem, pk=item_id, user=request.user)
            
            if action == 'increase':
                cart_item.quantity += 1
            elif action == 'decrease' and cart_item.quantity > 1:
                cart_item.quantity -= 1
                
            cart_item.save()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    return JsonResponse({'success': False, 'message': 'Invalid request method'})

@login_required
def remove_from_cart(request, item_id):
    if request.method == 'POST':
        cart_item = get_object_or_404(CartItem, pk=item_id, user=request.user)
        cart_item.delete()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False, 'message': 'Invalid request method'})

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully!')
            return redirect('item-list')
    else:
        form = UserRegistrationForm()
    return render(request, 'crud_app/register.html', {'form': form})

class ItemCreateView(LoginRequiredMixin, CreateView):
    model = Item
    form_class = ItemForm
    template_name = 'crud_app/item_form.html'
    success_url = reverse_lazy('dashboard')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        images = self.request.FILES.getlist('images')
        if images:
            for i, image in enumerate(images):
                ItemImage.objects.create(
                    item=self.object,
                    image=image,
                    is_primary=(i == 0)
                )
        return response

class ItemUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Item
    form_class = ItemForm
    template_name = 'crud_app/item_form.html'
    success_url = reverse_lazy('dashboard')

    def test_func(self):
        item = self.get_object()
        return self.request.user == item.owner

    def handle_no_permission(self):
        messages.error(self.request, "You don't have permission to edit this item.")
        return redirect('item-detail', pk=self.get_object().pk)

class ItemDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Item
    success_url = reverse_lazy('dashboard')

    def test_func(self):
        item = self.get_object()
        return self.request.user == item.owner

    def handle_no_permission(self):
        messages.error(self.request, "You don't have permission to delete this item.")
        return redirect('item-detail', pk=self.get_object().pk)

@login_required
def dashboard(request):
    user_items = Item.objects.filter(owner=request.user).order_by('-created_date')
    cart_items = Cart.objects.filter(user=request.user)
    
    context = {
        'user_items': user_items,
        'cart_items': cart_items,
    }
    return render(request, 'crud_app/dashboard.html', context)

def login_view(request):
    if request.user.is_authenticated:
        return redirect('item-list')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, 'You have been logged in successfully!')
            return redirect('item-list')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'crud_app/login.html')

def user_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully!')
    return redirect('item-list')

@login_required
def complete_profile(request):
    profile = request.user.profile
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            # Update the User model fields
            user = request.user
            user.username = form.cleaned_data['username']
            user.first_name = form.cleaned_data['first_name']
            user.last_name = form.cleaned_data['last_name']
            user.save()
            
            # Save the profile
            profile = form.save(commit=False)
            profile.is_complete = True  # Set is_complete to True
            profile.save()
            
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('apply_to_sell')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserProfileForm(instance=profile)
    
    return render(request, 'crud_app/complete_profile.html', {'form': form})

@login_required
def apply_to_sell(request):
    profile = request.user.profile
    
    if profile.seller_status == 'approved':
        messages.info(request, 'You are already an approved seller!')
        return redirect('dashboard')
        
    if request.method == 'POST':
        form = SellerApplicationForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            profile = form.save(commit=False)
            profile.seller_status = 'pending'
            profile.seller_application_date = timezone.now()
            profile.save()
            messages.success(request, 'Your seller application has been submitted for review!')
            return redirect('dashboard')
    else:
        form = SellerApplicationForm(instance=profile)
    
    return render(request, 'crud_app/apply_to_sell.html', {'form': form})

@staff_member_required
def review_seller_applications(request):
    pending_applications = UserProfile.objects.filter(seller_status='pending')
    return render(request, 'crud_app/review_applications.html', {
        'applications': pending_applications
    })

@staff_member_required
def approve_seller(request, profile_id):
    profile = get_object_or_404(UserProfile, id=profile_id)
    if request.method == 'POST':
        profile.seller_status = 'approved'
        profile.seller_approval_date = timezone.now()
        profile.admin_notes = request.POST.get('admin_notes', '')
        profile.save()
        messages.success(request, f'Seller {profile.user.username} has been approved!')
    return redirect('review_applications')

@staff_member_required
def reject_seller(request, profile_id):
    profile = get_object_or_404(UserProfile, id=profile_id)
    if request.method == 'POST':
        profile.seller_status = 'rejected'
        profile.seller_rejection_reason = request.POST.get('rejection_reason', '')
        profile.save()
        messages.warning(request, f'Seller {profile.user.username} has been rejected.')
    return redirect('review_applications')

@login_required
def create_item(request):
    if not request.user.profile.is_complete:
        messages.warning(request, 'Please complete your profile before creating items.')
        return redirect('complete_profile')
    
    if not request.user.profile.can_sell():
        messages.warning(request, 'You need to be an approved seller to create items.')
        return redirect('apply_to_sell')
    
    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.seller = request.user
            item.save()
            
            # Handle multiple images
            images = request.FILES.getlist('images')
            for image in images:
                ItemImage.objects.create(item=item, image=image)
            
            messages.success(request, 'Item created successfully!')
            return redirect('item-detail', pk=item.pk)
    else:
        form = ItemForm()
    
    return render(request, 'crud_app/item_form.html', {'form': form, 'title': 'Create New Item'})

@login_required
def edit_profile(request):
    profile = request.user.profile
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            profile = form.save(commit=False)
            # Update username on the related User model
            username = form.cleaned_data.get('username')
            if username and profile.user.username != username:
                profile.user.username = username
                profile.user.save()
            profile.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('dashboard')
    else:
        form = UserProfileForm(instance=profile)
    return render(request, 'crud_app/edit_profile.html', {'form': form})

@login_required
def checkout(request):
    cart_items = CartItem.objects.filter(user=request.user)

    if not cart_items.exists():
        messages.warning(request, 'Your cart is empty.')
        return redirect('view_cart')

    subtotal = sum(item.total_price for item in cart_items)
    shipping = Decimal('50.00')
    total = subtotal + shipping

    if request.method == 'POST':
        # This part will handle the actual order processing
        # For now, clear the cart and redirect

        # Get shipping and payment info from the form (optional for now)
        shipping_address = request.POST.get('shipping_address')
        payment_method = request.POST.get('payment_method')
        
        # Here you would typically create Order and OrderItem objects,
        # process payment, send confirmation emails, etc.

        # Clear the user's cart
        cart_items.delete()

        messages.success(request, 'Your order has been placed successfully!')
        return redirect('item-list') # Redirect to a success page or item list

    else:
        # Handle GET request: display checkout page with cart items
        context = {
            'cart_items': cart_items,
            'subtotal': subtotal,
            'shipping': shipping,
            'total': total,
        }
        return render(request, 'crud_app/checkout.html', context)