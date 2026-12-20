# This is Edgar's start file!

from edgar.startup import (
    _detach_from_console,
    _request_administrator_access,
)
from edgar.companion import EdgarCompanion


if __name__ == "__main__":
    if _request_administrator_access():
        _detach_from_console()
        EdgarCompanion().run()
