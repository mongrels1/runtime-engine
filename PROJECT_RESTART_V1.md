# HELIX TRADING FRAMEWORK — PROJECT RESTART DOCUMENT

## CURRENT SYSTEM VERSION

2026-05-21_CODE-36_PRE-FINAL

---

# PROJECT STATUS

Estimated Blueprint V1 Completion:

~97–98%

The foundational architecture is complete.

Remaining work is primarily:

- data quality
- broker integration
- UI/dashboard
- execution realism

The system has successfully evolved from:

basic scanner

into:

adaptive modular options-trading framework

---

# CURRENT SYSTEM CAPABILITIES

## MARKET ENGINE

Implemented:

- SPY market data
- SMA50
- SMA200
- Trend detection
- Volatility regime classification
- VIX engine
- IV Rank engine
- IV environment classification

Files:

- data_provider.py
- market_data_provider.py
- volatility_engine.py
- strategy.py

---

# STRATEGY ENGINE

Implemented adaptive strategy matrix:

| Market Condition | Strategy |
|---|---|
| Bullish + High IV | Put Credit Spread |
| Bearish + High IV | Call Credit Spread |
| Neutral + High IV | Iron Condor |
| Bullish + Low IV | Call Debit Spread |
| Bearish + Low IV | Put Debit Spread |

Core files:

- strategy.py
- options_scanner.py
- debit_scanner.py

---

# OPTIONS ENGINE

Implemented:

- Put Credit Spread Scanner
- Call Credit Spread Scanner
- Iron Condor Scanner
- Call Debit Spread Scanner
- Put Debit Spread Scanner

Features:

- spread-width search
- risk validation
- liquidity filters
- delta filtering
- debit/credit validation
- search diagnostics
- rejection reporting

Files:

- options_scanner.py
- debit_scanner.py

---

# RISK ENGINE

Implemented:

- 2% account risk model
- max loss enforcement
- contract sizing
- spread approval engine
- trade blocking
- risk explanations

Files:

- risk_manager.py

---

# EVENT + TIME FILTERS

Implemented:

- macro event filters
- CPI/FOMC suppression framework
- opening volatility filter
- preferred entry windows
- market-hours restrictions

Files:

- event_filter.py
- time_filter.py

---

# TRADE MANAGEMENT

Implemented:

- 50% profit target
- 2x stop-loss logic
- exit-before-21-DTE framework

Files:

- trade_manager.py

---

# GREEKS ENGINE

Implemented:

- Delta
- Gamma
- Theta
- Vega

Current implementation uses estimated IV from VIX approximation.

File:

- greeks_engine.py

---

# PERFORMANCE + ANALYTICS

Implemented:

- trade journal
- lifecycle tracking
- realized P/L
- win rate
- expectancy
- profit factor
- drawdown tracking
- equity curve

Files:

- journal.py
- lifecycle.py
- performance.py
- close_trade.py

---

# PAPER TRADING SYSTEM

Implemented:

- paper trade creation
- paper trade persistence
- paper trade summaries

Files:

- paper_trader.py
- paper_summary.py

---

# OUTPUT FILES GENERATED

Current runtime generates:

- trade_log.csv
- trade_journal.csv
- trade_lifecycle.csv
- paper_trades.csv

---

# MAIN RUNTIME

Primary runtime file:

- main.py

The runtime now includes:

- adaptive strategy routing
- risk engine
- event filters
- time filters
- Greeks attachment
- journal logging
- lifecycle logging
- paper trade logging
- performance summaries
- paper summaries

---

# ARCHITECTURE STATUS

The framework is now modular.

Major architectural achievement:

data → strategy → risk → execution → logging → analytics

This was the core blueprint objective.

---

# MOST IMPORTANT MILESTONE ACHIEVED

The system is now adaptive.

It changes behavior dynamically based on:

- trend
- volatility
- IV environment
- risk constraints
- market timing

This is the central intelligence layer of the framework.

---

# REMAINING HIGH-PRIORITY BUILDS

## CODE-37+

Recommended next roadmap:

### CODE-37
Dashboard/UI layer

Possible stack:

- Streamlit
- Flask
- Electron

---

### CODE-38
Broker/API integration

Possible APIs:

- Schwab
- Tradier
- Interactive Brokers
- Polygon

---

### CODE-39
Paper trade lifecycle automation

Goals:

- auto-close simulation
- DTE countdown
- stop-loss simulation
- profit-target simulation

---

### CODE-40
Production-grade Greeks + IV

Upgrade:

- replace VIX-estimated IV
- use real option-chain IV data

---

### CODE-41
Market regime engine

Add:

- trending regime
- range regime
- crash regime
- momentum regime

---

# CURRENT STABILITY STATUS

Current codebase is stable.

Most recent stable snapshot:

2026-05-21_CODE-34_STABLE

Recommended next snapshot:

2026-05-21_CODE-38_FINAL_V1

---

# IMPORTANT DEVELOPMENT RULES

## ALWAYS USE FULL OVERWRITES

Avoid partial edits.

Use complete overwrite files whenever modifying:

- main.py
- performance.py
- scanner modules

This prevents:

- indentation errors
- merge corruption
- import mismatches

---

# SNAPSHOT DISCIPLINE

Stable snapshots should be created after major milestones.

Current snapshot progression:

- CODE-24_STABLE
- CODE-26_STABLE
- CODE-29_STABLE
- CODE-30_STABLE
- CODE-31_STABLE
- CODE-33_STABLE
- CODE-34_STABLE

---

# PROJECT STATE SUMMARY

This is no longer:

toy scanner

Current state:

adaptive modular trading framework

The remaining work is refinement and production realism — not foundational architecture.