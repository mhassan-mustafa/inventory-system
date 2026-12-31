# ORM exercises

Open the shell with `uv run manage.py shell`. Django 5.2 imports all models for you.
Try each exercise before opening its answer. To see the SQL behind any QuerySet:

```python
print(Product.objects.filter(price__gt=100).query)
```

## Step 4: Basic queries

1. Get the product with SKU `AUD-001`.
2. List products that cost between 50 and 150, most expensive first.
3. Find products whose name contains "laptop", ignoring case.
4. List every product in the "Audio" category, in two ways: starting from `Product` and starting from `Category`.
5. Find active products that are out of stock.
6. Get only the names of all products, as a flat list.
7. Raise the price of every "Office" product to 500 with one query. Then run `seed_data --reset`.

<details><summary>Answers</summary>

```python
Product.objects.get(sku="AUD-001")
Product.objects.filter(price__range=(50, 150)).order_by("-price")
Product.objects.filter(name__icontains="laptop")
Product.objects.filter(category__name="Audio")            # "__" follows the relationship
Category.objects.get(name="Audio").products.all()         # reverse side, via related_name
Product.objects.filter(is_active=True, stock_quantity=0)
Product.objects.values_list("name", flat=True)
Product.objects.filter(category__name="Office").update(price=500)
```

</details>

**Think about it:** QuerySets are lazy. When does each line below reach the database?

```python
products = Product.objects.filter(price__gt=100)
products = products.exclude(stock_quantity=0)
for product in products: ...
for product in products: ...
```

<details><summary>Answer</summary>

Only the first `for` runs a query. The first two lines just build it, and the second
loop reuses the results cached on the QuerySet.

</details>

## Step 8: Relationships

1. List all products delivered by "CableCo".
2. List the suppliers of the product `LAP-001`, with their cost price.
3. Find products that have no specification.
4. Find products whose warranty is longer than 24 months.
5. List suppliers that deliver anything in the "Audio" category. Why might a supplier appear twice?
6. Link "Office World" to `ACC-004` with a cost price of 20. Then try to do it again.

<details><summary>Answers</summary>

```python
Product.objects.filter(suppliers__name="CableCo")
ProductSupplier.objects.filter(product__sku="LAP-001").values_list("supplier__name", "cost_price")
Product.objects.filter(specification__isnull=True)
Product.objects.filter(specification__warranty_months__gt=24)

# The SQL JOIN returns one row per matching product, so remove duplicates:
Supplier.objects.filter(products__category__name="Audio").distinct()

stand = Product.objects.get(sku="ACC-004")
office_world = Supplier.objects.get(name="Office World")
stand.suppliers.add(office_world, through_defaults={"cost_price": 20})
# add() silently skips an existing link. ProductSupplier.objects.create(...)
# raises IntegrityError because of the unique constraint.
```

</details>

## Step 10: Filtering with Q and F

1. Find products whose name contains "phone" or "speaker".
2. Find products that are low on stock but not sold out.
3. Find products that are **not** in the "Laptops" or "Phones" categories.
4. Get the second page of products, 5 per page, using slicing. Look at the SQL.

<details><summary>Answers</summary>

```python
from django.db.models import F, Q

Product.objects.filter(Q(name__icontains="phone") | Q(name__icontains="speaker"))
Product.objects.filter(stock_quantity__gt=0, stock_quantity__lte=F("reorder_level"))
Product.objects.exclude(category__name__in=["Laptops", "Phones"])
Product.objects.order_by("name", "pk")[5:10]    # LIMIT 5 OFFSET 5
```

</details>

## Step 12: Orders

1. List the orders of customers in Lahore that are still pending.
2. Which customers have never placed an order?
3. Find all orders that contain a product from the "Audio" category, without duplicates.
4. Find orders placed in the last 30 days.
5. Use a model method to print the total of the newest order.

<details><summary>Answers</summary>

```python
from datetime import timedelta
from django.utils import timezone

Order.objects.filter(customer__city="Lahore", status=Order.Status.PENDING)
Customer.objects.filter(orders__isnull=True)
Order.objects.filter(items__product__category__name="Audio").distinct()
Order.objects.filter(placed_at__gte=timezone.now() - timedelta(days=30))
Order.objects.first().total()    # Meta.ordering puts the newest first
```

</details>

## Step 13: Custom QuerySets and annotations

1. List active products that are low on stock, using the new QuerySet methods.
2. Do the same for one category only, starting from the category.
3. Find the three most valuable orders.
4. Find orders worth more than 2000.
5. Add a QuerySet method `out_of_stock()` to `ProductQuerySet`, and use it.

<details><summary>Answers</summary>

```python
Product.objects.active().low_stock()
Category.objects.get(name="Laptops").products.active().low_stock()
Order.objects.with_totals().order_by("-total_amount")[:3]
Order.objects.with_totals().filter(total_amount__gt=2000)    # becomes SQL HAVING
```

</details>

## Step 15: Grouping and reports

1. Count the products in each category.
2. Find the average product price per category.
3. Find the total quantity ordered per city, without cancelled orders.
4. Check that the stock of every product equals the sum of its movements.
5. What is wrong with this query? Compare the numbers with the correct answer.

```python
Product.objects.annotate(
    sold=Sum("order_items__quantity"),
    moved=Sum("stock_movements__quantity"),
)
```

<details><summary>Answers</summary>

```python
from django.db.models import Avg, Count, F, Sum

Category.objects.annotate(n=Count("products")).values("name", "n")
Category.objects.annotate(average=Avg("products__price")).values("name", "average")
(OrderItem.objects.exclude(order__status="cancelled")
    .values(city=F("order__customer__city")).annotate(units=Sum("quantity")))
(Product.objects.annotate(total=Sum("stock_movements__quantity"))
    .exclude(stock_quantity=0).exclude(total=F("stock_quantity")))    # should be empty
```

5: joining two "many" relations multiplies the rows, so both sums are too large.
Use two separate queries, or a `Subquery` for each sum.

</details>

## Step 16: Query performance

1. Count the queries in this loop. Then fix it with one extra call.

   ```python
   from django.db import connection, reset_queries

   reset_queries()
   for order in Order.objects.all()[:10]:
       print(order.customer.name)
   len(connection.queries)    # recorded only while DEBUG is True
   ```

2. Why can't `select_related` load `order.items`?
3. Compare `Order.objects.filter(status="pending").explain()` before and after disabling
   sequential scans: `connection.cursor().execute("SET enable_seqscan = off")`.

<details><summary>Answers</summary>

1. 11 queries: one for the orders, and one per order for its customer. With
   `Order.objects.select_related("customer")[:10]` it is 1.
2. It uses a JOIN, which would repeat the order for every item. `prefetch_related` runs a second query instead.
3. With only 40 rows, PostgreSQL reads the whole table because that is faster than using
   the index. Indexes start to matter with thousands of rows. Run
   `SET enable_seqscan = on` afterwards, or restart the shell.

</details>
