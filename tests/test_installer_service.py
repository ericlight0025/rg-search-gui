import unittest
from unittest.mock import patch

from rg_search_gui import installer_service


class InstallerServiceTests(unittest.TestCase):
    def test_missing_winget_reports_failure(self):
        with patch.object(installer_service, "which_outside_cwd", return_value=None):
            result = installer_service.install_ripgrep_with_winget(lambda _: None)
        self.assertFalse(result.success)

    def test_runs_winget_by_full_path(self):
        full = r"C:\Users\me\AppData\Local\Microsoft\WindowsApps\winget.exe"

        class FakeProc:
            stdout = None
            returncode = 0

            def wait(self, *a, **k):
                return 0

        with patch.object(installer_service, "which_outside_cwd", return_value=full), \
                patch.object(installer_service.subprocess, "Popen", return_value=FakeProc()) as popen:
            installer_service.install_ripgrep_with_winget(lambda _: None)
        self.assertEqual(popen.call_args[0][0][0], full)


if __name__ == "__main__":
    unittest.main()
