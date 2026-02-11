# 测试配置文件

# 默认测试账号
DEFAULT_ADVERTISER_ID = "7344928260997824514"

# 测试时间范围（小时）
PERFORMANCE_TEST_HOURS = 12

# 测试选项
TEST_OPTIONS = {
    # 是否在测试后清理数据
    "cleanup_after_test": False,

    # 是否跳过耗时的测试
    "skip_slow_tests": False,

    # 超时设置（秒）
    "timeout": {
        "advertiser": 30,
        "campaigns": 300,
        "adgroups": 300,
        "ads": 600,
        "creatives": 600,
        "performance": 300,
        "full_pipeline": 1800
    },

    # Redis 进度跟踪
    "redis_progress": True,

    # 日志详细程度
    "log_level": "INFO"
}

# 预期数据量（用于验证）
EXPECTED_COUNTS = {
    "campaigns": {
        "min": 1,
        "max": 10000
    },
    "adgroups": {
        "min": 1,
        "max": 50000
    },
    "ads": {
        "min": 1,
        "max": 100000
    },
    "creatives": {
        "min": 0,
        "max": 200000
    },
    "performance": {
        "min": 0,
        "max": 1000000
    }
}
