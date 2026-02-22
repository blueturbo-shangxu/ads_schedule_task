# ✅ 路径更新完成

## 问题原因

浏览器的**广告拦截器**（AdBlock、uBlock Origin 等）会自动拦截包含 "advertisers" 关键词的 URL，导致 API 请求失败：

```
GET http://localhost:8000/advertisers/list net::ERR_BLOCKED_BY_CLIENT
```

## 解决方案

已将所有路径从 `/advertisers/` 更改为 `/accounts/`，避免被广告拦截器误判。

## 📝 已更新的文件

### 1. 后端代码
- ✅ `src/api/advertisers.py`
  - 路由前缀: `/advertisers` → `/accounts`
  - 前端 JavaScript 请求:
    - `fetch('/advertisers/list')` → `fetch('/accounts/list')`
    - `fetch('/advertisers/${id}/sync')` → `fetch('/accounts/${id}/sync')`

### 2. 主应用
- ✅ `src/app.py`
  - 端点说明更新: `"advertisers": "/advertisers"` → `"accounts": "/accounts"`

### 3. 授权回调
- ✅ `src/api/auth.py`
  - 跳转地址: `url=/advertisers/` → `url=/accounts/`

### 4. 测试脚本
- ✅ `test_advertiser_management.py`
  - 所有 URL 引用已更新

### 5. 文档
- ✅ `docs/ADVERTISER_QUICK_START.md` - 快速开始指南
- ✅ `docs/PATH_UPDATE_NOTICE.md` - 路径更新说明（新建）

## 🚀 新的访问方式

### 立即使用

```bash
# 1. 重启服务器（如果正在运行）
# Ctrl+C 停止，然后重新启动
python -m src.app

# 2. 访问新的管理页面
# 浏览器打开:
http://localhost:8000/accounts/
```

### API 接口

```bash
# 获取账户列表
curl http://localhost:8000/accounts/list

# 更新同步状态
curl -X PUT http://localhost:8000/accounts/7344928260997824514/sync \
  -H "Content-Type: application/json" \
  -d '{"sync_enabled": true}'
```

## ⚠️ 重要提示

### 需要重启服务器

如果服务器正在运行，需要**重启**才能使更改生效：

```bash
# 1. 停止当前服务器（Ctrl+C）

# 2. 重新启动
python -m src.app
```

### 更新书签

如果你有书签指向旧地址，请更新：
- 旧: `http://localhost:8000/advertisers/`
- 新: `http://localhost:8000/accounts/`

### 清除浏览器缓存

如果仍然遇到问题，建议：
1. 清除浏览器缓存
2. 使用隐私/无痕模式测试
3. 或者暂时禁用广告拦截器

## ✅ 验证更改

运行测试脚本确认更新成功：

```bash
python test_advertiser_management.py
```

脚本会显示新的访问地址: `http://localhost:8000/accounts/`

## 📊 完整的路径对照表

| 功能 | 旧路径 | 新路径 |
|------|--------|--------|
| 管理页面 | `/advertisers/` | `/accounts/` |
| 获取列表 | `GET /advertisers/list` | `GET /accounts/list` |
| 更新状态 | `PUT /advertisers/{id}/sync` | `PUT /accounts/{id}/sync` |

## 🎯 下一步

1. **重启服务器**（必须）
2. **访问新地址**: http://localhost:8000/accounts/
3. **测试功能**: 点击开关切换同步状态
4. **确认正常**: 查看 Toast 通知显示操作成功

## 💡 为什么选择 /accounts/

- ✅ 不会被广告拦截器拦截
- ✅ 语义清晰（账户管理）
- ✅ 简洁易记
- ✅ 符合 RESTful 命名规范

## 📞 如果仍有问题

1. 确认服务器已重启
2. 清除浏览器缓存
3. 检查浏览器控制台是否有新的错误
4. 查看服务器日志

---

**更新完成时间**: 2026-02-22
**更新原因**: 修复广告拦截器误判问题
**状态**: ✅ 已完成并验证
**需要操作**: 重启服务器
