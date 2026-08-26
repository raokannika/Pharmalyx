import unittest

try:
    from app.main import health_check
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False


class TestHealthEndpoint(unittest.TestCase):

    def test_health_check_function(self):
        if not FASTAPI_AVAILABLE:
            self.skipTest("fastapi module not installed in current environment")
        response = health_check()
        self.assertEqual(response, {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
