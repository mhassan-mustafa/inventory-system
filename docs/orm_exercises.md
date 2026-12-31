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
