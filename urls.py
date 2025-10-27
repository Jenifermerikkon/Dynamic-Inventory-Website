from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.db import transaction
from django.db.models import F
from decimal import Decimal
from .models import Product, StockTransaction, Bill, BillItem
from django.http import HttpResponseBadRequest

def labour_home(request):
    products = Product.objects.all().order_by('name')
    return render(request, 'labour_app/home.html', {'products': products})

def stock_form(request, mode='IN'):
    products = Product.objects.all()
    if request.method == 'POST':
        pid = request.POST.get('product')
        boxes = int(request.POST.get('boxes','0') or 0)
        loose = int(request.POST.get('loose','0') or 0)
        note = request.POST.get('note','')
        if not pid:
            return HttpResponseBadRequest("Product required.")
        product = get_object_or_404(Product, pk=pid)
        StockTransaction.objects.create(
            product=product,
            txn_type=StockTransaction.IN if mode=='IN' else StockTransaction.OUT,
            boxes=boxes,
            loose_bags=loose,
            note=note
        )
        return redirect('labour:home')
    return render(request, 'labour_app/stock_form.html', {'products': products, 'type': mode})

def create_bill(request):
    products = Product.objects.all().order_by('name')
    if request.method == 'POST':
        # rows_count ensures we iterate posted rows
        rows = int(request.POST.get('rows_count','0') or 0)
        customer_name = request.POST.get('customer_name','')
        # Use DB transaction to avoid race conditions
        with transaction.atomic():
            bill = Bill.objects.create(customer_name=customer_name, total_amount=Decimal('0.00'))
            total = Decimal('0.00')
            # Lock involved product rows for update
            # Collect product ids to lock
            pids_to_lock = set()
            items_data = []
            for i in range(rows):
                pid = request.POST.get(f'product_{i}')
                if not pid:
                    continue
                boxes = int(request.POST.get(f'boxes_{i}','0') or 0)
                loose = int(request.POST.get(f'loose_{i}','0') or 0)
                price = Decimal(request.POST.get(f'price_{i}','0') or 0)
                pids_to_lock.add(int(pid))
                items_data.append((int(pid), boxes, loose, price, i))

            # Lock products
            products_locked = Product.objects.select_for_update().filter(id__in=pids_to_lock)
            prod_map = {p.id: p for p in products_locked}

            # validate stock availability
            for pid, boxes, loose, price, idx in items_data:
                prod = prod_map.get(pid)
                if prod is None:
                    raise ValueError("Product not found")
                qty = boxes * prod.bags_per_box + loose
                if qty <= 0:
                    continue
                if prod.stock_bags < qty:
                    # rollback by raising — transaction.atomic() will revert
                    raise ValueError(f"Not enough stock for {prod.name}. Requested {qty}, available {prod.stock_bags}")

            # create BillItems and deduct stock
            for pid, boxes, loose, price, idx in items_data:
                prod = prod_map[pid]
                qty = boxes * prod.bags_per_box + loose
                if qty <= 0:
                    continue
                subtotal = qty * price
                BillItem.objects.create(
                    bill=bill,
                    product=prod,
                    boxes=boxes,
                    loose=loose,
                    unit_price=price,
                    subtotal=subtotal
                )
                # deduct stock
                prod.stock_bags = F('stock_bags') - qty
                prod.save()
                total += Decimal(subtotal)

            # refresh product instances to materialize F()
            for p in products_locked:
                p.refresh_from_db()

            bill.total_amount = total
            bill.save()
        # success
        return redirect(reverse('labour:bill_detail', args=[bill.id]))
    return render(request, 'labour_app/create_bill.html', {'products': products})

def bill_detail(request, bill_id):
    bill = get_object_or_404(Bill, pk=bill_id)
    return render(request, 'labour_app/bill_detail.html', {'bill': bill})
