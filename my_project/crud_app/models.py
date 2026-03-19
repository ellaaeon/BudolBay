from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver

class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    created_date = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name

class Item(models.Model):
    """Model to represent an item with title, description and owner"""
    title = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField(default=0)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='items')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='items')
    created_date = models.DateTimeField(default=timezone.now)
    updated_date = models.DateTimeField(auto_now=True)
    is_available = models.BooleanField(default=True)
    views = models.IntegerField(default=0)
    featured = models.BooleanField(default=False)
    
    def __str__(self):
        return self.title

    class Meta:     
        ordering = ['-created_date']

    @property
    def primary_image(self):
        return self.images.filter(is_primary=True).first()

    @property
    def additional_images(self):
        return self.images.filter(is_primary=False)

class ItemImage(models.Model):
    item = models.ForeignKey(Item, related_name='images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='item_images/')
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_primary', '-created_at']

class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    created_date = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ('user', 'item')

    def total_price(self):
        return self.quantity * self.item.price

class UserProfile(models.Model):
    SELLER_STATUS_CHOICES = [
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    first_name = models.CharField(max_length=100, blank=False, default="Unknown")
    last_name = models.CharField(max_length=100, blank=False, default="Unknown")
    bio = models.TextField(max_length=500, blank=True)
    birthdate = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=100, blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to='profile_avatars/', blank=True, null=True)
    joined_date = models.DateTimeField(default=timezone.now)
    total_sales = models.IntegerField(default=0)
    rating = models.FloatField(default=0)
    verified_seller = models.BooleanField(default=False)
    facebook_url = models.URLField(max_length=200, blank=True, null=True)
    instagram_url = models.URLField(max_length=200, blank=True, null=True)
    twitter_url = models.URLField(max_length=200, blank=True, null=True)
    
    # Seller approval fields
    seller_status = models.CharField(
        max_length=20,
        choices=SELLER_STATUS_CHOICES,
        default='not_applied'
    )
    seller_application_date = models.DateTimeField(null=True, blank=True)
    seller_approval_date = models.DateTimeField(null=True, blank=True)
    seller_rejection_reason = models.TextField(blank=True)
    id_proof = models.FileField(upload_to='seller_documents/', blank=True)
    address_proof = models.FileField(upload_to='seller_documents/', blank=True)
    business_registration = models.FileField(upload_to='seller_documents/', blank=True)
    admin_notes = models.TextField(blank=True)
    is_complete = models.BooleanField(default=False) # Helper field

    # New fields for verification
    government_id = models.FileField(upload_to='seller_verification/ids/', blank=True, null=True)
    face_with_id = models.ImageField(upload_to='seller_verification/face_with_id/', blank=True, null=True)
    
    # New field for business description
    business_description = models.TextField(max_length=1000, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"

    @property
    def total_items(self):
        return self.user.items.count()

    @property
    def total_reviews(self):
        return self.user.reviews_received.count()

    def is_complete(self):
        """Check if all required profile fields are filled"""
        required_fields = ['bio', 'birthdate', 'location', 'phone_number']
        return all(getattr(self, field) for field in required_fields)
        
    def can_sell(self):
        """Check if user is approved to sell"""
        return self.seller_status == 'approved'

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if not hasattr(instance, 'profile'):
        UserProfile.objects.create(user=instance)
    instance.profile.save()

class Review(models.Model):
    RATING_CHOICES = (
        (1, '1 - Poor'),
        (2, '2 - Fair'),
        (3, '3 - Good'),
        (4, '4 - Very Good'),
        (5, '5 - Excellent')
    )
    
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews_given')
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews_received')
    rating = models.IntegerField(choices=RATING_CHOICES)
    comment = models.TextField(max_length=500)
    created_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review by {self.reviewer.username} for {self.seller.username}"

    class Meta:
        ordering = ['-created_date']

class CartItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'item')

    def __str__(self):
        return f"{self.user.username}'s cart - {self.item.title}"

    @property
    def total_price(self):
        return self.item.price * self.quantity