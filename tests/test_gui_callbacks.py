import inspect
import os
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

tk_stub = types.ModuleType("tkinter")
tk_stub.Tk = type("Tk", (), {})
tk_stub.filedialog = types.ModuleType("tkinter.filedialog")
tk_stub.ttk = types.ModuleType("tkinter.ttk")
sys.modules["tkinter"] = tk_stub
sys.modules["tkinter.filedialog"] = tk_stub.filedialog
sys.modules["tkinter.ttk"] = tk_stub.ttk

from ipoddrop.main import App


def _fake_self():
    fake = types.SimpleNamespace()
    fake.log_box = mock.MagicMock()
    return fake


class SafeWrapperTests(unittest.TestCase):
    def test_registration_does_not_call_handler(self):
        calls = []
        App._safe(_fake_self(), lambda: calls.append(1))
        self.assertEqual(calls, [])

    def test_wrapper_calls_handler_with_args_and_returns_value(self):
        wrapper = App._safe(_fake_self(), lambda *a: ("ok", a))
        self.assertEqual(wrapper("Download a queue"), ("ok", ("Download a queue",)))

    def test_wrapper_routes_errors_to_log_panel(self):
        fake = _fake_self()

        def boom():
            raise ValueError("bad")

        App._safe(fake, boom)()
        fake.log_box.insert.assert_called_once()
        args = fake.log_box.insert.call_args[0]
        self.assertIn("bad", args[1])
        self.assertEqual(args[2], "err")


class CallbackSignatureTests(unittest.TestCase):
    def test_tk_callbacks_accept_optional_arg(self):
        for name in ("on_mode_change", "on_download"):
            params = list(inspect.signature(getattr(App, name)).parameters.values())
            self.assertEqual(params[0].name, "self")
            self.assertTrue(
                any(p.default is not inspect.Parameter.empty for p in params[1:]),
                f"{name} must accept the arg tkinter passes (OptionMenu value / Entry event)",
            )


if __name__ == "__main__":
    unittest.main()
