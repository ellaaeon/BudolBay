from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Item, ItemImage, UserProfile, Category

class ItemForm(forms.ModelForm):
    """Form for creating and updating Item instances"""
    images = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control file-upload',
            'accept': 'image/*',
            'multiple': ''  # HTML5 multiple attribute
        }),
        help_text='You can select multiple images'
    )
    
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        empty_label="Select a Category",
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True
    )

    class Meta:
        model = Item
        fields = ['title', 'description', 'price', 'stock', 'category']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter item title'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter item description',
                'rows': 4
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter price',
                'min': '0',
                'step': '0.01'
            }),
            'stock': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter stock quantity',
                'min': '0'
            })
        }

    def clean_images(self):
        """Validate that uploaded files are images"""
        images = self.files.getlist('images')
        if images:
            for image in images:
                if not image.content_type.startswith('image/'):
                    raise forms.ValidationError('Only image files are allowed')
                if image.size > 5 * 1024 * 1024:  # 5MB limit
                    raise forms.ValidationError('Image file too large ( > 5MB )')
        return images

class UserRegistrationForm(UserCreationForm):
    """Extended user creation form with email field"""
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email'
        })
    )
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Choose a username'
        })
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Choose a password'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm password'
        })

class UserProfileForm(forms.ModelForm):
    username = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username'
        })
    )
    first_name = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'First Name'
        })
    )
    last_name = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Last Name'
        })
    )
    class Meta:
        model = UserProfile
        fields = ['username', 'first_name', 'last_name', 'bio', 'birthdate', 'location', 'phone_number', 'avatar', 
                 'facebook_url', 'instagram_url', 'twitter_url', 'government_id', 'face_with_id']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4, 'class': 'form-control', 'placeholder': 'Tell us about yourself'}),
            'birthdate': forms.DateInput(attrs={'type': 'date', 'class': 'form-control', 'placeholder': 'YYYY-MM-DD'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Location'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number'}),
            'facebook_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'Facebook URL'}),
            'instagram_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'Instagram URL'}),
            'twitter_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'Twitter URL'}),
            'government_id': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*,.pdf'}),
            'face_with_id': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }
        help_texts = {
            'government_id': 'Upload a clear photo or scan of your government-issued ID (e.g., passport, driver\'s license)',
            'face_with_id': 'Upload a photo of yourself holding your government ID',
        }
    def __init__(self, *args, **kwargs):
        user = kwargs['instance'].user if 'instance' in kwargs and kwargs['instance'] else None
        initial = kwargs.get('initial', {})
        if user:
            initial['username'] = user.username
        kwargs['initial'] = initial
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        self.fields['birthdate'].required = True
        self.fields['location'].required = True
        self.fields['phone_number'].required = True
        self.fields['bio'].required = True
    def clean_username(self):
        username = self.cleaned_data['username']
        from django.contrib.auth.models import User
        qs = User.objects.filter(username=username)
        if self.instance and self.instance.user:
            qs = qs.exclude(pk=self.instance.user.pk)
        if qs.exists():
            raise forms.ValidationError('This username is already taken.')
        return username

class SellerApplicationForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['business_registration', 'business_description']
        widgets = {
            'business_description': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Tell us about your business and why you want to sell on our platform'
            }),
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['business_description'].required = True