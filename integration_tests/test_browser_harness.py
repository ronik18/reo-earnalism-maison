"""The browser helper itself (browser.py): an engine that cannot start fails its tests and leaves nothing running behind,
so that the classes after it still run."""
import os
import tempfile
import unittest
from unittest import mock

from django.test import SimpleTestCase

from integration_tests.browser import BrowserTestCase
from integration_tests.test_film_playback import browser_prerequisites


class EngineThatCannotStartTests(SimpleTestCase):
    databases = {"default"}  # the class under test is a live server test

    def test_playwright_is_stopped_when_the_engine_does_not_launch(self):
        sync_playwright = browser_prerequisites()

        class Missing(BrowserTestCase):
            engine = "firefox"

            def test_nothing(self):
                pass

        before = os.environ.get("DJANGO_ALLOW_ASYNC_UNSAFE")
        result = unittest.TestResult()
        # A browsers folder with nothing in it: the engine is named and not installed, on any machine.
        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {"PLAYWRIGHT_BROWSERS_PATH": empty}):
            unittest.defaultTestLoader.loadTestsFromTestCase(Missing).run(result)

        self.assertEqual((result.testsRun, len(result.errors), result.skipped), (0, 1, []), result.errors)
        self.assertIn("Executable doesn't exist", result.errors[0][1])
        self.assertEqual(os.environ.get("DJANGO_ALLOW_ASYNC_UNSAFE"), before)
        sync_playwright().start().stop()  # raises while another Playwright is still running on this thread
