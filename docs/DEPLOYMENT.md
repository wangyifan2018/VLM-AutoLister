# 部署指南 · Deployment Guide

本指南说明如何将 VLM-AutoLister 部署到公网，使用 **Vercel（前端）+ Cloudflare Tunnel（本地 GPU 后端）** 的免费方案，并启用 API Key 保护。

## 推荐架构（本地 GPU）

```
浏览器
  │  HTTPS
  ▼
Vercel（Next.js 前端）
  │  X-API-Key（页面输入或 NEXT_PUBLIC_API_KEY）→  HTTPS
  ▼
Cloudflare Tunnel（免费）
  │  HTTP  127.0.0.1:8000
  ▼
FastAPI 后端（本地机器）
  │
  ▼
vLLM :8001（本地 RTX GPU）
```

---

## Step 1 — 生成 API Key

```bash
python3 -c "import secrets; print('VLA-' + secrets.token_hex(20))"
# 示例输出：VLA-a3f8c2e1b5d940768b12f3e76c52f190
```

记住这个 key：后端 `API_KEYS` 必须包含它；前端可在部署变量里预填，或由访客在页面侧栏「访问密钥」中输入（关闭标签页后需重新输入，优先级高于 `NEXT_PUBLIC_API_KEY`）。

---

## Step 2 — 启动本地后端（带 Key + CORS）

```bash
# 在 repo 根目录执行
API_KEYS="VLA-your-key-here" \
CORS_ORIGINS="https://your-app.vercel.app" \
./scripts/vlm/start-backend.sh
```

如果同时启动 vLLM：

```bash
# 终端 A
./scripts/vlm/start-vllm.sh

# 终端 B（等 vLLM 启动完成后）
API_KEYS="VLA-your-key-here" \
CORS_ORIGINS="https://your-app.vercel.app" \
./scripts/vlm/start-backend.sh
```

也可以在 `scripts/vlm/.env` 里直接写（该文件已 gitignore，不会提交）：

```bash
# scripts/vlm/.env 追加
API_KEYS=VLA-your-key-here
CORS_ORIGINS=https://your-app.vercel.app
```

---

## Step 3 — 安装 Cloudflare Tunnel，暴露本地 FastAPI

```bash
# 安装 cloudflared（一次性）
# Linux:
wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo dpkg -i cloudflared-linux-amd64.deb

# 启动临时 Tunnel（每次重启 URL 会变）
cloudflared tunnel --url http://localhost:8000
```

输出示例：
```
Your quick Tunnel has been created! Visit it at:
https://abc-def-ghi.trycloudflare.com
```

> **固定 URL（推荐生产使用）**：注册 Cloudflare 账号后创建 Named Tunnel，可获得固定域名。
> 参考：https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/

---

## Step 4 — 部署前端到 Vercel

### 方法 A：GitHub 自动部署（推荐）

1. 在 [vercel.com](https://vercel.com) 导入 GitHub 仓库 `wangyifan2018/VLM-AutoLister`
2. Vercel 自动检测 Next.js，直接 Deploy
3. 部署完成后，进入项目 **Settings → Environment Variables**，添加：

| 变量名 | 值 |
|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `https://abc-def-ghi.trycloudflare.com` |
| `NEXT_PUBLIC_API_KEY` | 可选。留空则用户在站点侧栏输入密钥；若填写则作为默认密钥（用户输入仍优先） |
| `NEXT_PUBLIC_USE_LISTING_STREAM` | `0` |

4. 进入 **Deployments** 重新 Redeploy（环境变量变更需要重新部署才生效）

### 方法 B：Vercel CLI

```bash
npm install -g vercel
vercel login

# 在项目根目录
vercel --prod \
  -e NEXT_PUBLIC_API_BASE_URL="https://abc-def-ghi.trycloudflare.com"
# 可选：-e NEXT_PUBLIC_API_KEY="VLA-your-key-here"
```

---

## Step 5 — 更新 CORS（每次 Tunnel URL 变化后）

如果 Cloudflare Tunnel URL 变了（重启后），需要：

1. 重新启动后端并更新 `CORS_ORIGINS`：
   ```bash
   API_KEYS="VLA-your-key-here" \
   CORS_ORIGINS="https://new-url.trycloudflare.com" \
   ./scripts/vlm/start-backend.sh
   ```
2. 在 Vercel 更新 `NEXT_PUBLIC_API_BASE_URL` 并重新部署

> **建议**：使用 Named Tunnel + 自定义域名（如 `api.yourdomain.com`）来避免 URL 变化。

---

## 验证部署

```bash
# 测试后端是否可被公网访问（替换为你的 Tunnel URL）
curl -H "X-API-Key: VLA-your-key-here" \
     https://abc-def-ghi.trycloudflare.com/health

# 期望返回：{"status":"ok"}

# 测试 CORS 预检
curl -X OPTIONS \
     -H "Origin: https://your-app.vercel.app" \
     -H "Access-Control-Request-Method: POST" \
     https://abc-def-ghi.trycloudflare.com/api/v1/generate-listing \
     -v 2>&1 | grep "access-control"
```

---

## 仅使用 Mock 模式（无 GPU 云部署）

如果你只想部署一个演示版本（无需 GPU），可以将后端部署到 Railway、Render 等平台：

1. 不设置 `VLM_BASE_URL`（留空），后端自动使用 mock 模式返回示例数据
2. 在平台设置环境变量 `API_KEYS` 和 `CORS_ORIGINS`
3. 前端 `NEXT_PUBLIC_API_BASE_URL` 指向该平台 URL

**Railway 一键部署**（示例）：
```bash
railway login
cd backend
railway up
```

---

## 安全建议

| 项目 | 建议 |
|---|---|
| 浏览器内密钥 | 页面输入的密钥仍会在浏览器 Network 中可见；这是访问门槛，不是端到端保密。高敏感场景请配合 VPN、IP 白名单或自建鉴权。 |
| API Key 长度 | 至少 40 字符（`VLA-` + `secrets.token_hex(20)`） |
| Key 轮换 | 发现泄漏后立即更换，修改后端 `API_KEYS` 并重启 |
| CORS_ORIGINS | 生产环境**必须**设置为具体域名，不能是 `*` |
| 速率限制 | 默认 30次/分钟/IP，高流量时适当降低 |
| HTTPS | Vercel 和 Cloudflare Tunnel 均自动提供 TLS |

---

## 相关文档

- [本地推理设置](LOCAL_INFERENCE.md) — vLLM + FastAPI 完整启动流程
- [vLLM 脚本说明](../scripts/vlm/README.md) — start-vllm.sh / start-backend.sh 详解
- [环境变量参考](../backend/.env.example) — 后端所有可配置项
