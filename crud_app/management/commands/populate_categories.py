from django.core.management.base import BaseCommand
from django.utils.text import slugify
from crud_app.models import Category

class Command(BaseCommand):
    help = 'Populates the database with initial categories'

    def handle(self, *args, **kwargs):
        categories = [
            'Electronics',
            'Clothing',
            'Books',
            'Home Goods',
            'Sports',
            'Toys',
            'Beauty',
            'Automotive',
            'Art',
            'Collectibles',
        ]

        for category_name in categories:
            slug = slugify(category_name)
            category, created = Category.objects.get_or_create(
                name=category_name,
                defaults={'slug': slug}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created category: {category_name}'))
            else:
                self.stdout.write(self.style.SUCCESS(f'Category already exists: {category_name}'))

        self.stdout.write(self.style.SUCCESS('Finished populating categories.')) 