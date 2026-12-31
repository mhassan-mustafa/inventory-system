"""
Keep the Postman collection and the code in step.

These tests fail when an endpoint exists in only one of the two. They compare
URLs and methods. Descriptions and examples still need a human check.
"""

import json
import re

from django.conf import settings
from django.test import SimpleTestCase
from django.urls import Resolver404, get_resolver, resolve

COLLECTION = settings.BASE_DIR / "docs/api/inventory-system.postman_collection.json"


def api_url_names(resolver=None, namespace=""):
    """List every named URL under /api/, for example "catalog:product-list"."""
    names = set()
    for entry in (resolver or get_resolver()).url_patterns:
        if hasattr(entry, "url_patterns"):
            names |= api_url_names(entry, f"{entry.namespace}:")
        elif entry.name:
            names.add(namespace + entry.name)
    return names


class PostmanCollectionTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        collection = json.loads(COLLECTION.read_text())
        cls.items = [item for folder in collection["item"] for item in folder["item"]]

    def url_name(self, item):
        path = "/".join(item["request"]["url"]["path"])
        return resolve("/api/" + re.sub(r"\{\{\w+\}\}", "1", path)).view_name

    def test_every_documented_url_exists(self):
        for item in self.items:
            with self.subTest(request=item["name"]):
                try:
                    self.url_name(item)
                except Resolver404:
                    self.fail("This URL does not exist in Django.")

    def test_every_endpoint_and_method_is_documented(self):
        documented = {(self.url_name(i), i["request"]["method"]) for i in self.items}
        # The same view with an optional path argument. One request covers both.
        names = api_url_names() - {"core:request-info"}

        self.assertEqual(names, {name for name, _ in documented})
        for kind in ("category", "product", "supplier", "customer"):
            app = "orders" if kind == "customer" else "catalog"
            for name, method in [
                (f"{app}:{kind}-list", "GET"),
                (f"{app}:{kind}-list", "POST"),
                (f"{app}:{kind}-detail", "GET"),
                (f"{app}:{kind}-detail", "PATCH"),
                (f"{app}:{kind}-detail", "DELETE"),
            ]:
                self.assertIn((name, method), documented)

    def test_every_request_has_a_description_and_an_example(self):
        for item in self.items:
            with self.subTest(request=item["name"]):
                self.assertTrue(item["request"].get("description"))
                self.assertTrue(item["response"])
