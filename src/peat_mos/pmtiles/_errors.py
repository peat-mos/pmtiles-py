from dataclasses import is_dataclass


class Error(Exception):
    def __str__(self) -> str:
        if not is_dataclass(self):
            return super().__str__()
        cause = str(self.__cause__) if self.__cause__ is not None else ""
        return f"{self!r}: {cause}" if cause else repr(self)
