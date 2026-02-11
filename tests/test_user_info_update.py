"""
测试用户信息和广告账户更新功能

测试内容:
1. 测试获取用户信息 API
2. 测试获取授权广告账户列表 API
3. 测试授权回调（含用户信息）
4. 测试更新广告账户列表功能
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.services.tiktok_client import TikTokAPIClient
from src.services.auth_service import AuthService
from src.services.data_sync_service import DataSyncService
from src.utils.database import SessionLocal
from src.utils.logger import logger


def test_get_user_info(access_token: str):
    """
    测试 1: 获取用户信息

    API: /user/info/
    """
    print("\n" + "="*80)
    print("Test 1: Get User Info")
    print("="*80)

    try:
        api_client = TikTokAPIClient(access_token=access_token)
        user_info = api_client.get_user_info()

        print("✓ User info retrieved successfully")
        print(f"  User ID: {user_info.get('user_id')}")
        print(f"  Display Name: {user_info.get('display_name')}")
        print(f"  Email: {user_info.get('email')}")
        print(f"  Create Time: {user_info.get('create_time')}")
        print(f"  Avatar URL: {user_info.get('avatar_url')}")

        return {
            'success': True,
            'user_info': user_info
        }

    except Exception as e:
        print(f"✗ Failed to get user info: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def test_get_authorized_advertisers(access_token: str):
    """
    测试 2: 获取授权的广告账户列表

    API: /oauth2/advertiser/get/
    """
    print("\n" + "="*80)
    print("Test 2: Get Authorized Advertisers")
    print("="*80)

    try:
        api_client = TikTokAPIClient(access_token=access_token)
        advertiser_ids = api_client.get_authorized_advertisers()

        print("✓ Advertiser list retrieved successfully")
        print(f"  Total Advertisers: {len(advertiser_ids)}")
        print(f"  Advertiser IDs: {advertiser_ids}")

        return {
            'success': True,
            'advertiser_count': len(advertiser_ids),
            'advertiser_ids': advertiser_ids
        }

    except Exception as e:
        print(f"✗ Failed to get advertisers: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def test_update_advertiser_list(access_token: str):
    """
    测试 3: 更新广告账户列表

    功能: DataSyncService.update_advertiser_list_for_token()
    """
    print("\n" + "="*80)
    print("Test 3: Update Advertiser List")
    print("="*80)

    db = SessionLocal()

    try:
        sync_service = DataSyncService(db, access_token=access_token)
        result = sync_service.update_advertiser_list_for_token()

        print("✓ Advertiser list updated successfully")
        print(f"  Total Advertisers: {result['advertiser_count']}")
        print(f"  Synced: {result['synced_count']}")
        print(f"  Failed: {result['failed_count']}")
        print(f"  Advertiser IDs: {result['advertiser_ids']}")

        # Verify database update
        from src.models.models import AuthToken
        token_record = db.query(AuthToken).filter(
            AuthToken.access_token == access_token
        ).first()

        if token_record:
            print(f"\n  Database Verification:")
            print(f"    Token ID: {token_record.id}")
            print(f"    User ID: {token_record.user_id}")
            print(f"    Display Name: {token_record.display_name}")
            print(f"    Advertiser IDs in DB: {token_record.advertiser_ids}")

        return {
            'success': True,
            'result': result
        }

    except Exception as e:
        print(f"✗ Failed to update advertiser list: {e}")
        return {
            'success': False,
            'error': str(e)
        }
    finally:
        db.close()


def test_user_auth_flow(auth_code: str):
    """
    测试 4: 完整授权流程（含用户信息）

    功能: AuthService.handle_callback()
    """
    print("\n" + "="*80)
    print("Test 4: Complete Auth Flow with User Info")
    print("="*80)

    db = SessionLocal()

    try:
        auth_service = AuthService(db)
        result = auth_service.handle_callback(auth_code)

        print("✓ Authorization completed successfully")
        print(f"  Success: {result['success']}")
        print(f"  User ID: {result['user_id']}")
        print(f"  Display Name: {result['display_name']}")
        print(f"  Email: {result['email']}")
        print(f"  Advertisers: {len(result['advertiser_ids'])}")
        print(f"  Expires At: {result['expires_at']}")

        # Verify database
        from src.models.models import AuthToken
        token_record = db.query(AuthToken).filter(
            AuthToken.user_id == result['user_id']
        ).first()

        print(f"\n  Database Verification:")
        print(f"    Token ID: {token_record.id}")
        print(f"    User ID: {token_record.user_id}")
        print(f"    Display Name: {token_record.display_name}")
        print(f"    Email: {token_record.email}")
        print(f"    User Create Time: {token_record.user_create_time}")
        print(f"    Advertiser Count: {len(token_record.advertiser_ids) if token_record.advertiser_ids else 0}")

        return {
            'success': True,
            'result': result
        }

    except Exception as e:
        print(f"✗ Authorization failed: {e}")
        return {
            'success': False,
            'error': str(e)
        }
    finally:
        db.close()


def test_database_user_uniqueness():
    """
    测试 5: 验证 user_id 唯一性
    """
    print("\n" + "="*80)
    print("Test 5: Verify user_id Uniqueness")
    print("="*80)

    db = SessionLocal()

    try:
        from src.models.models import AuthToken

        # 查询所有用户
        all_users = db.query(AuthToken.user_id).filter(
            AuthToken.user_id.isnot(None)
        ).all()

        user_ids = [u.user_id for u in all_users]
        unique_user_ids = set(user_ids)

        print(f"  Total records with user_id: {len(user_ids)}")
        print(f"  Unique user_ids: {len(unique_user_ids)}")

        if len(user_ids) == len(unique_user_ids):
            print("✓ user_id uniqueness verified")
            return {'success': True, 'unique': True}
        else:
            print("✗ Duplicate user_ids found!")
            duplicates = [uid for uid in user_ids if user_ids.count(uid) > 1]
            print(f"  Duplicates: {set(duplicates)}")
            return {'success': False, 'unique': False, 'duplicates': duplicates}

    except Exception as e:
        print(f"✗ Failed to verify uniqueness: {e}")
        return {'success': False, 'error': str(e)}
    finally:
        db.close()


def run_all_tests(access_token: str = None, auth_code: str = None):
    """
    运行所有测试

    Args:
        access_token: 有效的 access token（用于测试 1, 2, 3）
        auth_code: 授权码（用于测试 4）
    """
    print("\n" + "="*80)
    print("Running User Info and Advertiser Update Tests")
    print("="*80)

    results = {}

    # Test 1: Get User Info
    if access_token:
        results['test_1'] = test_get_user_info(access_token)
    else:
        print("\nSkipping Test 1: No access_token provided")

    # Test 2: Get Authorized Advertisers
    if access_token:
        results['test_2'] = test_get_authorized_advertisers(access_token)
    else:
        print("\nSkipping Test 2: No access_token provided")

    # Test 3: Update Advertiser List
    if access_token:
        results['test_3'] = test_update_advertiser_list(access_token)
    else:
        print("\nSkipping Test 3: No access_token provided")

    # Test 4: Complete Auth Flow
    if auth_code:
        results['test_4'] = test_user_auth_flow(auth_code)
    else:
        print("\nSkipping Test 4: No auth_code provided")

    # Test 5: Database Uniqueness
    results['test_5'] = test_database_user_uniqueness()

    # Summary
    print("\n" + "="*80)
    print("Test Summary")
    print("="*80)

    passed = sum(1 for r in results.values() if r.get('success'))
    total = len(results)

    print(f"Tests Passed: {passed}/{total}")
    print("\nDetailed Results:")
    for test_name, result in results.items():
        status = "✓ PASS" if result.get('success') else "✗ FAIL"
        print(f"  {test_name}: {status}")

    return results


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Test user info and advertiser update features')
    parser.add_argument('--access-token', '-t', help='Valid access token')
    parser.add_argument('--auth-code', '-c', help='Authorization code from OAuth callback')

    args = parser.parse_args()

    if not args.access_token and not args.auth_code:
        print("Error: Please provide either --access-token or --auth-code")
        print("\nUsage:")
        print("  # Test with access token (Tests 1, 2, 3, 5)")
        print("  python tests/test_user_info_update.py --access-token YOUR_TOKEN")
        print("\n  # Test with auth code (Tests 4, 5)")
        print("  python tests/test_user_info_update.py --auth-code YOUR_AUTH_CODE")
        print("\n  # Test with both")
        print("  python tests/test_user_info_update.py --access-token YOUR_TOKEN --auth-code YOUR_AUTH_CODE")
        sys.exit(1)

    run_all_tests(
        access_token=args.access_token,
        auth_code=args.auth_code
    )
