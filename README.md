# Inventory and Order Management: a core Django learning project

A back-office API for a small retail business: products, suppliers, stock,
customers and orders. It uses **core Django only** and returns JSON from every
endpoint.

The project is built one commit at a time. Each commit introduces a few Django
concepts, and its message explains what was added, why, and how to try it.

**What you will be able to do afterwards**

- Explain what happens between a request and its response.
- Design related models and change them safely with migrations.
- Write clear ORM queries, and spot and fix slow ones.
- Build function-based and class-based views, and know when to use which.
- Keep data correct when several requests arrive at the same time.
- Understand what Django REST Framework automates, because you wrote it by hand here.

**Left out on purpose:** Django REST Framework, Django admin, templates, forms,
users, authentication and permissions. They come in later phases. Context processors are not covered either, because they only work with
templates.

## Setup

You need [uv](https://docs.astral.sh/uv/) and a local PostgreSQL server.

1. Install the dependencies. uv creates `.venv` and installs the exact versions
   recorded in `uv.lock`.

   ```bash
   uv sync
   ```

2. Create an empty database called `inventory_db`, in pgAdmin or in `psql`:

   ```sql
   CREATE DATABASE inventory_db;
   ```

3. Create your local settings file, then put your PostgreSQL password in it.

   ```bash
   cp .env.example .env
   ```

4. Check that Django can start and reach the database.

   ```bash
   uv run manage.py check --database default
   ```

5. Create the tables, load the sample data and start the server.

   ```bash
   uv run manage.py migrate
   uv run manage.py seed_data
   uv run manage.py runserver
   ```

   Open <http://localhost:8000/api/products/>.

`uv run` runs a command inside the project's virtual environment, so you don't
need to activate it.

## Useful commands

| Command | What it does |
|---|---|
| `uv run manage.py seed_data` | Adds sample data. Safe to repeat. |
| `uv run manage.py seed_data --reset` | **Deletes all business data**, then adds fresh sample data |
| `uv run manage.py test` | Runs all tests in a separate, temporary database |
| `uv run manage.py compare_queries` | Shows the effect of query optimization |
| `uv run manage.py shell` | Opens Python with all models imported |

## Architecture

```
config/      settings and root URLs
core/        shared code: decorators, validation, pagination, middleware, commands
catalog/     categories, products, suppliers
orders/      customers, orders, sales report
inventory/   stock history, stock report
tests/       tests, grouped by app
docs/        ORM exercises and the Postman collection
```

Inside an app, each file has one job:

| File | Job |
|---|---|
| `urls.py` | Connects URLs to views |
| `views.py` | Reads the request, calls other code, builds the response |
| `services.py` | Operations that change several records together |
| `models.py` | Tables, and rules about one object |
| `querysets.py` | Named queries about many objects |
| `serializers.py` | Turns objects into dicts for JSON |
| `reports.py` | Queries that calculate figures |

The path of a request that places an order:

```
POST /api/orders/
  middleware          request ID, logging, CSRF check
  config/urls.py      -> orders/urls.py
  decorators          error handling, JSON parsing
  OrderListView.post  checks the input
  place_order()       locks products, creates the order, records stock changes
  serializer          order -> dict -> JSON
  middleware          adds the response headers
```

How the models relate:

```
Category 1---* Product 1---0..1 ProductSpecification
Supplier *---* Product            (through ProductSupplier: cost, delivery time)
Customer 1---* Order 1---* OrderItem *---1 Product
Product  1---* StockMovement *---0..1 Order
```

## API documentation (Postman)

Import `docs/api/inventory-system.postman_collection.json` into Postman
(**Import** > choose the file). It covers every endpoint, with field
descriptions and example responses for success and error cases.

Start the server, load the sample data, and run **0. Start here > Get CSRF
token** once. After that, every request works as it is.

**Rule for the team:** a change to an endpoint, its fields or its responses
belongs in the same commit as the matching change to the collection.

> **For local use only.** There is no login yet, so anyone who can reach the
> server can change its data. Do not deploy this project before the
> authentication phase.

## Following the project step by step

Every milestone has a Git tag, from `step-01` to `step-19`.

```bash
git log --reverse          # read the commits as a story
git show step-03           # see what one milestone changed
git switch --detach step-03  # put your files at that point
git switch main            # come back to the latest version
```

Newer steps add database tables. When you jump to an older step, use a separate
empty database (change `DB_NAME` in `.env`) so the tables match the code.

## Milestones

### Beginner

#### Step 1: Project setup

- **Concepts:** project structure, settings, environment variables, PostgreSQL connection.
- **Why:** passwords stay out of Git, and every developer can use their own database.
- **Files:** `manage.py` runs commands, `config/settings.py` configures the project,
  `config/urls.py` is the starting point for URLs, `config/wsgi.py` is for web servers.
- **Exercise:** remove `SECRET_KEY` from `.env` and run `check`. Why is failing at
  startup better than failing later?

#### Step 2: First views and the request-response cycle

- **Concepts:** function-based views, `path()`, `include()`, URL namespaces, `HttpRequest`, `JsonResponse`.
- **Why:** every later feature follows the same path:
  request → middleware → `config/urls.py` → app `urls.py` → view → response → middleware.
- **Try it:** run `uv run manage.py runserver`, then open
  <http://localhost:8000/api/health/> and
  <http://localhost:8000/api/request-info/Ali/?tag=a&tag=b>.
- **Exercise:** add `/api/square/<int:number>/`. What happens when you request `/api/square/abc/`, and why?

#### Step 3: Models and migrations

- **Concepts:** models, field types, `ForeignKey` and `on_delete`, abstract models, constraints, model properties, migrations.
- **Why:** models describe the data in Python. Migrations turn each change into SQL that every developer can apply in the same order.
- **Try it:**

  ```bash
  uv run manage.py sqlmigrate catalog 0001   # the SQL Django will run
  uv run manage.py migrate                   # apply it
  uv run manage.py showmigrations            # see what has been applied
  ```

- **Exercise:** in the shell, try to delete a category that has products. Then find the
  `CHECK` constraints in the output of `sqlmigrate`. Which one did we not write ourselves?

#### Step 4: Sample data and the ORM

- **Concepts:** custom management commands, `get_or_create`, `filter`, `exclude`, lookups, lazy QuerySets.
- **Why:** queries only become interesting with realistic data, and everyone gets the same data set.
- **Try it:** `uv run manage.py seed_data`. Add `--reset` to delete all business data and start again.
- **Exercise:** work through [docs/orm_exercises.md](docs/orm_exercises.md). Later steps add more to it.

#### Step 5: Read endpoints

- **Concepts:** `get_object_or_404`, serializing models by hand, `<int:pk>` URL parameters.
- **Why:** JSON has no idea what a model is, so each object must become a dict first. DRF serializers automate this later.
- **Try it:** `GET /api/products/` and `GET /api/products/1/`. IDs may differ in your database.
- **Exercise:** request a product that does not exist. Why is the response HTML instead of JSON? Step 7 fixes it.

#### Step 6: Create, update and delete, with validation and CSRF

- **Concepts:** HTTP methods and status codes, `full_clean()`, `ValidationError`, `ProtectedError`, CSRF protection.
- **Why:** never trust input. Models know their own rules, but Django only checks them when you call `full_clean()`.
- **Sending writes from Postman:**
  1. Send `GET /api/csrf/`. Postman stores the `csrftoken` cookie, and the token is in the response.
  2. Add the header `X-CSRFToken: <token>` to every POST, PATCH and DELETE.
  3. Use the same host each time. `localhost` and `127.0.0.1` have separate cookies.
- **The same with curl:**

  ```bash
  TOKEN=$(curl -s -c cookies.txt localhost:8000/api/csrf/ | python3 -c "import sys,json; print(json.load(sys.stdin)['csrf_token'])")
  curl -b cookies.txt -H "X-CSRFToken: $TOKEN" -H "Content-Type: application/json" \
       -d '{"name": "Printers"}' localhost:8000/api/categories/
  ```

- **Exercise:** send a POST without the header, then a product with a negative price and an unknown field. Look at each status code.

#### Step 7: Decorators

- **Concepts:** built-in `require_http_methods`, custom decorators, decorators with arguments, `functools.wraps`, `handler404` and `handler500`.
- **Why:** compare `catalog/views.py` before and after with `git show step-07`. The views now contain only what is unique to them.
- **Exercise:** swap `@api_errors` and `@json_body` on one view, then send invalid JSON. Explain the result.
- **Exercise:** write a `@log_call` decorator that prints the view's name and how long it took.

### Intermediate

#### Step 8: All relationship types

- **Concepts:** `OneToOneField`, `ManyToManyField` with a `through` model, `UniqueConstraint`, nested JSON.
- **Why:** real links often carry data. "Supplier X delivers product Y" also needs a cost price and a delivery time.
- **Try it:** `migrate`, then `seed_data`, then open the detail page of a laptop. The list endpoint stays short, and the detail endpoint includes related records.
- **Exercise:** do the "Step 8" questions in [docs/orm_exercises.md](docs/orm_exercises.md).

#### Step 9: Class-based views

- **Concepts:** `View`, `as_view()`, `dispatch()`, `BaseListView`, `BaseDetailView`, mixins, `method_decorator`.
- **Why:** most of Django's generic views end in a template. Their `Base...` parents don't, so we can reuse the data-fetching half and return JSON. DRF's generic views are built on the same idea.
- **Which style to use:** functions are easier to read when a view is unusual. Classes pay off when many views share the same behaviour.
- **Exercise:** rewrite the category views as classes. Which version do you prefer, and why?

#### Step 10: Search, filtering, sorting and pagination

- **Concepts:** chaining QuerySets, `Q` and `F` objects, `Paginator`, `order_by`, reading `request.GET`.
- **Why:** a list endpoint must never return the whole table. The database should do the filtering, because it is far faster than Python.
- **Try it:** `/api/products/?search=laptop&min_price=500&ordering=-price&page_size=3`
- **Exercise:** add a `max_stock` filter to products, and update the Postman collection with it.

#### Step 11: Image uploads and static files

- **Concepts:** `ImageField`, `request.FILES`, `MEDIA_ROOT` and `MEDIA_URL`, `STATIC_URL`, `static()`, `collectstatic`.
- **Why:** static files belong to the code. Media files belong to the users. Mixing them up leads to lost uploads or messy repositories.
- **Storage:** files go to the local `media/` folder. Django's storage system is replaceable, so moving to cloud storage later needs a settings change, not new views.
- **Try it:** in Postman, open "Upload product image", choose a file and send it. Then open the `image_url` in the browser.
- **Exercise:** rename a text file to `photo.png` and upload it. Which line rejects it?

#### Step 12: Customers, orders and model methods

- **Concepts:** `TextChoices`, model methods, `get_queryset()`, `CASCADE` vs `PROTECT`, callable defaults, `bulk_create`.
- **Why:** rules about one object belong on the model. `order.total()` gives the same answer in a view, a command or the shell.
- **Note:** orders are read-only for now. Creating one must also reduce stock safely, which is the topic of step 14.
- **Exercise:** add a method `Customer.total_spent()`. Should cancelled orders count?

### Advanced

#### Step 13: Custom managers and QuerySets

- **Concepts:** custom `QuerySet` classes, `as_manager()`, `annotate`, `Sum`, `Coalesce`.
- **Why:** the "low stock" rule was written inside a filter function. As a QuerySet method it has a name, one definition, and works everywhere.
- **Rule of thumb:** one object → model method. Many objects → QuerySet method.
- **Try it:** `/api/orders/?ordering=-total_amount`
- **Exercise:** do the "Step 13" questions in [docs/orm_exercises.md](docs/orm_exercises.md).

#### Step 14: Placing orders safely

- **Concepts:** `transaction.atomic`, `select_for_update`, `F()` in updates, a service layer, passing extra arguments from a URL.
- **Why:** an order touches several tables. Either everything is saved or nothing is. Two customers must never buy the same last item.
- **Order lifecycle:** `pending → shipped → delivered`, or `pending → cancelled`.
- **Try it:** place an order in Postman and watch the product's stock drop. Cancel it, and the stock returns.
- **Exercise:** remove `@transaction.atomic` from `place_order`, raise an exception after the first item, and place an order. What is left in the database? (Django also refuses `select_for_update` outside a transaction, so remove that too.)

#### Step 15: Stock history and reports

- **Concepts:** `aggregate` vs `annotate`, `GROUP BY` with `values()`, `Count(filter=...)`, `TruncMonth`, data migrations with `RunPython`.
- **Why:** a single number cannot explain itself. The history shows why stock changed, and reports show what the data means.
- **Changed behaviour:** products can no longer set `stock_quantity` directly. Use `/api/stock-movements/`.
- **Try it:** `/api/reports/stock/`, `/api/reports/sales/` and `/api/stock-movements/?kind=sale`
- **Exercise:** add a report with the revenue per customer city.

#### Step 16: Query performance

- **Concepts:** the N+1 problem, `select_related`, `prefetch_related`, database indexes, `explain()`.
- **Why:** until now, the product list ran one extra query for every product. It works with 10 rows and falls over with 10,000.
- **Try it:** `uv run manage.py compare_queries`
- **Exercise:** do the "Step 16" questions in [docs/orm_exercises.md](docs/orm_exercises.md).

#### Step 17: Middleware and logging

- **Concepts:** function and class middleware, middleware order, `execute_wrapper`, `LOGGING`.
- **Why:** some work applies to every request. Decorators are for some views, middleware is for all of them.
- **Try it:** call any endpoint, then look at the `X-Request-ID` and `X-Query-Count` headers and at the server's log.
- **Exercise:** write a middleware that answers 503 to everything while a `MAINTENANCE_MODE` setting is on.

#### Step 18: Signals

- **Concepts:** `pre_save`, `post_save`, `post_delete`, `@receiver`, `AppConfig.ready()`, `transaction.on_commit`.
- **Why:** Django never deletes an uploaded file by itself. The signals in `catalog/signals.py` remove files that are no longer used.
- **When to avoid signals:** for business rules. An explicit function call is easier to read, find and test.
- **Exercise:** upload two images to one product and watch the `media/products/` folder. Then find a way to change the image that the signal does not notice.

#### Step 19: Tests

- **Concepts:** `SimpleTestCase`, `TestCase`, `TransactionTestCase`, the test client, `assertNumQueries`, `subTest`.
- **Why:** tests let you change code without fear. Some bugs, such as overselling, only show up when requests run at the same time.
- **Try it:** `uv run manage.py test`, or one file with `uv run manage.py test tests.test_orders`
- **Also covered:** one test compares the Postman collection with the URLs in the code, and fails when an endpoint is missing from either.
- **Exercise:** in `catalog/views.py`, change `save(update_fields=...)` to `save()`. Which test fails, and what would have happened in real life?

## Where to go next

1. **Django REST Framework:** rebuild the same endpoints. Serializers replace `serializers.py` and `assign_fields`, exception handling replaces `api_errors`, and viewsets replace the views. The tests and the Postman collection show whether you kept the behaviour.
2. **Authentication and authorization:** create a custom user model before installing `django.contrib.auth`, then add login, permissions and roles.
3. **Django admin:** needs users, so it follows authentication. Orders with inline items and a "mark as shipped" action are good first exercises.
