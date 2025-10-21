from enum import Enum

import subprocess, os, re, codecs
import logging, importlib

logger = logging.getLogger(__name__)

class DumpMode(Enum):
    WRITE = "w"
    APPEND = "a"
    EXCLUSIVE_CREATION = "x"
    READ = "r"

class ExtensionNotInferredError(Exception):
    def __init__(self):
        pass

    def __str__(self):
        return "extension of file cannot be infered. put proper filename or format."

class CharsetNotInferredError(Exception):
    def __init__(self, stdout):
        self.msg = "".join(stdout.split(":")[1:])[1:]
        pass
    def __str__(self):
        return "charset of file cannot be inferred. ERROR msg : {}".format(self.msg)


"""
detect file is binary or not(text).
may raise CharsetNotInferredError or FileNotFoundError
"""
def _is_binary(file):
    """TODO: Implement this function"""
    try:
        # Read a chunk of the file to check for binary content
        chunk_size = 1024
        if hasattr(file, 'read'):
            # If file is already a file object
            current_pos = file.tell()
            chunk = file.read(chunk_size)
            file.seek(current_pos)  # Reset file position
        else:
            # If file is a file path
            with open(file, 'rb') as f:
                chunk = f.read(chunk_size)
        
        # Check for null bytes which are common in binary files
        if b'\x00' in chunk:
            return True
        
        # Check if the chunk can be decoded as text
        try:
            chunk.decode('utf-8')
            return False
        except UnicodeDecodeError:
            return True
            
    except (IOError, OSError):
        # If we can't read the file, assume it's binary
        return True


def _extract_extension(file):
    return os.path.splitext(file)[1][1:]


"""
may raise ExtensionInferenceError
"""
def _invoke(dump_mode: DumpMode, file=None, fmt=None):
    ext = _extract_extension(file) if file else fmt
    if ext is None: raise ExtensionNotInferredError
    target = importlib.import_module(ext)
    logger.debug("module : {}".format(target))
    # "[load|dump]s?"
    method_mappings = dict(zip(list("rawx"), ["load"] + ["dump"] * 3))
    return getattr(target, method_mappings[dump_mode.value] + 's' * (not file))

"""
generalized [load|dump]s? function
"""
def loadump(dump_mode: DumpMode, *, obj=None, file=None, fmt = None, encoding=None, errors=None, **kwargs):

    kwargs.update(
        dict(
            encoding=encoding,
            errors=errors,
            obj=obj,
        )
    )
    kwargs = {k: v for k, v in kwargs if k is not None}

    if file is None:
        return _invoke(dump_mode=dump_mode, fmt=fmt)(**kwargs)
    else:
        if not os.path.exists(file): raise FileNotFoundError
        mode = dump_mode.value + ("b" if _is_binary(file) else "")
        with codecs.open(file, mode=mode, encoding=encoding, errors=errors) as fp:
            return _invoke(dump_mode=dump_mode, file=file, fmt=fmt)(fp=fp, **kwargs)
