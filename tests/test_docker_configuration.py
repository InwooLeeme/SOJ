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

    def test_docker_uses_tracked_example_as_base_settings(self):
        dockerfile = (ROOT / 'dockerfile').read_text()
        self.assertIn(
            'COPY site/dmoj/settings.example.py /app/site/dmoj/settings.py',
            dockerfile,
        )

        web = self.compose_config()['services']['web']
        settings_mount = next(
            volume for volume in web['volumes']
            if volume['target'] == '/app/site/dmoj/settings.py'
        )
        self.assertTrue(settings_mount['source'].endswith('/site/dmoj/settings.example.py'))
        self.assertTrue(settings_mount['read_only'])

    def test_example_environment_contains_no_real_secret(self):
        example = (ROOT / '.env.docker.example').read_text()
        self.assertIn('JUDGE_KEY=change-me', example)
        self.assertNotIn('/Users/', example)

    def test_compose_defines_application_services(self):
        config = self.compose_config()
        self.assertEqual({'db', 'redis', 'web', 'celery', 'bridge', 'judge'}, set(config['services']))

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

        for django_service in ('web', 'celery', 'bridge'):
            with self.subTest(service=django_service):
                self.assertEqual(
                    'dmoj.settings',
                    config['services'][django_service]['environment']['DJANGO_SETTINGS_MODULE'],
                )

        self.assertEqual(
            ['python', 'manage.py', 'runserver', '0.0.0.0:8000'],
            config['services']['web']['command'],
        )

    def test_example_environment_enables_local_static_serving(self):
        example = (ROOT / '.env.docker.example').read_text()
        self.assertIn('DEBUG=True', example)

    def test_judge_uses_arm64_tier1_runtime_without_embedded_secret(self):
        dockerfile = (ROOT / 'docker/judge/Dockerfile').read_text()
        config = (ROOT / 'docker/judge/judge.yml').read_text()
        self.assertIn('FROM dmoj/runtimes-tier1:aarch64-latest', dockerfile)
        self.assertIn('git fetch --depth 1 origin "${DMOJ_JUDGE_COMMIT}"', dockerfile)
        self.assertNotIn('github.com/DMOJ/judge-server/archive', dockerfile)
        self.assertIn('/problems/*', config)
        self.assertNotIn('key:', config)
        self.assertNotIn('amd64', config)
        self.assertNotIn('x86_64', config)

    def test_compose_judge_is_internal_and_has_only_ptrace_capability(self):
        judge = self.compose_config()['services']['judge']
        self.assertEqual(['SYS_PTRACE'], judge['cap_add'])
        self.assertNotIn('ports', judge)
        self.assertEqual('run', judge['command'][0])
        self.assertNotIn('-p15001', judge['command'])
        self.assertNotIn('-s', judge['command'])

    def test_docker_guide_contains_complete_local_setup_sequence(self):
        guide = (ROOT / 'DOCKER.md').read_text()
        for command in (
            'cp .env.docker.example .env.docker',
            'mkdir -p problems',
            'docker compose --env-file .env.docker build',
            'python manage.py migrate',
            'python manage.py collectstatic --noinput',
            'python manage.py addjudge',
            'python manage.py createsuperuser',
            'docker compose --env-file .env.docker up -d',
        ):
            with self.subTest(command=command):
                self.assertIn(command, guide)
