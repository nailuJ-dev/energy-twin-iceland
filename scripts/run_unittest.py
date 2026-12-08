#!/usr/bin/env python3
"""Fail closed when unittest discovery finds no tests or silently skips tests."""
import argparse
import unittest


def run(start, *, stream=None):
    suite = unittest.defaultTestLoader.discover(start)
    if suite.countTestCases() == 0:
        print(f'FAIL: no tests discovered in {start}')
        return 1
    result = unittest.TextTestRunner(verbosity=2, stream=stream).run(suite)
    return int(not result.wasSuccessful() or bool(result.skipped) or bool(result.expectedFailures))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('start')
    raise SystemExit(run(parser.parse_args().start))
