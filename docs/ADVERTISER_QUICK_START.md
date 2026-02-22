# 广告主管理页面 - 快速开始

## 📦 已创建的文件

1. **后端 API** - [src/api/advertisers.py](../src/api/advertisers.py)
   - 广告主列表接口
   - 更新同步状态接口
   - 完整的 HTML 管理页面

2. **应用配置** - [src/app.py](../src/app.py)
   - 已注册 advertisers router

3. **授权回调修改** - [src/api/auth.py](../src/api/auth.py)
   - 授权成功后自动跳转到管理页面

4. **测试脚本** - [test_advertiser_management.py](../test_advertiser_management.py)
   - 检查广告主数据
   - 显示当前状态

5. **使用文档** - [docs/ADVERTISER_MANAGEMENT.md](ADVERTISER_MANAGEMENT.md)
   - 完整的功能说明
   - API 接口文档
   - 故障排查指南

## 🚀 立即使用

### 步骤 1: 启动服务器

```bash
python -m src.app
```

### 步骤 2: 访问管理页面

打开浏览器访问: **http://localhost:8000/accounts/**

### 步骤 3: 管理广告主

- ✅ 查看所有广告主账号（当前有 8 个账号）
- 🎚️ 使用开关控制每个账号的同步状态
- 📊 查看实时统计数据

## 🎨 页面功能

### 统计区域
```
Total Accounts: 8
Sync Enabled: 1
Sync Disabled: 7
```

### 广告主卡片
每个卡片显示：
- ✓ 广告主名称
- 🆔 广告主 ID
- 🎚️ 同步开关（可点击切换）
- 💰 币种
- 🌍 时区
- 📅 创建时间
- ✅ 账户状态

### 交互特性
- **点击开关**: 立即更新数据库中的 `sync_enabled` 字段
- **实时反馈**: Toast 通知显示操作结果
- **视觉指示**:
  - 启用 = 绿色左边框
  - 禁用 = 红色左边框 + 半透明
- **刷新按钮**: 重新加载最新数据

## 🔄 与定时任务的集成

关闭某个广告主的同步后，以下定时任务会自动跳过该账户：

1. ✓ **每日更新广告主列表** (01:00)
2. ✓ **每日同步广告数据** (02:00)
3. ✓ **每日同步操作日志** (00:30)
4. ✓ **小时级同步成效数据** (每小时)
5. ✓ **每日同步成效数据** (03:00)

## 🧪 测试

### 方法 1: 使用测试脚本

```bash
python test_advertiser_management.py
```

脚本会显示：
- 所有广告主账号列表
- 每个账号的同步状态
- 统计信息
- 访问链接

### 方法 2: 使用 API

```bash
# 获取广告主列表
curl http://localhost:8000/accounts/list

# 更新同步状态
curl -X PUT http://localhost:8000/accounts/7344928260997824514/sync \
  -H "Content-Type: application/json" \
  -d '{"sync_enabled": true}'
```

### 方法 3: 访问 API 文档

浏览器访问: **http://localhost:8000/docs**

在 Swagger UI 中测试所有接口。

## 📊 当前数据

根据测试脚本结果，你的数据库中有：

| # | 广告主名称 | ID | 同步状态 | 币种 |
|---|-----------|-----|---------|------|
| 1 | abaabaabaaaa | 7603310381777321992 | ✗ 已禁用 | JPY |
| 2 | baaabaaabbbbb | 7603311486316068865 | ✗ 已禁用 | JPY |
| 3 | Aliexpress-Tiktok-BR拉新（新）| 7023299582486429698 | ✗ 已禁用 | USD |
| 4 | Aliexpress-Tiktok-SA-拉新 | 7264888441425444865 | ✗ 已禁用 | USD |
| 5 | **Aliexpress-Tiktok-CA-拉新1** | **7344928260997824514** | **✓ 已启用** | **USD** |
| 6 | Aliexpress-Tiktok-GB-拉新2 | 7369876420044144657 | ✗ 已禁用 | USD |
| 7 | Aliexpress-Tiktok-KR拉新-AND-NEW | 7481190864103702529 | ✗ 已禁用 | USD |
| 8 | blueai | 7578795053315735553 | ✗ 已禁用 | USD |

**统计**: 启用 1 个 | 禁用 7 个

## 💡 使用建议

1. **初次使用**: 访问管理页面，查看所有账户
2. **启用同步**: 点击需要同步的账户的开关
3. **监控状态**: 定期检查同步状态和统计数据
4. **优化性能**: 只启用需要的账户，降低 API 调用次数

## 🔗 相关链接

- **管理页面**: http://localhost:8000/accounts/
- **API 文档**: http://localhost:8000/docs
- **授权页面**: http://localhost:8000/auth/
- **完整文档**: [ADVERTISER_MANAGEMENT.md](ADVERTISER_MANAGEMENT.md)
- **路径更新说明**: [PATH_UPDATE_NOTICE.md](PATH_UPDATE_NOTICE.md)

## 🎯 下一步

### 如果要启用更多账户
1. 访问管理页面
2. 找到要启用的账户卡片
3. 点击右上角的开关
4. 等待 Toast 提示"Sync enabled successfully"

### 如果要查看同步效果
1. 启用账户后，等待下一个定时任务执行
2. 查看数据库中的数据增长
3. 使用视图查询成效数据

### 如果要添加新账户
1. 访问 http://localhost:8000/auth/
2. 点击 "Authorize TikTok Ads"
3. 完成授权后自动跳转到管理页面
4. 新账户会出现在列表中

---

**创建日期**: 2026-02-22
**状态**: ✅ 已完成并测试
**测试结果**: 8 个广告主账号，功能正常
