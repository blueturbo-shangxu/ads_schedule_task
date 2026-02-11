#!/usr/bin/env python
"""
快速运行数据同步测试

使用方法:
    python tests/run_tests.py                    # 运行所有测试
    python tests/run_tests.py test_01           # 运行指定测试
    python tests/run_tests.py --verbose          # 详细输出
"""

import sys
sys.path.append(".")
import os
import argparse

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from tests.test_data_sync import run_tests, TestDataSync
import unittest


def main():
    parser = argparse.ArgumentParser(description='Run data sync tests')
    parser.add_argument('test_name', nargs='?', help='Specific test to run (e.g., test_01_sync_advertiser_info)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    parser.add_argument('--advertiser', '-a', help='Override test advertiser ID')

    args = parser.parse_args()

    # Override advertiser ID if specified
    if args.advertiser:
        TestDataSync.test_advertiser_id = args.advertiser
        print(f"Using advertiser ID: {args.advertiser}")

    # Run specific test or all tests
    if args.test_name:
        suite = unittest.TestSuite()
        suite.addTest(TestDataSync(args.test_name))
    else:
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromTestCase(TestDataSync)

    # Set verbosity
    verbosity = 2 if args.verbose else 1

    # Run tests
    runner = unittest.TextTestRunner(verbosity=verbosity)
    result = runner.run(suite)

    # Exit with appropriate code
    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == '__main__':
    main()
