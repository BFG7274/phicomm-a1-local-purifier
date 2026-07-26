# Phicomm A1 Local Purifier

让斐讯 A1 空气净化器通过局域网接入 Home Assistant。

斐讯 A1 使用原厂固件即可接入，不需要刷机或改造设备。只要在局域网 DNS 中把 A1 原厂服务域名 `aircleanerconnecter.phicomm.com` 指向 Home Assistant，A1 就会主动连接本集成提供的 TCP 服务。

Home Assistant 没有独立的 `air_purifier` 实体平台，因此本集成使用 `fan` 实体提供开关、风量和模式控制。设备名称、型号和预设模式仍按空气净化器显示。

## 功能

- 通过局域网控制，不依赖云服务。
- A1 主动连接 Home Assistant，连接状态会反映到实体可用性。
- 支持多台 A1，通过设备来源 IP 区分设备。
- 支持开关和风量百分比控制。
- 支持 `normal`、`silent`、`turbo` 三种预设模式。
- 支持通过 HACS 安装。

## 安装

### HACS

1. 打开 Home Assistant，进入 `HACS` -> `Integrations`。
2. 打开右上角菜单，选择 `Custom repositories`。
3. 填入本仓库地址：

   `https://github.com/BFG7274/phicomm-a1-local-purifier`

4. Category 选择 `Integration`，点击添加。
5. 搜索 `Phicomm A1 Local Purifier` 并安装。
6. 重启 Home Assistant。

### 手动安装

将集成目录复制到 Home Assistant 的 `custom_components` 目录：

```bash
cp -r custom_components/phicomm_a1_local_purifier /config/custom_components/phicomm_a1_local_purifier
```

复制完成后重启 Home Assistant。

## 配置

### 1. 配置局域网 DNS

将下面的域名解析到 Home Assistant 的 IP 地址：

```text
aircleanerconnecter.phicomm.com -> <home-assistant-ip>
```

可以使用路由器的 DNS/hosts 功能，也可以使用 AdGuard Home、Pi-hole 或 OpenWrt dnsmasq 添加重写记录。请确认 A1 使用的 DNS 确实是这台路由器或本地 DNS 服务。

### 2. 确认 TCP 端口

本集成会在 Home Assistant 上启动 TCP 服务端，默认监听 `9000` 端口。A1 使用原厂固件作为 TCP 客户端，主动连接：

```text
<home-assistant-ip>:9000
```

`9000` 端口已经写死在 A1 固件中，普通使用场景下不能修改。因此请确保：

- Home Assistant 主机的 `9000` 端口没有被其他程序占用。
- 局域网设备可以访问 Home Assistant 的 TCP `9000` 端口。
- Home Assistant 主机防火墙允许入站 TCP `9000`。

如需显式配置监听端口，可以在 `configuration.yaml` 中写入：

```yaml
phicomm_a1_local_purifier:
  port: 9000
```

除非同时修改了 A1 固件中的连接端口，否则不要把这里改成其他端口。修改 YAML 后需要重启 Home Assistant。

### 3. 添加集成

1. 进入 `设置` -> `设备与服务`。
2. 点击 `添加集成`。
3. 搜索 `Phicomm A1 Local Purifier`。
4. 填写 A1 连接到 Home Assistant 时使用的来源 IP。
5. 填写设备名称并提交。

## Home Assistant 服务

设备会以 `fan` 实体出现，例如：

```text
fan.phicomm_a1
```

开机：

```yaml
service: fan.turn_on
target:
  entity_id: fan.phicomm_a1
```

设置风量：

```yaml
service: fan.set_percentage
target:
  entity_id: fan.phicomm_a1
data:
  percentage: 50
```

设置预设模式：

```yaml
service: fan.set_preset_mode
target:
  entity_id: fan.phicomm_a1
data:
  preset_mode: silent
```

关机：

```yaml
service: fan.turn_off
target:
  entity_id: fan.phicomm_a1
```

## 通信协议

消息格式为：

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

设备风速范围为 `30-85`，Home Assistant 会自动把百分比映射到这个范围。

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

### 实体不可用

- 确认 `aircleanerconnecter.phicomm.com` 已解析到 Home Assistant IP。
- 确认 A1 使用的 DNS 包含这条解析记录。
- 确认 A1 可以访问 Home Assistant 的 TCP `9000` 端口。
- 确认集成中填写的来源 IP 与 A1 的实际来源 IP 一致。
- 查看 Home Assistant 日志中是否有 `Phicomm A1` 相关错误。

### 控制无效

- 确认实体处于可用状态。
- 确认 A1 使用的是原厂固件。
- 确认设备发送和接收的协议与本文档一致。
- 确认 Home Assistant 主机的防火墙没有拦截 TCP `9000`。

### 端口被占用

- 找出占用 Home Assistant 主机 `9000` 端口的程序并停止它。
- 重启 Home Assistant。
- 不要只修改 `phicomm_a1_local_purifier.port`，因为 A1 固件中的连接端口也是 `9000`。

## 许可

MIT
