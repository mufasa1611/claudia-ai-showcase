"""When the demo opens its animation by itself. Nothing is really opened here."""
import os
import unittest
from unittest import mock

import demo


class OpenTests(unittest.TestCase):
    def viewer(self, platform, terminal=True, **environment):
        with mock.patch.object(demo.sys, "platform", platform), \
                mock.patch.object(demo.sys, "stdout", mock.Mock(isatty=lambda: terminal)), \
                mock.patch.dict(os.environ, environment, clear=True):
            return demo.has_viewer()

    def test_opens_on_an_ordinary_computer(self):
        self.assertTrue(self.viewer("win32"))
        self.assertTrue(self.viewer("darwin"))
        self.assertTrue(self.viewer("linux", DISPLAY=":0"))

    def test_stays_closed_without_a_person_or_a_screen(self):
        self.assertFalse(self.viewer("win32", CI="true"))
        self.assertFalse(self.viewer("linux", DISPLAY=":0", CODESPACES="true"))
        self.assertFalse(self.viewer("win32", SSH_CONNECTION="client"))
        self.assertFalse(self.viewer("linux"))
        self.assertFalse(self.viewer("win32", terminal=False))

    def test_a_missing_viewer_does_not_stop_the_demo(self):
        with mock.patch.object(demo.sys, "platform", "linux"), \
                mock.patch.object(demo.subprocess, "Popen", side_effect=FileNotFoundError):
            self.assertFalse(demo.open_picture("decision.gif"))


if __name__ == "__main__":
    unittest.main()
