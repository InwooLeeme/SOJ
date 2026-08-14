from django.test import TestCase, override_settings


@override_settings(COMPRESS_ENABLED=False)
class HomePageTestCase(TestCase):
    def setUp(self):
        self.response = self.client.get('/')

    def test_home_renders(self):
        self.assertEqual(self.response.status_code, 200)

    def test_site_long_name_in_og_meta(self):
        self.assertContains(self.response, 'SKALA Online Judge')

    def test_brand_tokens_defined(self):
        content = self.response.content.decode()
        self.assertIn('--brand-red: #EA002C;', content)
        self.assertIn('--brand-orange: #F47725;', content)
