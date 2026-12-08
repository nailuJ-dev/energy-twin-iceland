"""Embedded, trusted worker bootstrap; not a sandbox or client input.

Invoked by Rust with Python -I -c, deadline, absolute script path, script args.
The outer Rust wall deadline and pipe caps remain authoritative.
"""
import os
import runpy
import sys


def lower(resource, kind, requested):
    soft, hard = resource.getrlimit(kind)
    cap = min([requested] + [v for v in (soft, hard) if v != resource.RLIM_INFINITY])
    resource.setrlimit(kind, (cap, cap))


def main():
    seconds = int(sys.argv[1])
    if not 1 <= seconds <= 180:
        raise ValueError('invalid outer worker deadline')
    if os.name == 'posix':
        import resource
        os.umask(0o077)
        lower(resource, resource.RLIMIT_CORE, 0)
        lower(resource, resource.RLIMIT_CPU, seconds + 2)
        lower(resource, resource.RLIMIT_FSIZE, 64 * 1024**2)
        # macOS does not reliably enforce address-space limits. Do not claim it.
        if sys.platform.startswith('linux'):
            lower(resource, resource.RLIMIT_AS, 2 * 1024**3)
    script = os.path.abspath(sys.argv[2])
    sys.argv = [script, *sys.argv[3:]]
    runpy.run_path(script, run_name='__main__')


if __name__ == '__main__':
    main()
