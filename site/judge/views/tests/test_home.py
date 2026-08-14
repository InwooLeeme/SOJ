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

    def test_footer_removed(self):
        content = self.response.content.decode()
        self.assertNotIn('<footer>', content)
        self.assertNotIn('서비스 표준약관', content)
        self.assertNotIn('JBNU and ALPS', content)

    def test_text_logo_replaces_image(self):
        content = self.response.content.decode()
        self.assertIn('<span class="site-logo">SKOJ</span>', content)
        self.assertNotIn('Litmuslogosvg', content)
        self.assertNotIn('data-site-logo', content)

    def test_active_nav_uses_brand_colors(self):
        content = self.response.content.decode()
        self.assertIn('border-bottom: 3px solid var(--brand-orange)', content)

    def test_home_marks_assignments_active(self):
        content = self.response.content.decode()
        self.assertIn("assignmentsLink.classList.add('active')", content)
