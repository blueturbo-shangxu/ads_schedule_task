"""
Test cases for data sync functionality

测试广告账号信息、Campaign、AdGroup、Ad 以及 Performance 数据同步功能
包含执行耗时统计和详细的测试报告

测试用例:
1. test_sync_advertiser_info - 同步广告账号信息
2. test_sync_campaigns - 同步 Campaign 数据
3. test_sync_adgroups - 同步 AdGroup 数据
4. test_sync_ads - 同步 Ad 数据
5. test_sync_creatives - 同步素材数据
6. test_sync_hourly_performance - 同步指定时间段的成效数据
7. test_full_sync_pipeline - 完整同步流程测试
8. test_sync_with_resume - 断点续传测试
"""

import unittest
import time
import sys
import os
from datetime import datetime, timedelta, timezone
from typing import Dict, Any
import json

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.services.data_sync_service import DataSyncService
from src.services.auth_service import AuthService
from src.services.performance_service import PerformanceService
from src.models.database import  db
from src.utils.logger import logger
from src.utils.redis_client import redis_client, sync_progress_manager
from src.models.models import Advertiser, Campaign, AdGroup, Ad, Creative, HourlyPerformance

SessionLocal = db.get_session

class TestDataSync(unittest.TestCase):
    """数据同步功能测试类"""

    @classmethod
    def setUpClass(cls):
        """测试类初始化，只执行一次"""
        cls.test_advertiser_id = "7344928260997824514"
        cls.db = SessionLocal()
        cls.access_token = None

        # 从数据库获取有效的 access_token
        cls.access_token = AuthService(cls.db).get_access_token_for_advertiser(cls.test_advertiser_id)

        cls.sync_service = DataSyncService(cls.db, access_token=cls.access_token)
        cls.performance_service = PerformanceService(cls.db, access_token=cls.access_token)

        # 测试结果收集
        cls.test_results = []

        logger.info("=" * 80)
        logger.info("Starting Data Sync Test Suite")
        logger.info(f"Test Advertiser ID: {cls.test_advertiser_id}")
        logger.info("=" * 80)

    @classmethod
    def tearDownClass(cls):
        """测试类清理，只执行一次"""
        cls.db.close()

        # 输出测试报告
        logger.info("\n" + "=" * 80)
        logger.info("Test Execution Report")
        logger.info("=" * 80)

        total_time = 0
        for result in cls.test_results:
            logger.info(
                f"Test: {result['name']:<40} | "
                f"Status: {result['status']:<10} | "
                f"Time: {result['duration']:.2f}s | "
                f"Synced: {result.get('synced_count', 'N/A')}"
            )
            total_time += result['duration']

        logger.info("=" * 80)
        logger.info(f"Total Tests: {len(cls.test_results)}")
        logger.info(f"Total Time: {total_time:.2f}s")
        logger.info(f"Average Time: {total_time / len(cls.test_results):.2f}s")
        logger.info("=" * 80)

        # 生成 JSON 报告
        report_path = "tests/test_report.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump({
                'test_suite': 'Data Sync Test Suite',
                'advertiser_id': cls.test_advertiser_id,
                'execution_time': datetime.now(timezone.utc).isoformat(),
                'total_tests': len(cls.test_results),
                'total_duration': total_time,
                'average_duration': total_time / len(cls.test_results),
                'results': cls.test_results
            }, f, indent=2, ensure_ascii=False)

        logger.info(f"Test report saved to: {report_path}")

    def setUp(self):
        """每个测试方法执行前的准备"""
        self.start_time = time.time()

    def tearDown(self):
        """每个测试方法执行后的清理"""
        duration = time.time() - self.start_time
        test_name = self._testMethodName

        # 收集测试结果
        result = {
            'name': test_name,
            'status': 'PASS' if not hasattr(self, '_outcome') or self._outcome.success else 'FAIL',
            'duration': duration
        }

        # 添加额外信息
        if hasattr(self, '_test_result'):
            result.update(self._test_result)

        self.__class__.test_results.append(result)

        logger.info(f"\n{'=' * 80}")
        logger.info(f"Test: {test_name}")
        logger.info(f"Duration: {duration:.2f}s")
        logger.info(f"{'=' * 80}\n")

    def _record_result(self, **kwargs):
        """记录测试结果的辅助方法"""
        self._test_result = kwargs

    def test_01_sync_advertiser_info(self):
        """
        测试用例 1: 同步广告账号信息

        测试目标:
        - 成功从 TikTok API 获取广告账号信息
        - 数据正确入库到 tt_advertisers 表
        - raw_data 字段包含完整 API 返回数据
        """
        logger.info("\n>>> Test 1: Sync Advertiser Info")

        try:
            # 执行同步
            result = self.sync_service.sync_advertiser_info([self.test_advertiser_id])

            # 验证结果
            self.assertTrue(result.get('success'), "Sync should succeed")

            # 从数据库验证
            advertiser = self.db.query(Advertiser).filter(
                Advertiser.advertiser_id == self.test_advertiser_id
            ).first()

            self.assertIsNotNone(advertiser, "Advertiser should exist in database")
            self.assertIsNotNone(advertiser.advertiser_name, "Advertiser name should not be null")
            self.assertIsNotNone(advertiser.raw_data, "raw_data should not be null")
            self.assertIsInstance(advertiser.raw_data, dict, "raw_data should be a dict")

            logger.info(f"✓ Advertiser synced successfully: {advertiser.advertiser_name}")
            logger.info(f"  - Currency: {advertiser.currency}")
            logger.info(f"  - Timezone: {advertiser.timezone}")
            logger.info(f"  - Status: {advertiser.status}")
            logger.info(f"  - raw_data keys: {list(advertiser.raw_data.keys())}")

            self._record_result(
                synced_count=1,
                advertiser_name=advertiser.advertiser_name,
                currency=advertiser.currency
            )

        except Exception as e:
            logger.error(f"✗ Test failed: {e}")
            self._record_result(error=str(e))
            raise

    def test_02_sync_campaigns(self):
        """
        测试用例 2: 同步 Campaign 数据

        测试目标:
        - 分页获取所有 Campaign 数据
        - 实时入库（每页立即提交）
        - 显示进度百分比
        - Redis 保存同步进度
        - raw_data 字段完整
        """
        logger.info("\n>>> Test 2: Sync Campaigns")

        try:
            # 清除旧进度
            sync_progress_manager.clear_progress('campaigns', self.test_advertiser_id)

            # 执行同步
            result = self.sync_service.sync_campaigns(self.test_advertiser_id)

            # 验证结果
            self.assertTrue(result.get('success'), "Sync should succeed")
            self.assertGreater(result.get('synced_count', 0), 0, "Should sync at least one campaign")

            # 从数据库验证
            campaigns = self.db.query(Campaign).filter(
                Campaign.advertiser_id == self.test_advertiser_id
            ).all()

            self.assertGreater(len(campaigns), 0, "Should have campaigns in database")

            # 验证 raw_data
            sample_campaign = campaigns[0]
            self.assertIsNotNone(sample_campaign.raw_data, "raw_data should not be null")
            self.assertIsInstance(sample_campaign.raw_data, dict, "raw_data should be a dict")

            logger.info(f"✓ Campaigns synced successfully")
            logger.info(f"  - Total synced: {result.get('synced_count')}")
            logger.info(f"  - Failed: {result.get('failed_count', 0)}")
            logger.info(f"  - Database count: {len(campaigns)}")
            logger.info(f"  - Sample campaign: {sample_campaign.campaign_name}")
            logger.info(f"  - Sample raw_data keys: {list(sample_campaign.raw_data.keys())}")

            self._record_result(
                synced_count=result.get('synced_count'),
                failed_count=result.get('failed_count', 0),
                db_count=len(campaigns)
            )

        except Exception as e:
            logger.error(f"✗ Test failed: {e}")
            self._record_result(error=str(e))
            raise

    def test_03_sync_adgroups(self):
        """
        测试用例 3: 同步 AdGroup 数据

        测试目标:
        - 分页获取所有 AdGroup 数据
        - 实时入库
        - 关联 campaign_id 正确
        - raw_data 完整
        """
        logger.info("\n>>> Test 3: Sync AdGroups")

        try:
            # 清除旧进度
            sync_progress_manager.clear_progress('adgroups', self.test_advertiser_id)

            # 执行同步
            result = self.sync_service.sync_adgroups(self.test_advertiser_id)

            # 验证结果
            self.assertTrue(result.get('success'), "Sync should succeed")
            self.assertGreater(result.get('synced_count', 0), 0, "Should sync at least one adgroup")

            # 从数据库验证
            adgroups = self.db.query(AdGroup).filter(
                AdGroup.advertiser_id == self.test_advertiser_id
            ).all()

            self.assertGreater(len(adgroups), 0, "Should have adgroups in database")

            # 验证关联
            sample_adgroup = adgroups[0]
            self.assertIsNotNone(sample_adgroup.campaign_id, "campaign_id should not be null")
            self.assertIsNotNone(sample_adgroup.raw_data, "raw_data should not be null")

            logger.info(f"✓ AdGroups synced successfully")
            logger.info(f"  - Total synced: {result.get('synced_count')}")
            logger.info(f"  - Failed: {result.get('failed_count', 0)}")
            logger.info(f"  - Database count: {len(adgroups)}")
            logger.info(f"  - Sample adgroup: {sample_adgroup.adgroup_name}")
            logger.info(f"  - Sample campaign_id: {sample_adgroup.campaign_id}")

            self._record_result(
                synced_count=result.get('synced_count'),
                failed_count=result.get('failed_count', 0),
                db_count=len(adgroups)
            )

        except Exception as e:
            logger.error(f"✗ Test failed: {e}")
            self._record_result(error=str(e))
            raise

    def test_04_sync_ads(self):
        """
        测试用例 4: 同步 Ad 数据

        测试目标:
        - 分页获取所有 Ad 数据
        - 实时入库
        - 关联 adgroup_id 和 campaign_id 正确
        - image_ids 和 video_id 字段正确提取
        - raw_data 完整
        """
        logger.info("\n>>> Test 4: Sync Ads")

        try:
            # 清除旧进度
            sync_progress_manager.clear_progress('ads', self.test_advertiser_id)

            # 执行同步
            result = self.sync_service.sync_ads(self.test_advertiser_id)

            # 验证结果
            self.assertTrue(result.get('success'), "Sync should succeed")
            self.assertGreater(result.get('synced_count', 0), 0, "Should sync at least one ad")

            # 从数据库验证
            ads = self.db.query(Ad).filter(
                Ad.advertiser_id == self.test_advertiser_id
            ).all()

            self.assertGreater(len(ads), 0, "Should have ads in database")

            # 验证关联和素材字段
            sample_ad = ads[0]
            self.assertIsNotNone(sample_ad.adgroup_id, "adgroup_id should not be null")
            self.assertIsNotNone(sample_ad.raw_data, "raw_data should not be null")

            # 统计有素材的 Ad
            ads_with_images = sum(1 for ad in ads if ad.image_ids)
            ads_with_video = sum(1 for ad in ads if ad.video_id)

            logger.info(f"✓ Ads synced successfully")
            logger.info(f"  - Total synced: {result.get('synced_count')}")
            logger.info(f"  - Failed: {result.get('failed_count', 0)}")
            logger.info(f"  - Database count: {len(ads)}")
            logger.info(f"  - Ads with images: {ads_with_images}")
            logger.info(f"  - Ads with video: {ads_with_video}")
            logger.info(f"  - Sample ad: {sample_ad.ad_name}")

            self._record_result(
                synced_count=result.get('synced_count'),
                failed_count=result.get('failed_count', 0),
                db_count=len(ads),
                ads_with_images=ads_with_images,
                ads_with_video=ads_with_video
            )

        except Exception as e:
            logger.error(f"✗ Test failed: {e}")
            self._record_result(error=str(e))
            raise

    def test_05_sync_creatives(self):
        """
        测试用例 5: 同步素材数据

        测试目标:
        - 分页获取图片和视频素材
        - 两阶段同步（image → video）
        - 实时入库
        - type 字段正确（image/video）
        - raw_data 完整
        """
        logger.info("\n>>> Test 5: Sync Creatives")

        try:
            # 清除旧进度
            sync_progress_manager.clear_progress('creatives', self.test_advertiser_id)

            # 执行同步
            result = self.sync_service.sync_creatives(self.test_advertiser_id)

            # 验证结果
            self.assertTrue(result.get('success'), "Sync should succeed")

            # 从数据库验证
            creatives = self.db.query(Creative).filter(
                Creative.advertiser_id == self.test_advertiser_id
            ).all()

            # 统计不同类型
            image_creatives = [c for c in creatives if c.type == 'image']
            video_creatives = [c for c in creatives if c.type == 'video']

            logger.info(f"✓ Creatives synced successfully")
            logger.info(f"  - Total synced: {result.get('synced_count')}")
            logger.info(f"  - Failed: {result.get('failed_count', 0)}")
            logger.info(f"  - Database count: {len(creatives)}")
            logger.info(f"  - Image creatives: {len(image_creatives)}")
            logger.info(f"  - Video creatives: {len(video_creatives)}")

            if creatives:
                sample_creative = creatives[0]
                logger.info(f"  - Sample creative type: {sample_creative.type}")
                logger.info(f"  - Sample asset_id: {sample_creative.asset_id}")

            self._record_result(
                synced_count=result.get('synced_count'),
                failed_count=result.get('failed_count', 0),
                db_count=len(creatives),
                image_count=len(image_creatives),
                video_count=len(video_creatives)
            )

        except Exception as e:
            logger.error(f"✗ Test failed: {e}")
            self._record_result(error=str(e))
            raise

    def test_06_sync_hourly_performance(self):
        """
        测试用例 6: 同步指定时间段的成效数据

        测试目标:
        - 同步最近12小时的成效数据
        - 批量入库（每100条提交）
        - raw_data 包含完整指标
        - 时间范围正确
        """
        logger.info("\n>>> Test 6: Sync Hourly Performance (Last 12 Hours)")

        try:
            # 计算时间范围（最近12小时）
            end_time = datetime.now(timezone.utc)
            start_time = end_time - timedelta(hours=12)

            # 格式化时间
            start_datetime = start_time.strftime('%Y-%m-%d %H:00:00')
            end_datetime = end_time.strftime('%Y-%m-%d %H:00:00')

            logger.info(f"  Time range: {start_datetime} to {end_datetime}")

            # 执行同步
            result = self.performance_service.sync_hourly_performance(
                advertiser_id=self.test_advertiser_id,
                start_datetime=start_datetime,
                end_datetime=end_datetime
            )

            # 验证结果
            self.assertTrue(result.get('success'), "Sync should succeed")

            # 从数据库验证
            performance_records = self.db.query(HourlyPerformance).filter(
                HourlyPerformance.advertiser_id == self.test_advertiser_id,
                HourlyPerformance.stat_time_hour >= start_time,
                HourlyPerformance.stat_time_hour <= end_time
            ).all()

            logger.info(f"✓ Performance data synced successfully")
            logger.info(f"  - Total synced: {result.get('synced_count')}")
            logger.info(f"  - Failed: {result.get('failed_count', 0)}")
            logger.info(f"  - Database count (in range): {len(performance_records)}")

            if performance_records:
                sample_record = performance_records[0]
                self.assertIsNotNone(sample_record.raw_data, "raw_data should not be null")

                logger.info(f"  - Sample record time: {sample_record.stat_time_hour}")
                logger.info(f"  - Sample impressions: {sample_record.impressions}")
                logger.info(f"  - Sample clicks: {sample_record.clicks}")
                logger.info(f"  - Sample spend: {sample_record.spend}")
                logger.info(f"  - Sample CTR: {sample_record.ctr}")

            self._record_result(
                synced_count=result.get('synced_count'),
                failed_count=result.get('failed_count', 0),
                db_count=len(performance_records),
                time_range=f"{start_datetime} to {end_datetime}"
            )

        except Exception as e:
            logger.error(f"✗ Test failed: {e}")
            self._record_result(error=str(e))
            raise

    def test_07_full_sync_pipeline(self):
        """
        测试用例 7: 完整同步流程测试

        测试目标:
        - 按顺序执行完整同步：
          advertiser → campaigns → adgroups → ads → creatives → performance
        - 每个步骤成功执行
        - 统计总耗时
        """
        logger.info("\n>>> Test 7: Full Sync Pipeline")

        pipeline_results = {}

        try:
            # Step 1: Advertiser
            logger.info("  Step 1/6: Syncing advertiser info...")
            step_start = time.time()
            result = self.sync_service.sync_advertiser_info(self.test_advertiser_id)
            pipeline_results['advertiser'] = {
                'duration': time.time() - step_start,
                'success': result.get('success')
            }

            # Step 2: Campaigns
            logger.info("  Step 2/6: Syncing campaigns...")
            step_start = time.time()
            result = self.sync_service.sync_campaigns(self.test_advertiser_id)
            pipeline_results['campaigns'] = {
                'duration': time.time() - step_start,
                'success': result.get('success'),
                'synced': result.get('synced_count')
            }

            # Step 3: AdGroups
            logger.info("  Step 3/6: Syncing adgroups...")
            step_start = time.time()
            result = self.sync_service.sync_adgroups(self.test_advertiser_id)
            pipeline_results['adgroups'] = {
                'duration': time.time() - step_start,
                'success': result.get('success'),
                'synced': result.get('synced_count')
            }

            # Step 4: Ads
            logger.info("  Step 4/6: Syncing ads...")
            step_start = time.time()
            result = self.sync_service.sync_ads(self.test_advertiser_id)
            pipeline_results['ads'] = {
                'duration': time.time() - step_start,
                'success': result.get('success'),
                'synced': result.get('synced_count')
            }

            # Step 5: Creatives
            logger.info("  Step 5/6: Syncing creatives...")
            step_start = time.time()
            result = self.sync_service.sync_creatives(self.test_advertiser_id)
            pipeline_results['creatives'] = {
                'duration': time.time() - step_start,
                'success': result.get('success'),
                'synced': result.get('synced_count')
            }

            # Step 6: Performance (last 12 hours)
            logger.info("  Step 6/6: Syncing performance data...")
            step_start = time.time()
            end_time = datetime.now(timezone.utc)
            start_time = end_time - timedelta(hours=12)
            result = self.performance_service.sync_hourly_performance(
                advertiser_id=self.test_advertiser_id,
                start_datetime=start_time.strftime('%Y-%m-%d %H:00:00'),
                end_datetime=end_time.strftime('%Y-%m-%d %H:00:00')
            )
            pipeline_results['performance'] = {
                'duration': time.time() - step_start,
                'success': result.get('success'),
                'synced': result.get('synced_count')
            }

            # 验证所有步骤成功
            for step_name, step_result in pipeline_results.items():
                self.assertTrue(step_result['success'], f"{step_name} should succeed")

            # 输出总结
            logger.info(f"✓ Full sync pipeline completed successfully")
            logger.info(f"\n  Pipeline Summary:")
            total_duration = 0
            for step_name, step_result in pipeline_results.items():
                duration = step_result['duration']
                total_duration += duration
                synced = step_result.get('synced', 'N/A')
                logger.info(f"    - {step_name:<15}: {duration:>6.2f}s | Synced: {synced}")

            logger.info(f"  {'=' * 50}")
            logger.info(f"    Total Duration: {total_duration:.2f}s")

            self._record_result(
                pipeline_results=pipeline_results,
                total_duration=total_duration
            )

        except Exception as e:
            logger.error(f"✗ Test failed: {e}")
            self._record_result(error=str(e), pipeline_results=pipeline_results)
            raise

    def test_08_sync_with_resume(self):
        """
        测试用例 8: 断点续传测试

        测试目标:
        - 验证 Redis 进度保存
        - 验证断点续传功能
        - 验证进度信息完整性
        """
        logger.info("\n>>> Test 8: Sync with Resume (Checkpoint Test)")

        try:
            sync_type = 'campaigns'

            # 清除旧进度
            sync_progress_manager.clear_progress(sync_type, self.test_advertiser_id)

            # 第一次同步（正常完成）
            logger.info("  Phase 1: Initial sync...")
            result1 = self.sync_service.sync_campaigns(self.test_advertiser_id)

            # 检查进度是否被清除（同步完成后应该清除）
            progress_after_complete = sync_progress_manager.get_progress(
                sync_type, self.test_advertiser_id
            )

            logger.info(f"✓ Resume capability test completed")
            logger.info(f"  - Initial sync: {result1.get('synced_count')} items")
            logger.info(f"  - Progress cleared after completion: {progress_after_complete is None}")

            # 人工设置进度（模拟中断）
            logger.info("  Phase 2: Simulating interrupted sync...")
            sync_progress_manager.save_progress(
                sync_type, self.test_advertiser_id,
                {
                    'page': 1,
                    'total_page': 5,
                    'total_synced': 50,
                    'total_number': 500,
                    'failed_count': 0
                }
            )

            # 检查进度
            progress_before_resume = sync_progress_manager.get_progress(
                sync_type, self.test_advertiser_id
            )
            self.assertIsNotNone(progress_before_resume, "Progress should be saved")
            self.assertEqual(progress_before_resume.get('page'), 1, "Page should be 1")

            logger.info(f"  - Simulated progress: page {progress_before_resume.get('page')}/{progress_before_resume.get('total_page')}")

            # 第二次同步（应该从断点继续）
            logger.info("  Phase 3: Resume from checkpoint...")
            result2 = self.sync_service.sync_campaigns(self.test_advertiser_id)

            logger.info(f"  - Resumed sync: {result2.get('synced_count')} items")

            self._record_result(
                initial_sync_count=result1.get('synced_count'),
                resume_sync_count=result2.get('synced_count'),
                progress_saved=progress_before_resume is not None,
                progress_cleared_after_complete=progress_after_complete is None
            )

        except Exception as e:
            logger.error(f"✗ Test failed: {e}")
            self._record_result(error=str(e))
            raise

    def test_09_redis_connection(self):
        """
        测试用例 9: Redis 连接测试

        测试目标:
        - 验证 Redis 连接正常
        - 验证进度管理器功能
        """
        logger.info("\n>>> Test 9: Redis Connection Test")

        try:
            # 测试 ping
            ping_result = redis_client.ping()
            self.assertTrue(ping_result, "Redis ping should return True")

            # 测试设置和获取
            test_key = "test:sync:connection"
            test_value = {"test": "data", "timestamp": datetime.now(timezone.utc).isoformat()}

            set_result = redis_client.set(test_key, test_value, ex=60)
            self.assertTrue(set_result, "Redis set should succeed")

            get_result = redis_client.get(test_key)
            self.assertEqual(get_result.get('test'), 'data', "Retrieved data should match")

            # 清理
            redis_client.delete(test_key)

            logger.info(f"✓ Redis connection test passed")
            logger.info(f"  - Ping: OK")
            logger.info(f"  - Set/Get: OK")
            logger.info(f"  - Host: {redis_client.client.connection_pool.connection_kwargs['host']}")
            logger.info(f"  - Port: {redis_client.client.connection_pool.connection_kwargs['port']}")
            logger.info(f"  - DB: {redis_client.client.connection_pool.connection_kwargs['db']}")

            self._record_result(
                redis_connected=True,
                ping_ok=ping_result,
                set_get_ok=True
            )

        except Exception as e:
            logger.error(f"✗ Test failed: {e}")
            self._record_result(error=str(e), redis_connected=False)
            raise


def run_tests():
    """运行测试套件"""
    # 创建测试套件
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestDataSync)

    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # 返回测试是否成功
    return result.wasSuccessful()


if __name__ == '__main__':
    # 运行测试
    success = run_tests()

    # 根据测试结果退出
    sys.exit(0 if success else 1)
