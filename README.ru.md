# servercost-tco (Русский)

**Languages:** [English](README.md) | [简体中文](README.zh-CN.md) | [Français](README.fr.md) | [Русский](README.ru.md)

Лёгкая Python-утилита без внешних зависимостей для расчёта **24-месячной совокупной стоимости владения (TCO)** VPS и облачных серверов, выявления **роста цены при продлении** и пересчёта **почасовой аренды GPU на 730 часов/месяц**.

Проект команды **[ServerCostIndex](https://servercostindex.online/en/)** ([Методология](https://servercostindex.online/en/methodology/)) — независимый каталог без партнёрских ссылок.

## Установка и скачивание
```bash
pip install --upgrade servercost-tco
```
- **PyPI:** https://pypi.org/project/servercost-tco/
- **Скачать ZIP:** https://github.com/salalsall123-crypto/servercost-tco/archive/refs/heads/main.zip

## Примеры использования
```bash
# Проверка TCO на 12/24/36 месяцев при промо-цене $12.99 и продлении $28.99
servercost-tco --promo 12.99 --promo-months 12 --renewal 28.99

# Пересчёт почасовой цены GPU на 730 часов/месяц (365 × 24 ÷ 12)
servercost-tco --gpu-hourly 1.99
```

## Бесплатные онлайн-инструменты и исследования 2026 (EN)
- **[Глобальная карта цен VPS, Cloud и GPU](https://servercostindex.online/en/tools/global-infrastructure-map/)** — 7 270+ проверенных тарифов в 47 локациях
- **[Калькулятор 24-месячного TCO](https://servercostindex.online/en/calculator/)**
- **[Проверка политик Port 25 (SMTP) и KYC](https://servercostindex.online/en/tools/port-25-kyc-checker/)**
- **[Калькулятор VRAM для LLM](https://servercostindex.online/en/tools/llm-vram-calculator/)**
- **[Исследование скачков цен при продлении VPS (1 060 тарифов)](https://servercostindex.online/en/guides/vps-vs-cloud-renewal-trap-study/)**
