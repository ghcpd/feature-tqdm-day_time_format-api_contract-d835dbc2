"""An example of wrapping manual tqdm updates for `requests.get`.
See also: tqdm_wget.py.

Usage:
    tqdm_requests.py [options]

Options:
-h, --help
    Print this help message and exit
-u URL, --url URL  : string, optional
    The url to fetch.
    [default: https://caspersci.uk.to/matryoshka.zip]
-o FILE, --output FILE  : string, optional
    The local file path in which to save the url [default: /dev/null].
"""

import sys
from os import devnull

import requests
from docopt import docopt

from tqdm.auto import tqdm
from tqdm.contrib import download_progress
from tqdm.utils import CallbackIOWrapper


def format_download_summary(total_bytes, elapsed_s):
    """Format a human-readable download summary with IEC binary units."""
    size_str = tqdm.format_sizeof(total_bytes, suffix='B', divisor=1024)
    if elapsed_s > 0:
        speed = total_bytes / elapsed_s
        speed_str = tqdm.format_sizeof(speed, suffix='B/s', divisor=1024)
    else:
        speed_str = "N/A"
    return f"Downloaded {size_str} in {tqdm.format_interval(elapsed_s)} ({speed_str})"


def download_with_progress(url, output_path, desc=None, chunk_size=4096):
    """Download a URL to a file with tqdm progress display and summary.

    Parameters
    ----------
    url : str
        The URL to download.
    output_path : str
        Local file path for saving the download.
    desc : str, optional
        Description for the progress bar.
    chunk_size : int, optional
        Size of download chunks in bytes [default: 4096].

    Returns
    -------
    dict
        Download summary with 'total_bytes', 'elapsed', and 'summary' keys.
    """
    response = requests.get(url, stream=True)
    content_length = int(response.headers.get('content-length', 0))

    if desc is None:
        desc = url.replace('/', ' ').split()[-1]

    total_bytes = 0
    with open(output_path, "wb") as fout:
        with tqdm(
            unit='B', unit_scale=True, unit_divisor=1024, miniters=1,
            desc=desc, total=content_length
        ) as pbar:
            start_t = pbar._time()
            for chunk in response.iter_content(chunk_size=chunk_size):
                fout.write(chunk)
                total_bytes += len(chunk)
                pbar.update(len(chunk))
            elapsed = pbar._time() - start_t

    summary = format_download_summary(total_bytes, elapsed)
    return {'total_bytes': total_bytes, 'elapsed': elapsed, 'summary': summary}


def download_with_wrapattr(url, output_path, desc=None, chunk_size=4096):
    """Download using tqdm.wrapattr for simpler progress wrapping.

    Parameters
    ----------
    url : str
        The URL to download.
    output_path : str
        Local file path for saving the download.
    desc : str, optional
        Description for the progress bar.
    chunk_size : int, optional
        Size of download chunks in bytes [default: 4096].

    Returns
    -------
    dict
        Download summary with 'total_bytes', 'elapsed', and 'summary' keys.
    """
    response = requests.get(url, stream=True)
    content_length = int(response.headers.get('content-length', 0))

    if desc is None:
        desc = url.replace('/', ' ').split()[-1]

    with tqdm.wrapattr(
        open(output_path, "wb"), "write",
        unit='B', unit_scale=True, unit_divisor=1024, miniters=1,
        desc=desc, total=content_length
    ) as fout:
        for chunk in response.iter_content(chunk_size=chunk_size):
            fout.write(chunk)

    total_bytes = fout.bytes_total if hasattr(fout, 'bytes_total') else 0
    summary = format_download_summary(total_bytes, 0)
    return {'total_bytes': total_bytes, 'elapsed': 0, 'summary': summary}


def download_with_contrib(url, output_path, desc=None, chunk_size=4096):
    """Download using tqdm.contrib.download_progress helper.

    Parameters
    ----------
    url : str
        The URL to download.
    output_path : str
        Local file path for saving the download.
    desc : str, optional
        Description for the progress bar.
    chunk_size : int, optional
        Size of download chunks in bytes [default: 4096].

    Returns
    -------
    dict
        Download summary with 'total_bytes', 'elapsed', and 'summary' keys.
    """
    response = requests.get(url, stream=True)
    content_length = int(response.headers.get('content-length', 0))

    if desc is None:
        desc = url.replace('/', ' ').split()[-1]

    with open(output_path, "wb") as fout:
        with download_progress(fout, method="write", total=content_length,
                               desc=desc) as wrapped:
            for chunk in response.iter_content(chunk_size=chunk_size):
                wrapped.write(chunk)

    total_bytes = wrapped.bytes_total if hasattr(wrapped, 'bytes_total') else 0
    summary = format_download_summary(total_bytes, 0)
    return {'total_bytes': total_bytes, 'elapsed': 0, 'summary': summary}


if __name__ == '__main__':
    opts = docopt(__doc__)

    eg_link = opts['--url']
    eg_file = eg_link.replace('/', ' ').split()[-1]
    eg_out = opts['--output'].replace("/dev/null", devnull)

    # Method 1: Manual progress tracking with download summary
    result = download_with_progress(eg_link, eg_out, desc=eg_file)
    sys.stderr.write(result['summary'] + '\n')

    # Method 2: Using wrapattr for simpler progress wrapping
    result = download_with_wrapattr(eg_link, eg_out, desc=eg_file)
    sys.stderr.write(result['summary'] + '\n')

    # Method 3: Using contrib download_progress helper
    result = download_with_contrib(eg_link, eg_out, desc=eg_file)
    sys.stderr.write(result['summary'] + '\n')
