# 广告主管理页面使用指南

## 📋 概述

广告主管理页面是一个现代化的 Web 界面，用于管理 TikTok Ads 账户的同步设置。通过这个页面，你可以：

- 查看所有已授权的广告主账号
- 实时开启/关闭每个账号的数据同步
- 查看账户详细信息（币种、时区、状态等）
- 统计同步启用/禁用的账号数量

## 🎯 功能特性

### 1. 账户总览
- 📊 实时统计：总账户数、已启用数、已禁用数
- 🔄 一键刷新：立即更新账户列表
- 📱 响应式设计：支持桌面和移动设备

### 2. 账户管理
- 🎚️ 开关控制：每个账户独立的同步开关
- ⚡ 实时更新：开关状态即时同步到数据库
- ✅ 视觉反馈：卡片颜色区分同步状态（绿色=启用，红色=禁用）
- 🔔 操作提示：Toast 通知显示操作结果

### 3. 账户信息
每个账户卡片显示：
- 账户名称和 ID
- 账户状态（活跃/非活跃）
- 币种和时区
- 创建时间
- 同步开关

## 🚀 快速开始

### 方法1: 完整流程（从授权开始）

#### 步骤 1: 启动服务器
```bash
python -m src.app
```

#### 步骤 2: 访问授权页面
打开浏览器访问: http://localhost:8000/auth/

#### 步骤 3: 授权 TikTok Ads 账户
点击 "Authorize TikTok Ads" 按钮，完成授权流程

#### 步骤 4: 自动跳转
授权成功后，页面会自动跳转到广告主管理页面

### 方法2: 直接访问管理页面

如果已经完成授权：

```bash
# 启动服务器
python -m src.app

# 浏览器访问
http://localhost:8000/advertisers/
```

### 方法3: 使用测试脚本

```bash
# 运行测试脚本
python test_advertiser_management.py
```

测试脚本会：
1. 检查数据库中的广告主数据
2. 显示所有账号的当前状态
3. 提供访问链接和说明

## 🎨 页面界面

### 页面布局

```
┌─────────────────────────────────────────┐
│  📊 Advertiser Management               │
│  Manage your TikTok Ads accounts       │
├─────────────────────────────────────────┤
│                                         │
│  统计区域                                │
│  ├─ Total: 5                           │
│  ├─ Enabled: 3                         │
│  └─ Disabled: 2           [🔄 Refresh] │
│                                         │
├─────────────────────────────────────────┤
│                                         │
│  ┌────────────────────────────────┐   │
│  │ 账户 1                         │   │
│  │ Madhouse Android CA            │   │
│  │ ID: 734492826099782451        │   │
│  │                    [Sync ON 🎚️] │   │
│  │ ─────────────────────────────  │   │
│  │ Status: Active  Currency: USD  │   │
│  │ Timezone: UTC   Created: 2024  │   │
│  └────────────────────────────────┘   │
│                                         │
│  ┌────────────────────────────────┐   │
│  │ 账户 2                         │   │
│  │ ...                            │   │
│  └────────────────────────────────┘   │
│                                         │
└─────────────────────────────────────────┘
```

### 视觉元素

#### 同步状态指示
- **启用状态**:
  - 左边框: 绿色
  - 开关: 绿色，位置向右
  - 标签: "Sync ON"

- **禁用状态**:
  - 左边框: 红色
  - 卡片: 半透明
  - 开关: 灰色，位置向左
  - 标签: "Sync OFF"

#### 交互效果
- **悬停**: 卡片上浮，显示蓝色边框
- **点击开关**: 平滑过渡动画
- **更新中**: 开关半透明，禁止点击

## 🔧 API 接口

### 1. 获取广告主列表

**接口**: `GET /advertisers/list`

**响应示例**:
```json
[
  {
    "id": 1,
    "advertiser_id": "7344928260997824514",
    "advertiser_name": "Madhouse Android CA",
    "currency": "USD",
    "timezone": "America/Los_Angeles",
    "status": "STATUS_ENABLE",
    "sync_enabled": true,
    "account_create_time": "2024-01-15T10:30:00",
    "account_approved_time": "2024-01-15T11:00:00"
  }
]
```

### 2. 更新同步状态

**接口**: `PUT /advertisers/{advertiser_id}/sync`

**请求体**:
```json
{
  "sync_enabled": true
}
```

**响应示例**:
```json
{
  "advertiser_id": "7344928260997824514",
  "advertiser_name": "Madhouse Android CA",
  "sync_enabled": true,
  "message": "Sync enabled successfully"
}
```

### 3. 访问管理页面

**接口**: `GET /advertisers/`

**响应**: HTML 页面

## 💡 使用场景

### 场景 1: 授权新账户
1. 访问 `/auth/` 授权页面
2. 点击授权按钮，完成 TikTok OAuth 流程
3. 授权成功后自动跳转到管理页面
4. 在管理页面中启用需要同步的账户

### 场景 2: 管理现有账户
1. 直接访问 `/advertisers/` 管理页面
2. 查看所有账户列表
3. 使用开关控制同步状态
4. 实时查看统计数据

