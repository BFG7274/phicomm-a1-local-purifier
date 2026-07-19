# Phicomm A1 Local Purifier

将斐讯 A1 空气净化器通过本地 TCP 接入 Home Assistant。

这个项目适用于已经刷入/改造为可连接 Home Assistant TCP 服务的斐讯 A1。设备会主动连接 Home Assistant，本集成负责接收状态并发送控制命令。

> Home Assistant 目前没有独立的 `air_purifier` 实体平台。空气净化器的风量、开关和模式控制会按 Home Assistant 惯例暴露为 `fan` 实体，但设备名称、型号和预设模式都按空气净化器语义组织。

## 功能

- 本地局域网控制，不依赖云服务。
- 设备主动连接 Home Assistant，连接状态用于实体可用性。
- 支持多台 A1，通过设备来源 IP 区分。
- 支持开关。
- 支持风量百分比控制。
- 支持预设模式：`normal`、`silent`、`turbo`。
- 支持 HACS 自定义仓库安装。

## 安装

### 方式一：HACS

1. 打开 Home Assistant。
2. 进入 `HACS` -> `Integrations`。
3. 点击右上角菜单，选择 `Custom repositories`。
4. 填入本仓库地址。
5. Category 选择 `Integration`。
6. 添加后搜索 `Phicomm A1 Local Purifier` 并安装。
7. 重启 Home Assistant。

### 方式二：手动安装

复制目录：

```bash
cp -r custom_components/phicomm_a1_local_purifier /config/custom_components/phicomm_a1_local_purifier
```

然后重启 Home Assistant。

## 配置

默认监听端口是 `9000`。如需修改，在 `configuration.yaml` 中加入：

```yaml
phicomm_a1_local_purifier:
  port: 9000
```

重启 Home Assistant 后添加设备：

1. 进入 `设置` -> `设备与服务`。
2. 点击 `添加集成`。
3. 搜索 `Phicomm A1 Local Purifier`。
4. 输入 A1 连接到 Home Assistant 时使用的来源 IP。
5. 填写名称并提交。

## 设备侧要求

A1 需要主动连接到 Home Assistant 的 TCP 地址：

```text
<home-assistant-ip>:9000
```

并且需要在你的局域网 DNS 中将下面的域名指向 Home Assistant 的 IP：

```text
aircleanerconnecter.phicomm.com -> <home-assistant-ip>
```

常见做法：

- 在路由器的 DNS/hosts/域名劫持功能中添加静态解析。
- 使用 AdGuard Home、Pi-hole、OpenWrt dnsmasq 等本地 DNS 服务添加重写记录。
- 确认 A1 使用的 DNS 是你的路由器或本地 DNS 服务。

如果你修改了监听端口，请同时确认设备固件连接的端口也改为新的端口。

## Home Assistant 服务

实体会出现在 `fan` 域下，例如：

```text
fan.phicomm_a1
```

常用服务：

```yaml
service: fan.turn_on
target:
  entity_id: fan.phicomm_a1
```

```yaml
service: fan.set_percentage
target:
  entity_id: fan.phicomm_a1
data:
  percentage: 50
```

```yaml
service: fan.set_preset_mode
target:
  entity_id: fan.phicomm_a1
data:
  preset_mode: silent
```

```yaml
service: fan.turn_off
target:
  entity_id: fan.phicomm_a1
```

## 协议说明

消息格式：

```text
HEADER + JSON_DATA + FOOTER
```

状态上报：

```json
{
  "datatype": "mode",
  "data": {
    "speed": 58,
    "mode": 2
  }
}
```

控制命令：

```json
{
  "datatype": "control",
  "data": {
    "speed": 58,
    "mode": 2
  }
}
```

模式值：

| 值 | 含义 |
| --- | --- |
| `0` | 关闭 |
| `1` | 开启 |
| `2` | 普通模式 |
| `4` | 静音模式 |
| `5` | 强劲模式 |

风速范围为 `30-85`。Home Assistant 中的百分比会自动映射到这个范围。

## 目录结构

```text
custom_components/phicomm_a1_local_purifier/
├── __init__.py
├── config_flow.py
├── const.py
├── device.py
├── fan.py
├── manifest.json
├── protocol.py
└── services.yaml

hacs.json
README.md
```

## 排错

实体不可用：

- 确认 `aircleanerconnecter.phicomm.com` 已解析到 Home Assistant IP。
- 确认 A1 当前使用的是包含上述解析规则的 DNS。
- 确认 A1 已连接到 Home Assistant IP 和端口。
- 确认 Home Assistant 主机防火墙允许入站 TCP 端口 `9000`。
- 确认集成中填写的 IP 与 A1 的实际来源 IP 一致。

控制无效：

- 确认实体处于可用状态。
- 查看 Home Assistant 日志中是否有 `Phicomm A1` 相关错误。
- 确认设备固件发送和接收的协议与本文档一致。

端口占用：

- 修改 `configuration.yaml` 中的 `phicomm_a1_local_purifier.port`。
- 重启 Home Assistant。
- 同步修改 A1 设备侧连接地址。

## 开源前准备

发布到 GitHub 前，请替换：

- `custom_components/phicomm_a1_local_purifier/manifest.json` 中的 `documentation`。
- `custom_components/phicomm_a1_local_purifier/manifest.json` 中的 `issue_tracker`。
- `custom_components/phicomm_a1_local_purifier/manifest.json` 中的 `codeowners`。

## 许可

MIT
