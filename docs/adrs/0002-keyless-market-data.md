# 2. Market data without API keys

Date: 2026-12-01. Status: accepted.

## Context

Every chart depended on one paid CoinGecko key. When it lapsed, the product went dark. Several series were also placeholders: random numbers for taker ratio and funding, and a volatility history drawn from one index and a fixed smile.

## Decision

Use only public, keyless endpoints from the venues where trading happens: Binance for spot candles, OKX and Hyperliquid for open interest and funding, Deribit for options, with CoinPaprika for market capitalisation, Coin Metrics for Bitcoin prices before 2017 and Alternative.me for sentiment. A worker stores what it reads. Charts whose source cannot be read this way are removed rather than approximated.

## Consequences

Anyone can run the terminal without an account. Each venue can change or rate-limit its endpoint, so every source is isolated: one failing leaves its last stored reading in place and the others unaffected. Coin Metrics community data is licensed for non-commercial use with attribution.
