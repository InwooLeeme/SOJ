import json
import os
from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DockerApplicationConfigurationTest(unittest.TestCase):
    @classmethod
    def compose_config(cls):
        environment = os.environ.copy()
        environment['SKOJ_ENV_FILE'] = str(ROOT / '.env.docker.example')
        result = subprocess.run(
            [
                'docker', 'compose',
                '--env-file', str(ROOT / '.env.docker.example'),
                '-f', str(ROOT / 'compose.yaml'),
                'config', '--format', 'json',
            ],
            cwd=ROOT,
            env=environment,
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(result.stdout)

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

    def test_compose_defines_application_services(self):
        config = self.compose_config()
        self.assertEqual({'db', 'redis', 'web', 'celery', 'bridge'}, set(config['services']))

        web_ports = config['services']['web']['ports']
        self.assertTrue(any(
            port.get('host_ip') == '127.0.0.1'
            and str(port.get('published')) == '8000'
            and int(port.get('target')) == 8000
            for port in web_ports
        ))

        for internal_service in ('db', 'redis', 'bridge'):
            with self.subTest(service=internal_service):
                self.assertNotIn('ports', config['services'][internal_service])
