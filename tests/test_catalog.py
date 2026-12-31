import io
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from catalog import views
from catalog.models import Category, Product, Supplier
from inventory.models import StockMovement
from inventory.services import change_stock

from .factories import make_category, make_product


# TestCase wraps each test in a transaction and rolls it back afterwards, so
# tests never see each other's data.
class CategoryTests(TestCase):
    def test_slug_is_generated_and_kept_after_renaming(self):
        category = make_category(name="Home Office")
        category.name = "Office"
        category.save()

        self.assertEqual(category.slug, "home-office")

    def test_create(self):
        response = self.client.post(
            "/api/categories/", {"name": "Printers"}, content_type="application/json"
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Category.objects.filter(slug="printers").exists())

    def test_invalid_bodies_return_400(self):
        make_category(name="Taken")
        bodies = [
            "{bad json",
            "[]",
            "{}",
            '{"name": null}',
            '{"name": "Taken"}',
            '{"name": "A", "id": 1}',
        ]
        for body in bodies:
            # subTest reports each case separately instead of stopping at the first.
            with self.subTest(body=body):
                response = self.client.post(
                    "/api/categories/", body, content_type="application/json"
                )
                self.assertEqual(response.status_code, 400)

    def test_category_with_products_cannot_be_deleted(self):
        category = make_product().category

        response = self.client.delete(f"/api/categories/{category.pk}/")

        self.assertEqual(response.status_code, 409)

    def test_unsupported_method_returns_405(self):
        self.assertEqual(self.client.put("/api/categories/").status_code, 405)


class ProductTests(TestCase):
    def patch(self, product, data):
        return self.client.patch(
            f"/api/products/{product.pk}/", data, content_type="application/json"
        )

    def test_create_accepts_price_as_number(self):
        data = {"category_id": make_category().pk, "name": "Pen", "sku": "PEN", "price": 9.99}

        response = self.client.post("/api/products/", data, content_type="application/json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["price"], "9.99")

    def test_negative_price_is_rejected(self):
        self.assertEqual(self.patch(make_product(), {"price": "-1"}).status_code, 400)

    def test_category_can_be_changed(self):
        product, category = make_product(), make_category()

        response = self.patch(product, {"category_id": category.pk})

        self.assertEqual(response.json()["category"]["id"], category.pk)

    def test_stock_cannot_be_written_directly(self):
        self.assertEqual(self.patch(make_product(), {"stock_quantity": 5}).status_code, 400)

    def test_edit_does_not_undo_a_stock_change_made_meanwhile(self):
        product = make_product(stock_quantity=10)
        assign_fields = views.assign_fields

        def sell_during_edit(*args):
            change_stock(product.pk, -4, StockMovement.Kind.ADJUSTMENT)
            return assign_fields(*args)

        # Run a stock change after the view loaded the product, but before it saves.
        with mock.patch.object(views, "assign_fields", sell_during_edit):
            self.patch(product, {"name": "Renamed"})

        product.refresh_from_db()
        self.assertEqual((product.name, product.stock_quantity), ("Renamed", 6))

    def test_list_needs_the_same_queries_for_any_number_of_products(self):
        for _ in range(5):
            make_product()

        with self.assertNumQueries(2):  # COUNT for the pagination, then the page
            self.client.get("/api/products/")


class ProductFilterTests(TestCase):
    # Runs once for the class, which is faster than setUp() before every test.
    @classmethod
    def setUpTestData(cls):
        laptops = make_category(name="Laptops")
        make_product(name="Cheap laptop", price=300, stock_quantity=50, category=laptops)
        make_product(name="Good laptop", price=900, stock_quantity=2, category=laptops)
        make_product(name="Phone", price=500, stock_quantity=50)

    def names(self, query):
        return [p["name"] for p in self.client.get(f"/api/products/?{query}").json()["results"]]

    def test_filters(self):
        cases = {
            "search=LAPTOP": ["Cheap laptop", "Good laptop"],
            "search=laptop&max_price=500": ["Cheap laptop"],
            "low_stock=true": ["Good laptop"],
            "low_stock=false": ["Cheap laptop", "Phone"],
            "ordering=-price": ["Good laptop", "Phone", "Cheap laptop"],
            "page_size=2&page=2": ["Phone"],
        }
        for query, expected in cases.items():
            with self.subTest(query=query):
                self.assertEqual(self.names(query), expected)

    def test_invalid_parameters_return_400(self):
        for query in ["low_stock=maybe", "ordering=id", "page=99", "page_size=0", "min_price=NaN"]:
            with self.subTest(query=query):
                self.assertEqual(self.client.get(f"/api/products/?{query}").status_code, 400)


class SupplierTests(TestCase):
    def test_create_update_and_delete(self):
        created = self.client.post(
            "/api/suppliers/", {"name": "CableCo"}, content_type="application/json"
        )
        url = f"/api/suppliers/{created.json()['id']}/"
        updated = self.client.patch(url, {"phone": "123"}, content_type="application/json")

        self.assertEqual(updated.json()["phone"], "123")
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(Supplier.objects.exists())


class ProductImageTests(TestCase):
    def setUp(self):
        # Never write test files into the real media folder.
        self.media = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.media)
        settings_override = override_settings(MEDIA_ROOT=self.media)
        settings_override.enable()
        self.addCleanup(settings_override.disable)

        self.product = make_product()
        self.url = f"/api/products/{self.product.pk}/image/"

    def upload(self, name="photo.png", content=None):
        if content is None:
            buffer = io.BytesIO()
            Image.new("RGB", (10, 10)).save(buffer, "PNG")
            content = buffer.getvalue()
        # TestCase never commits, so on_commit callbacks must be run explicitly.
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(self.url, {"image": SimpleUploadedFile(name, content)})

    def stored_files(self):
        return [path for path in self.media.rglob("*") if path.is_file()]

    def test_replacing_an_image_removes_the_old_file(self):
        self.assertEqual(self.upload().status_code, 200)
        self.assertEqual(self.upload().status_code, 200)

        self.assertEqual(len(self.stored_files()), 1)

    def test_deleting_the_product_removes_its_file(self):
        self.upload()

        with self.captureOnCommitCallbacks(execute=True):
            Product.objects.get(pk=self.product.pk).delete()

        self.assertEqual(self.stored_files(), [])

    def test_invalid_files_are_rejected(self):
        self.assertEqual(self.upload(content=b"just text").status_code, 400)
        self.assertEqual(self.upload(name="photo.exe").status_code, 400)
        self.assertEqual(self.client.post(self.url).status_code, 400)
        self.assertEqual(self.stored_files(), [])
