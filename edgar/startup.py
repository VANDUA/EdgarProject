# Edgar Startup

from .dependencies import *
from .companion import EdgarCompanion

def _windowless_python_executable():
    interpreter = Path(sys.executable)
    if interpreter.name.casefold() == "python.exe":
        windowless_interpreter = interpreter.with_name("pythonw.exe")
        if windowless_interpreter.is_file():
            return windowless_interpreter
    return interpreter


def _request_administrator_access():
    if os.name != "nt":
        return True

    try:
        is_administrator = ctypes.windll.shell32.IsUserAnAdmin()
        interpreter = _windowless_python_executable()
        if is_administrator:
            if os.path.normcase(str(interpreter)) != os.path.normcase(
                sys.executable
            ):
                subprocess.Popen(
                    [str(interpreter), *sys.argv],
                    cwd=str(Path.cwd()),
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                return False
            return True

        result = ctypes.windll.shell32.ShellExecuteW(
            None,
            "runas",
            str(interpreter),
            subprocess.list2cmdline(sys.argv),
            str(Path.cwd()),
            1,
        )
    except (AttributeError, OSError, ctypes.ArgumentError) as error:
        message = f"Edgar couldn't request administrator access:\n{error}"
    else:
        if result > 32:
            return False
        message = (
            "Edgar couldn't restart with administrator access "
            f"(Windows error {result})."
        )

    ctypes.windll.user32.MessageBoxW(None, message, "Edgar", 0x10)
    return False


def _detach_from_console():
    if os.name == "nt":
        ctypes.windll.kernel32.FreeConsole()


if __name__ == "__main__":
    if _request_administrator_access():
        _detach_from_console()
        EdgarCompanion().run()