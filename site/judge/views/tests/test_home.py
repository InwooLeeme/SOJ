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


@override_settings(COMPRESS_ENABLED=False)
class HomeHeroTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        from judge.models import Language

        Language.objects.create(
            key='PY3', common_name='Python', ace='python', pygments='python3', extension='py',
        )
        Language.objects.create(
            key='CPP17', common_name='C++', ace='c_cpp', pygments='cpp', extension='cpp',
        )

    def setUp(self):
        self.response = self.client.get('/')

    def test_hero_copy(self):
        self.assertContains(self.response, 'SKALA Online Judge')
        self.assertContains(
            self.response, '프로그래밍 문제를 풀고 온라인으로 채점받을 수 있는 곳입니다.')

    def test_stat_labels(self):
        for label in ('문제', '사용자', '제출', '채점 언어'):
            self.assertContains(self.response, label)

    def test_language_count_is_called_not_repr(self):
        content = self.response.content.decode()
        self.assertIn('<span class="home-stat-value">2</span>', content)
        self.assertNotIn('bound method', content)
        self.assertNotIn('<function', content)

    def test_old_home_markup_removed(self):
        content = self.response.content.decode()
        self.assertNotIn('ONLINE JUDGE', content)
        self.assertNotIn('main_logo.png', content)
        self.assertNotIn('forms.gle', content)
