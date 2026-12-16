---
title: 加油流水通道-MQTT到datahub
date: 2026-12-10
updated: 2026-12-10
tags:
  - 咕咚项目
  - datahub
  - MQTT
  - 加油流水
status: 已完成
aliases:
  - MQTT加油流水通道
---
# 加油流水通道：MQTT → datahub

> [!info] 定位
> 加油机流水的唯一实时进入通道。属于 [[加油对接知识图谱]] 的数据源节点。

## 链路

```mermaid
sequenceDiagram
    participant OS as oilserver.exe(站端)
    participant MQ as MQTT Broker
    participant DH as datahub
    OS->>MQ: plugin/store-oil-station/trade/result/{站号} (QoS1)
    MQ->>DH: DatahubOilTradeMqttHandler
    DH->>DH: OilTradeIngressService 落库
    Note over DH: oil_trade(结构化) + oil_trade_payload(原文)
```

## 事实

- **发布方**：controlmanagement 的 `oilserver.exe`（原生程序，UPX 加壳无法反编译；实测档案见 `controlmanagement/analysis/docs/00-facts.md`）。
- **接收方**：`mall4cloud-datahub/.../listener/DatahubOilTradeMqttHandler.java` → `ingress/OilTradeIngressService.java`。
- **落库**：`mall4cloud_datahub.oil_trade`（结构化）+ `oil_trade_payload`（原始报文）。
  - 索引：`(station_no, mach_time, id)`、`(station_no, flow_no)`。
- **报文字段**（本地实测真实数据）：`terminal`（如 `02_1`，与商城 `station_oil_nozzle.gun_no` 格式一致）、`nzn`、`oilcode`、`qty`、`price`、`money`、`oldprice`、`oldmoney`、`machtime`、`pctime`（常空）、`carno`（常"无牌车"）、`cardtype`、`payway`。
- **时效**：MQTT 到达约滞后挂枪 12 秒（实测）。
- **本地数据**：55 行，站 8888888/00000005；payway=1 cardtype=04（员工卡现金）52 条 + payway=4（IC 卡 GOVTEST）3 条。

## 跨渠道归并

- `OilTradeIdentityService` 按 `(station_id, trade_flow_no)` 在 `datahub_trade_identity` 归并三渠道：MQTT / OilTradeAll（Canal 旧镜像）/ 大屏 inbox 事件，产出 canonical_source_ref。
- **已实测的归并失败案例**：同一批 flow 2137-2143，MQTT 报站号 8888888、大屏 inbox 报站号 00000001（无映射），identity 产生两个 station_id 身份。见 [[加油对接问题与风险清单]]。
- 站号映射靠 `StationInfo.station_code` 人工维护（本地 66 站仅 13 站有映射）；8888888 映射到商城"顺通四站"（`8f46f489...fd`），与"88站"（`...fd2`）是不同门店。

## 旧镜像表

- `OilTradeAll`（Canal CDC 镜像）**没有 payway 字段**，只能靠 cardtype 推支付方式；不作为支付方式事实源。

## 关联

- 支付方式解释见 [[支付方式字典-payway映射]]。
- 大屏支付事件见 [[大屏收款同步链路]]。