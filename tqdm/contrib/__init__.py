"""
Thin wrappers around common functions.

Subpackages contain potentially unstable extensions.
"""
from contextlib import contextmanager
from warnings import warn

from ..auto import tqdm as tqdm_auto
from ..std import TqdmDeprecationWarning, tqdm
from ..utils import CallbackIOWrapper, ObjectWrapper

__author__ = {"github.com/": ["casperdcl"]}
__all__ = ['tenumerate', 'tzip', 'tmap', 'DummyTqdmFile', 'download_progress']


class DummyTqdmFile(ObjectWrapper):
    """Dummy file-like that will write to tqdm"""

    def __init__(self, wrapped):
        super().__init__(wrapped)
        self._buf = []

    def write(self, x, nolock=False):
        nl = b"\n" if isinstance(x, bytes) else "\n"
        pre, sep, post = x.rpartition(nl)
        if sep:
            blank = type(nl)()
            tqdm.write(blank.join(self._buf + [pre, sep]),
                       end=blank, file=self._wrapped, nolock=nolock)
            self._buf = [post]
        else:
            self._buf.append(x)

    def __del__(self):
        if self._buf:
            blank = type(self._buf[0])()
            try:
                tqdm.write(blank.join(self._buf), end=blank, file=self._wrapped)
            except (OSError, ValueError):
                pass


@contextmanager
def download_progress(stream, method="write", total=None, desc=None,
                      chunk_size=4096, tqdm_class=tqdm_auto, **tqdm_kwargs):
    """
    Context manager for tracking download/upload progress on a stream.

    Wraps a file-like object's read() or write() method with progress
    tracking, using binary unit formatting (IEC prefixes).

    Parameters
    ----------
    stream : file-like
        The file object to wrap.
    method : str, optional
        Which method to wrap: "read" or "write" [default: "write"].
    total : int, optional
        Total expected bytes.
    desc : str, optional
        Description for the progress bar.
    chunk_size : int, optional
        Suggested chunk size for iterating [default: 4096].
    tqdm_class : tqdm class, optional
        The tqdm class to use [default: tqdm.auto.tqdm].
    **tqdm_kwargs
        Additional keyword arguments passed to the tqdm constructor.

    Yields
    ------
    CallbackIOWrapper
        The wrapped stream with progress tracking.

    Examples
    --------
    >>> with open("output.bin", "wb") as f:
    ...     with download_progress(f, total=1024, desc="downloading") as wrapped:
    ...         wrapped.write(data)
    """
    tqdm_kwargs.setdefault('unit', 'B')
    tqdm_kwargs.setdefault('unit_scale', True)
    tqdm_kwargs.setdefault('unit_divisor', 1024)
    tqdm_kwargs.setdefault('miniters', 1)

    with tqdm_class(total=total, desc=desc, **tqdm_kwargs) as pbar:
        wrapper = CallbackIOWrapper(pbar.update, stream, method)
        wrapper.wrapper_setattr('_tqdm', pbar)
        yield wrapper


def builtin_iterable(func):
    """Returns `func`"""
    warn("This function has no effect, and will be removed in tqdm==5.0.0",
         TqdmDeprecationWarning, stacklevel=2)
    return func


def tenumerate(iterable, start=0, total=None, tqdm_class=tqdm_auto, **tqdm_kwargs):
    """
    Equivalent of `numpy.ndenumerate` or builtin `enumerate`.

    Parameters
    ----------
    tqdm_class  : [default: tqdm.auto.tqdm].
    """
    try:
        import numpy as np
    except ImportError:
        pass
    else:
        if isinstance(iterable, np.ndarray):
            return tqdm_class(np.ndenumerate(iterable), total=total or iterable.size,
                              **tqdm_kwargs)
    return enumerate(tqdm_class(iterable, total=total, **tqdm_kwargs), start)


def tzip(iter1, *iter2plus, **tqdm_kwargs):
    """
    Equivalent of builtin `zip`.

    Parameters
    ----------
    tqdm_class  : [default: tqdm.auto.tqdm].
    """
    kwargs = tqdm_kwargs.copy()
    tqdm_class = kwargs.pop("tqdm_class", tqdm_auto)
    yield from zip(tqdm_class(iter1, **kwargs), *iter2plus)


def tmap(function, *sequences, **tqdm_kwargs):
    """
    Equivalent of builtin `map`.

    Parameters
    ----------
    tqdm_class  : [default: tqdm.auto.tqdm].
    """
    for i in tzip(*sequences, **tqdm_kwargs):
        yield function(*i)
