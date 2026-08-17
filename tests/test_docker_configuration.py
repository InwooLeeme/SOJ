from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DockerApplicationConfigurationTest(unittest.TestCase):
    def test_application_image_is_ubuntu_2204(self):
        dockerfile = (ROOT / 'dockerfile').read_text()
        self.assertIn('FROM ubuntu:22.04', dockerfile)
        self.assertIn('python3.10', dockerfile)
        self.assertIn('pip install --no-cache-dir -r /tmp/requirements.txt', dockerfile)

    def test_build_context_excludes_local_secrets_and_virtualenv(self):
        dockerignore = (ROOT / '.dockerignore').read_text()
        for entry in ('site/.env', 'site/dmoj/local_settings.py', 'dmojsite', 'site/judge/configs'):
            with self.subTest(entry=entry):
                self.assertIn(entry, dockerignore)

    def test_docker_settings_use_service_names_and_linux_paths(self):
        settings = (ROOT / 'docker/django/local_settings.py').read_text()
        for value in (
            "'HOST': 'db'",
            'redis://redis:6379/1',
            "('bridge', 9998)",
            "'/problems'",
            "'/app/site/tmp/static'",
        ):
            with self.subTest(value=value):
                self.assertIn(value, settings)
        self.assertNotIn('/Users/', settings)

    def test_example_environment_contains_no_real_secret(self):
        example = (ROOT / '.env.docker.example').read_text()
        self.assertIn('JUDGE_KEY=change-me', example)
        self.assertNotIn('/Users/', example)
