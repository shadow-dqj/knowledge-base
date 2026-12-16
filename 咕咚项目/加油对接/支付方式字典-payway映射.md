---
title: 支付方式字典-payway映射
date: 2026-12-10
updated: 2026-12-10
tags:
  - 咕咚项目
  - datahub
  - 支付方式
  - 字典
status: 已完成
aliases:
  - payway字典
---
# 支付方式字典（payway 映射）

> [!info] 定位
> 咕咚 payway、大屏映射、datahub StandardPayMethod 三方口径对照。属于 [[加油对接知识图谱]] 的字典节点。

## 对照表

| 咕咚 payway | 含义 | 大屏前端映射(App.vue) | datahub StandardPayMethod | OilTradePaymentPolicy |
| --- | --- | --- | --- | --- |
| 0 | 试机 | 其他10 | 0 试机 | — |
| 1 | 现金 | 现金1 | 1 现金 | 开票 |
| 2 | 扫码 | 扫码2 | 2 扫码 | 开票 |
| 3 | 网约车 | 网约车3 | 3 网约车 | 开票 |
| 4 | IC卡 | — | 4 IC卡 | 开票 |
| 5 | 高德 | 高德5 | 5 高德 | 仅展示 |
| 6 | 车牌付 | 车牌付6 | 6 车牌付 | HTTP_OWNED（咕咚持有） |
| 7 | 会员 | — | 7 会员 | HTTP_OWNED |
| 8 | 抖音 | 抖音8 | 8 抖音 | HTTP_OWNED |
| 9 | 快手 | 快手9 | 9 快手 | 仅展示 |
| 10 | 微信/其他 | 其他10 | 10 微信 | — |
| 11/12/13 | 盛创车牌付等 | — | UNKNOWN 255 | — |
| 14 | 商城车牌付 | — | （PosServer 回写口径） | — |

## 注意

- datahub 端：咕咚原始 payway 0-10 直取；11/12/13 → UNKNOWN(255)。
- 大屏前端有自己的一组映射（现金1/扫码2/网约车3/高德5/车牌付6/抖音8/快手9/其他10），与咕咚字典大体一致但"10"语义是兜底。
- 大屏扫码付本地订单 payType 记 "99"（AggregatePayLocalPayType），与油机 payway 不是同一命名空间，见 [[大屏扫码付聚合支付链路]]。
- 旧镜像表 OilTradeAll 无 payway 字段，不能作为支付方式事实源。