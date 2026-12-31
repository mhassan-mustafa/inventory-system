from django.test import Client, SimpleTestCase, TestCase, override_settings


# SimpleTestCase forbids database access, which keeps these tests fast.
class RequestTests(SimpleTestCase):
    def test_request_info_shows_path_and_query(self):
        data = self.client.get("/api/request-info/Ali/?tag=a&tag=b").json()

        self.assertEqual(data["path_argument"], "Ali")
        self.assertEqual(data["query_parameters"], {"tag": ["a", "b"]})

    def test_every_response_has_a_different_request_id(self):
        first = self.client.get("/api/request-info/")["X-Request-ID"]
        second = self.client.get("/api/request-info/")["X-Request-ID"]

        self.assertNotEqual(first, second)

    @override_settings(DEBUG=False)
    def test_unknown_url_returns_json(self):
        response = self.client.get("/api/nothing-here/")

        self.assertEqual(response.status_code, 404)
        self.assertIn("errors", response.json())


class CsrfTests(TestCase):
    def setUp(self):
        # The test client normally skips the CSRF check. Here we want it.
        self.client = Client(enforce_csrf_checks=True)

    def create_category(self, **headers):
        return self.client.post(
            "/api/categories/", {"name": "New"}, content_type="application/json", headers=headers
        )

    def test_write_without_token_is_rejected(self):
        self.assertEqual(self.create_category().status_code, 403)

    def test_write_with_token_is_accepted(self):
        token = self.client.get("/api/csrf/").json()["csrf_token"]

        self.assertEqual(self.create_category(**{"X-CSRFToken": token}).status_code, 201)
