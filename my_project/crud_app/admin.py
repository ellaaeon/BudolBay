from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import Item, ItemImage, Category, Cart, UserProfile, Review
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'created_date')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'description')
    ordering = ('name',)

class ItemImageInline(admin.TabularInline):
    model = ItemImage
    extra = 1

@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'price', 'stock', 'owner', 'is_available', 'featured', 'views')
    list_filter = ('category', 'is_available', 'featured', 'created_date')
    search_fields = ('title', 'description', 'owner__username')
    raw_id_fields = ('owner',)
    date_hierarchy = 'created_date'
    list_editable = ('is_available', 'featured')
    inlines = [ItemImageInline]

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('user', 'item', 'quantity', 'total_price', 'created_date')
    list_filter = ('created_date',)
    search_fields = ('user__username', 'item__title')
    raw_id_fields = ('user', 'item')

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('get_full_name', 'seller_status', 'seller_application_date', 'seller_approval_date', 'view_application_documents')
    list_filter = ('seller_status', 'seller_application_date', 'seller_approval_date')
    search_fields = ('user__username', 'user__email', 'user__first_name', 'user__last_name', 'location', 'phone_number')
    readonly_fields = ('seller_application_date', 'seller_approval_date')
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'bio', 'birthdate', 'location', 'phone_number', 'avatar')
        }),
        ('Seller Status & Review', {
            'fields': ('seller_status', 'seller_application_date', 'seller_approval_date', 'seller_rejection_reason', 'admin_notes', 'business_description')
        }),
        ('Verification Documents (Identity)', {
            'fields': ('government_id', 'face_with_id')
        }),
        ('Seller Application Documents', {
            'fields': ('business_registration',)
        }),
        ('Social Media', {
            'fields': ('facebook_url', 'instagram_url', 'twitter_url')
        }),
        ('Statistics', {
            'fields': ('total_sales', 'rating', 'verified_seller')
        })
    )

    def get_full_name(self, obj):
        return f"{obj.user.get_full_name()} ({obj.user.username})" if obj.user.get_full_name() else obj.user.username
    get_full_name.short_description = 'User'
    get_full_name.admin_order_field = 'user__username'

    def view_application_documents(self, obj):
        links = []
        if obj.business_registration:
            links.append(format_html('<a href="{}" target="_blank">Business Registration</a>', obj.business_registration.url))
        if obj.government_id:
            links.append(format_html('<a href="{}" target="_blank">Government ID (Identity)</a>', obj.government_id.url))
        if obj.face_with_id:
            links.append(format_html('<a href="{}" target="_blank">Face with ID (Identity)</a>', obj.face_with_id.url))
        return format_html(' | '.join(links)) if links else '-'
    view_application_documents.short_description = 'Application/Verification Documents'

    actions = ['approve_sellers', 'reject_sellers']

    def approve_sellers(self, request, queryset):
        queryset.update(seller_status='approved', seller_approval_date=timezone.now())
    approve_sellers.short_description = "Approve selected sellers"

    def reject_sellers(self, request, queryset):
        queryset.update(seller_status='rejected')
    reject_sellers.short_description = "Reject selected sellers"

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['title'] = 'Seller Applications'
        return super().changelist_view(request, extra_context=extra_context)

    class Media:
        pass  # Remove any custom CSS/JS

admin.site.unregister(User)
@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'get_profile_status')
    list_select_related = ('profile',)

    def get_profile_status(self, obj):
        return obj.profile.seller_status if hasattr(obj, 'profile') else 'N/A'
    get_profile_status.short_description = 'Seller Status'

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('reviewer', 'seller', 'rating', 'created_date')
    list_filter = ('rating', 'created_date')
    search_fields = ('comment', 'reviewer__username', 'seller__username')