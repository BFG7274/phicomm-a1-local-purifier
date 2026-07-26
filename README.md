# Phicomm A1 Local Purifier

将斐讯 A1 空气净化器通过本地 TCP 接入 Home Assistant。

这个项目适用于使用原厂固件的斐讯 A1，不需要刷机或改造设备。通过在局域网 DNS 中将 A1 原厂服务域名指向 Home Assistant，A1 会主动连接本集成提供的本地 TCP 服务。本集成负责接收状态并发送控制命令。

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

本集成会在 Home Assistant 上启动一个 TCP 服务端，默认监听 `9000` 端口。

A1 空气净化器使用原厂固件作为 TCP 客户端主动连接 Home Assistant 的 `9000` 端口。这个端口在 A1 设备固件中写死，普通使用场景下不可修改。因此请确保 Home Assistant 主机的 `9000` 端口可用，并允许局域网设备访问。

如需显式配置监听端口，可在 `configuration.yaml` 中加入：

```yaml
phicomm_a1_local_purifier:
  port: 9000
```

除非你已经修改了 A1 设备固件中的连接端口，否则不要将这里改成其他端口。

重启 Home Assistant 后添加设备：

1. 进入 `设置` -> `设备与服务`。
2. 点击 `添加集成`。
3. 搜索 `Phicomm A1 Local Purifier`。
4. 输入 A1 连接到 Home Assistant 时使用的来源 IP。
5. 填写名称并提交。

## 设备侧要求

A1 会主动连接到以下 TCP 地址：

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

A1 设备侧连接端口是写死的 `9000`。如果 Home Assistant 没有监听 `9000`，设备将无法连接。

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

- 查找并停止占用 Home Assistant 主机 `9000` 端口的其他程序。
- 重启 Home Assistant。
- 不建议修改 `phicomm_a1_local_purifier.port`，除非你也修改了 A1 固件中的连接端口。

## 许可

MIT
