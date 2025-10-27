from django.shortcuts import render, redirect
from django.contrib import messages
from .models import Product, StockTransaction, Bill, BillItem
from django.utils import timezone
from decimal import Decimal

# --- Home page ---
def labour_home(request):
    products = Product.objects.all()
    return render(request, 'labour_app/home.html', {'products': products})


# --- Stock In ---
def stock_in(request):
    if request.method == 'POST':
        product_id = request.POST['product']
        quantity = int(request.POST['quantity'])
        product = Product.objects.get(id=product_id)
        product.quantity_in_stock += quantity
        product.save()

        StockTransaction.objects.create(
            product=product,
            transaction_type='IN',
            quantity=quantity,
            date=timezone.now()
        )

        messages.success(request, f"{quantity} kg added to {product.name}")
        return redirect('labour_home')

    products = Product.objects.all()
    return render(request, 'labour_app/stock_form.html', {'products': products, 'action': 'Stock In'})


# --- Stock Out ---
def stock_out(request):
    if request.method == 'POST':
        product_id = request.POST['product']
        quantity = int(request.POST['quantity'])
        product = Product.objects.get(id=product_id)

        if product.quantity_in_stock >= quantity:
            product.quantity_in_stock -= quantity
            product.save()

            StockTransaction.objects.create(
                product=product,
                transaction_type='OUT',
                quantity=quantity,
                date=timezone.now()
            )
            messages.success(request, f"{quantity} kg removed from {product.name}")
        else:
            messages.error(request, "Not enough stock!")

        return redirect('labour_home')

    products = Product.objects.all()
    return render(request, 'labour_app/stock_form.html', {'products': products, 'action': 'Stock Out'})


# --- Bill Generator ---
def create_bill(request):
    products = Product.objects.all()
    if request.method == 'POST':
        customer_name = request.POST['customer_name']
        bill = Bill.objects.create(customer_name=customer_name, date=timezone.now())

        total_amount = Decimal('0.00')
        for product in products:
            qty = request.POST.get(f'qty_{product.id}')
            if qty and int(qty) > 0:
                qty = int(qty)
                price = product.price_per_kg
                total = qty * price
                BillItem.objects.create(
                    bill=bill,
                    product=product,
                    quantity=qty,
                    price=price,
                    total=total
                )
                product.quantity_in_stock -= qty
                product.save()
                total_amount += total

        bill.total_amount = total_amount
        bill.save()
        messages.success(request, f"Bill created for {customer_name} — Total ₹{total_amount}")
        return redirect('bill_detail', bill_id=bill.id)

    return render(request, 'labour_app/create_bill.html', {'products': products})


# --- Bill Detail ---
def bill_detail(request, bill_id):
    bill = Bill.objects.get(id=bill_id)
    items = bill.items.all()
    return render(request, 'labour_app/bill_detail.html', {'bill': bill, 'items': items})
