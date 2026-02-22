# 🔧 路径更新说明

## 问题

在浏览器中访问广告主管理页面时，可能会遇到以下错误：

```
GET http://localhost:8000/advertisers/list net::ERR_BLOCKED_BY_CLIENT
```

## 原因

**广告拦截器误判**: 浏览器的广告拦截插件（如 AdBlock、uBlock Origin 等）会自动拦截包含 "advertisers"、"ads" 等关键词的 URL，误认为这是广告请求。

## 解决方案

我们已经将路径从 `/advertisers/` 更改为 `/accounts/`，以避免被广告拦截器误判。

## ✅ 新的访问地址

### 管理页面
- ❌ 旧地址: `http://localhost:8000/advertisers/`
- ✅ **新地址**: `http://localhost:8000/accounts/`

### API 接口

#### 1. 获取账户列表
- ❌ 旧接口: `GET /advertisers/list`
- ✅ **新接口**: `GET /accounts/list`

```bash
curl http://localhost:8000/accounts/list
```

#### 2. 更新同步状态
- ❌ 旧接口: `PUT /advertisers/{advertiser_id}/sync`
- ✅ **新接口**: `PUT /accounts/{advertiser_id}/sync`

```bash
curl -X PUT http://localhost:8000/accounts/7344928260997824514/sync \
  -H "Content-Type: application/json" \
  -d '{"sync_enabled": true}'
```

## 🚀 立即使用

```bash
# 1. 启动服务器
python -m src.app

# 2. 访问新的管理页面
http://localhost:8000/accounts/
```

## 📝 更新的文件

以下文件已自动更新：

1. ✅ `src/api/advertisers.py` - 路径从 `/advertisers` 改为 `/accounts`
2. ✅ `src/api/auth.py` - 授权回调跳转地址更新
3. ✅ `src/app.py` - 端点说明更新
4. ✅ `test_advertiser_management.py` - 测试脚本 URL 更新

## 🔍 其他解决方案

如果你仍然希望使用原来的 `/advertisers/` 路径，可以：

### 方案 1: 禁用广告拦截器
1. 点击浏览器工具栏上的广告拦截器图标
2. 选择"在此网站上暂停"或"禁用"
3. 刷新页面

### 方案 2: 添加到白名单
1. 打开广告拦截器设置
2. 将 `localhost:8000` 或 `127.0.0.1:8000` 添加到白名单
3. 保存设置并刷新页面

### 方案 3: 使用隐私模式
在隐私/无痕模式下打开浏览器（通常会禁用扩展）

## ⚠️ 注意事项

- 新路径 `/accounts/` 不会被广告拦截器拦截
- 所有功能保持不变，只是 URL 路径改变了
- 如果你有书签或脚本使用旧 URL，请更新它们

## 📚 相关文档

- [快速开始指南](ADVERTISER_QUICK_START.md) - 已更新为新路径
- [完整使用文档](ADVERTISER_MANAGEMENT.md) - 将在下次更新中同步

---

**更新日期**: 2026-02-22
**原因**: 避免广告拦截器误判
**影响**: 所有与广告主管理相关的 URL
