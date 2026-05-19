# Python Server

基于 FastAPI 的 AIGC 代理服务，负责读取场景配置、生成 RTC Token，并代理火山引擎 `StartVoiceChat` / `StopVoiceChat` 等 OpenAPI。

## 启动

```bash
cd server_python
pip install -r requirements.txt
python main.py
```

服务默认监听：`http://0.0.0.0:3001`

## 场景配置（scenes）

### 1. 创建 `scenes` 目录

在 `server_python` 下新建 `scenes` 文件夹（若不存在）：

```text
server_python/
├── main.py
├── utils.py
└── scenes/          ← 场景 JSON 放这里
    └── Custom.json
```

### 2. 新建 `Custom.json`

以仓库内的 **`server_python/scenes/Custom.json.example`** 为模板，复制为 `Custom.json` 后填写控制台参数：

```bash
cd server_python
mkdir -p scenes
cp scenes/Custom.json.example scenes/Custom.json
# 编辑 scenes/Custom.json，填入 AK/SK、AppId、Token 等
```

> **说明**
> - 文件名（不含 `.json`）即场景 ID，例如 `Custom.json` → 场景 ID 为 `Custom`。
> - 文件名大小写敏感，须与前端请求中的 `SceneID` 一致。
> - `scenes/*.json` 已在 `.gitignore` 中忽略（仅 `*.example.json` 会提交），避免密钥泄露。

### 3. JSON 结构说明

| 区块 | 作用 |
|------|------|
| `SceneConfig` | 场景展示信息（名称、图标等），由 `/getScenes` 返回给前端 |
| `AccountConfig` | 火山引擎 AK/SK，用于 OpenAPI 签名 |
| `RTCConfig` | RTC 进房参数（AppId、RoomId、UserId、Token 等） |
| `VoiceChat` | AIGC 对话参数（ASR / LLM / TTS、智能体 ID 等），用于 `StartVoiceChat` |

若 `RTCConfig` 中未填写 `RoomId`、`UserId` 或 `Token`，但配置了 `AppKey`，服务会在 `/getScenes` 时自动生成并回填。

### 4. 服务端如何加载

启动时在 `main.py` 中读取 `scenes` 目录下所有 `.json`：

```python
# server_python/main.py
SCENES = read_files('./scenes', '.json')
```

`utils.read_files` 会以**文件名**为 key 载入配置，例如 `scenes/Custom.json` → `SCENES["Custom"]`。

修改或新增 JSON 后需**重启** Python 服务。

## 与前端、接口的关联

前端通过 `src/config/index.ts` 中的 `AIGC_PROXY_HOST`（默认 `http://<hostname>:3001`）访问本服务。

| 接口 | 说明 |
|------|------|
| `POST /getScenes` | 返回所有场景列表及 RTC 进房信息；前端启动时调用（见 `src/pages/MainPage/index.tsx`） |
| `POST /proxy?Action=StartVoiceChat` | 请求体传 `SceneID`，服务端用对应 JSON 的 `VoiceChat` 调用火山 API |
| `POST /proxy?Action=StopVoiceChat` | 同上，按 `SceneID` 停止任务 |

前端在进房、启停智能体时传入场景 ID（与 JSON 文件名一致）：

```typescript
// src/lib/RtcClient.ts
await Apis.VoiceChat.StartVoiceChat({ SceneID: scene });  // scene === "Custom"
await Apis.VoiceChat.StopVoiceChat({ SceneID: scene });
```

页面加载时 `getScenes` 会取第一个场景的 `scene.id` 作为当前场景；多场景时可在前端扩展场景切换逻辑。

## 参数获取

- **AccountConfig**：https://console.volcengine.com/iam/keymanage/
- **RTCConfig（AppId / AppKey）**：https://console.volcengine.com/rtc/aigc/listRTC
- **VoiceChat（ASR / LLM / TTS 等）**：https://www.volcengine.com/docs/6348/1558163  
  也可通过 [快速跑通 Demo](https://console.volcengine.com/rtc/aigc/run?s=g) 获取参数，点击「接入 API」复制到 JSON。

## 新增场景

1. 在 `server_python/scenes/` 下新增 `YourScene.json`（参考 `Custom.json`）。
2. 填写完整配置后重启 Python 服务。
3. 前端调用 `StartVoiceChat` / `StopVoiceChat` 时使用 `SceneID: "YourScene"`。

## 说明

本仓库使用 **Python 服务**（`server_python/`），根目录下的 `Server/`（Node 版）已加入 `.gitignore`，不会提交到远程仓库。
