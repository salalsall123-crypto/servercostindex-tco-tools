# servercost-tco (简体中文)

**Languages:** [English](README.md) | [简体中文](README.zh-CN.md) | [Français](README.fr.md) | [Русский](README.ru.md)

轻量级、零依赖的 Python CLI 与库，用于计算 **VPS / 云服务器 24 个月总持有成本（TCO）**、**续费涨价幅度** 以及 **GPU 730 小时/月标准化价格**。

由 **[ServerCostIndex](https://servercostindex.online/zh/)** 维护（零推广返佣、可独立核验的基础设施成本数据库）。

## 安装与下载
```bash
pip install --upgrade servercost-tco
```
- **PyPI:** https://pypi.org/project/servercost-tco/
- **源码 ZIP 下载:** https://github.com/salalsall123-crypto/servercost-tco/archive/refs/heads/main.zip

## 使用示例
```bash
# 计算 12 个月促销价 $12.99/月、续费 $28.99/月 的 24 个月 TCO
servercost-tco --promo 12.99 --promo-months 12 --renewal 28.99

# 将按小时计费的 GPU 换算为每月 730 小时（365 × 24 ÷ 12）
servercost-tco --gpu-hourly 1.99
```

## 在线中文工具与 2026 实测报告
- **[全球服务器、VPS 与 GPU 价格地图](https://servercostindex.online/zh/tools/global-infrastructure-map/)** — 覆盖 47 个数据中心节点的 7,270+ 已核验报价
- **[2026年VPS续费涨价分化研究报告](https://servercostindex.online/zh/guides/vps-vs-cloud-renewal-trap-study/)** — 1,060 款方案实测（74.7% VPS 续费涨价 vs 2.9% 云服务器）
- **[GPU 云服务器价格指数（730h/月）](https://servercostindex.online/zh/gpu/)**
- **[Hugging Face LLM 显存与 GPU 空间](https://huggingface.co/spaces/tradebordermai/llm-vram-and-gpu-tco-index)**