### 场景 3: 暂停特定账户同步
1. 找到需要暂停的账户卡片
2. 点击右上角的开关，将其关闭
3. 系统立即更新数据库中的 `sync_enabled` 字段
4. Celery 定时任务会跳过此账户的数据同步

### 场景 4: 批量查看账户状态
1. 点击页面顶部的 "🔄 Refresh" 按钮
2. 查看统计区域的数据
3. 滚动浏览所有账户卡片
4. 通过颜色快速识别启用/禁用状态

## 🔍 故障排查

### 问题 1: 页面显示 "No Advertisers Found"

**原因**: 数据库中没有广告主数据

**解决方法**:
1. 确认是否已完成授权
2. 访问 `/auth/` 进行授权
3. 检查数据库连接是否正常

### 问题 2: 开关无法切换

**原因**: API 请求失败或数据库连接问题

**解决方法**:
1. 打开浏览器控制台查看错误信息
2. 检查服务器日志
3. 确认数据库连接正常
4. 检查 advertiser_id 是否存在

### 问题 3: 页面加载失败

**原因**: 服务器未启动或端口被占用

**解决方法**:
1. 确认服务器正在运行
2. 检查端口 8000 是否被占用
3. 查看服务器启动日志

### 问题 4: 授权后未跳转

**原因**: 回调页面配置问题

**解决方法**:
1. 检查 `/auth/callback` 接口是否正常
2. 查看浏览器控制台的错误信息
3. 确认 TikTok OAuth 回调 URL 配置正确

## 📊 数据库字段说明

### tt_advertisers 表

| 字段 | 类型 | 说明 |
|------|------|------|
| advertiser_id | VARCHAR(100) | 广告主 ID（唯一）|
| advertiser_name | VARCHAR(200) | 广告主名称 |
| currency | VARCHAR(10) | 币种 |
| timezone | VARCHAR(50) | 时区 |
| status | VARCHAR(50) | 账户状态 |
| **sync_enabled** | **BOOLEAN** | **是否启用同步（管理页面控制）** |
| account_create_time | TIMESTAMP | 账户创建时间 |
| account_approved_time | TIMESTAMP | 账户审批时间 |

**重要**: `sync_enabled` 字段控制定时任务是否同步该账户的数据。

## 🔄 与定时任务的集成

管理页面的 `sync_enabled` 开关直接影响定时任务的行为：

### 定时任务逻辑

```python
# 在所有定时任务中
def daily_sync_advertiser_data():
    # 只同步 sync_enabled = True 的广告主
    advertisers = db.query(Advertiser).filter(
        Advertiser.sync_enabled == True
    ).all()

    for advertiser in advertisers:
        # 执行数据同步
        sync_data(advertiser.advertiser_id)
```

### 影响范围

关闭 `sync_enabled` 会影响以下定时任务：
- ✓ `daily_update_advertiser_list` - 跳过
- ✓ `daily_sync_advertiser_data` - 跳过
- ✓ `daily_sync_changelog` - 跳过
- ✓ `hourly_sync_performance_data` - 跳过
- ✓ `daily_sync_performance_data` - 跳过

## 🎯 最佳实践

### 1. 初次使用
- 完成授权后，先查看所有账户
- 根据需要选择性启用同步
- 不需要同步的账户保持禁用状态

### 2. 日常管理
- 定期检查账户状态
- 暂停不活跃账户的同步
- 根据业务需求调整同步范围

### 3. 性能优化
- 只启用必要的账户同步
- 减少不必要的 API 调用
- 降低数据库存储压力

### 4. 安全建议
- 定期检查授权状态
- 及时移除不再使用的账户
- 监控异常的同步活动

## 🛠️ 技术栈

### 后端
- **FastAPI**: Web 框架
- **SQLAlchemy**: ORM
- **PostgreSQL**: 数据库
- **Pydantic**: 数据验证

### 前端
- **原生 HTML/CSS/JavaScript**: 无依赖
- **Fetch API**: HTTP 请求
- **CSS Grid/Flexbox**: 布局
- **CSS Animations**: 动画效果

## 📝 开发说明

### 文件结构

```
src/
├── api/
│   ├── advertisers.py      # 广告主管理 API
│   └── auth.py             # 授权 API（修改了回调跳转）
├── app.py                  # 主应用（注册了 advertisers router）
└── models/
    └── advertiser.py       # 广告主数据模型

test_advertiser_management.py  # 测试脚本
```

### 自定义样式

可以通过修改 `advertisers.py` 中的 CSS 来自定义页面样式：

```python
# 修改主题色
background: linear-gradient(135deg, #your-color1 0%, #your-color2 100%);

# 修改卡片样式
.advertiser-card {
    border-radius: 8px;
    padding: 20px;
    /* 添加你的样式 */
}
```

### 添加新功能

如需添加新功能（如批量操作），可以：

1. 在 `advertisers.py` 中添加新的 API 端点
2. 在 HTML 中添加对应的 UI 元素
3. 使用 JavaScript 调用新的 API

---

**创建日期**: 2026-02-22
**版本**: 1.0
**状态**: ✅ 可用
