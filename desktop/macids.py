"""Optional macOS copy IDs. Use open file descriptors, never a second pathname lookup."""

import ctypes as c
import errno
import sys

NAME = b"io.github.scweos.TidyStage.copy"
if sys.platform == "darwin":
    lib = c.CDLL(None, use_errno=True)
    lib.fgetxattr.restype = c.c_ssize_t
    lib.fgetxattr.argtypes = [
        c.c_int,
        c.c_char_p,
        c.c_void_p,
        c.c_size_t,
        c.c_uint32,
        c.c_int,
    ]
    lib.fsetxattr.argtypes = lib.fgetxattr.argtypes
    lib.fremovexattr.argtypes = [c.c_int, c.c_char_p, c.c_int]


def read(fd):
    value = c.create_string_buffer(80)
    n = lib.fgetxattr(fd, NAME, value, len(value), 0, 0)
    if n < 0:
        return "" if c.get_errno() == getattr(errno, "ENOATTR", 93) else None
    try:
        token = value.raw[:n].decode("ascii")
        return token if n == 65 and token[32] == "." else None
    except UnicodeError:
        return None


def write(fd, old, new):
    if old is None or read(fd) != old:
        return False
    data = new.encode("ascii")
    return (
        lib.fsetxattr(fd, NAME, data, len(data), 0, 4 if old else 2) == 0
        and read(fd) == new
    )


def remove(fd, expected):
    return bool(
        expected and read(fd) == expected and lib.fremovexattr(fd, NAME, 0) == 0
    )
