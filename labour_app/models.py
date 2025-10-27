from django.db import models
from django.utils import timezone

# --- Product table (vegetables) ---
class Product(models.Model):
    name = models.CharField(max_length=100)
    quantity_in_stock = models.PositiveIntegerField(default=0)
    price_per_kg = models.DecimalField(max_digits=8, decimal_places=2)

    def __str__(self):
        return self.name


# --- Stock In & Stock Out transactions ---
class StockTransaction(models.Model):
    TRANSACTION_TYPES = (
        ('IN', 'Stock In'),
        ('OUT', 'Stock Out'),
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    transaction_type = models.CharField(max_length=3, choices=TRANSACTION_TYPES)
    quantity = models.PositiveIntegerField()
    date = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.product.name} - {self.transaction_type} ({self.quantity})"


# --- Bill generation ---
class Bill(models.Model):
    customer_name = models.CharField(max_length=100)
    date = models.DateTimeField(default=timezone.now)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    def __str__(self):
        return f"Bill #{self.id} - {self.customer_name}"


class BillItem(models.Model):
    bill = models.ForeignKey(Bill, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=8, decimal_places=2)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"

