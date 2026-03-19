from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.ItemListView.as_view(), name='home'),  # Homepage shows shop
    path('items/', views.ItemListView.as_view(), name='item-list'),  # Alternative URL for shop
    path('item/<int:pk>/', views.ItemDetailView.as_view(), name='item-detail'),
    path('item/new/', views.ItemCreateView.as_view(), name='item-create'),
    path('item/<int:pk>/update/', views.ItemUpdateView.as_view(), name='item-update'),
    path('item/<int:pk>/delete/', views.ItemDeleteView.as_view(), name='item-delete'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('complete-profile/', views.complete_profile, name='complete_profile'),
    path('apply-to-sell/', views.apply_to_sell, name='apply_to_sell'),
    path('review-applications/', views.review_seller_applications, name='review_applications'),
    path('approve-seller/<int:profile_id>/', views.approve_seller, name='approve_seller'),
    path('reject-seller/<int:profile_id>/', views.reject_seller, name='reject_seller'),
    
    # Shopping cart URLs
    path('cart/', views.view_cart, name='view_cart'),
    path('add-to-cart/<int:item_id>/', views.add_to_cart, name='add_to_cart'),
    path('update-cart/<int:item_id>/', views.update_cart, name='update_cart'),
    path('remove-from-cart/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    
    # Category URLs
    path('category/<slug:category>/', views.ItemListView.as_view(), name='category-items'),
    path('edit-profile/', views.edit_profile, name='edit_profile'),
]