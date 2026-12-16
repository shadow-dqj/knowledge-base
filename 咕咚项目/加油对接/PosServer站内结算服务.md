---
title: PosServer站内结算服务
date: 2026-12-10
updated: 2026-12-10
tags:
  - 咕咚项目
  - PosServer
  - 站内服务
  - 结算
status: 已完成
aliases:
  - PosServer
---
# PosServer 站内结算服务

> [!info] 定位
> 部署在油站局域网内的 C# 服务（监听 :4545），是油机结算、油枪状态、线上支付回写的枢纽。属于 [[加油对接知识图谱]] 的站端节点。

## HTTP 路由（PosServer/Program.cs）

| 路由 | 作用 |
| --- | --- |
| `/payway` | 结算：先查 Redis `s_consorder:{flowno}` 与 `IsMallSettledLock`（lockid 为商城前缀且 isstate=0 时短路），否则 `DbClass.ReckBt` 正常结算 |
| `/sendqty` | 发定量（车牌付预授权场景） |
| `/consorderpay` | 车牌付支付 |
| `/GetLastTrade` | 取某枪最新流水（大屏 WS 驱动轮询用） |
| `/getgunlist` / `/getuseraccount` | 枪列表 / 用户账户 |
| `/oil` | WebSocket，推送油机实时状态（gun_state/money/quantity/posttc） |

## MQTT 订阅（Program.cs 168 行附近）

- `s_consorder/{companyid}/{stationId}`、`plugin/store-oil-station/orderPay/success/1/{StationNo}`。
- 收到后：写 Redis `s_consorder:{stationorderid}`（TTL 6000s）+ `SetSendState_orderno`（SQL Server `trade_sendqty` 标已付；payway 6/11/14 同步更新 `trade.pay_way`）。
- `IsMallSettledLock` 机制意味着：**商城锁单后站内 /payway 会被短路**——这是防"双边收钱"的现有抓手。

## 周期补结算（PosServer.Data/ClassCodoon.cs）

- `SendTradeInfo`：扫未结算单 `GetSetdTrade`，逐条 `ICAddConsOrder` 做车牌付补结算。

## 与大屏前端的关系

- 大屏 `pages/index/index.vue` 通过 `ws://{oilApiUrl}/oil?gunno=...` 收油机状态；posttc 变化 → `/GetLastTrade` 取最新流水 → 未支付订单金额落本地 → 按 payType 分流收银。

## 关联

- 商城闪付锁单设计（待实施）依赖 `IsMallSettledLock` 前缀约定，见 [[加油对接问题与风险清单]]。
- 车牌付细节见 [[车牌付三通道]]。