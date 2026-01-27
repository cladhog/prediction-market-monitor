# Prediction Market Arbitrage Monitor

Real-time monitoring tool for prediction market arbitrage opportunities across Polymarket, Kalshi, and other platforms.

## Features

- 📊 **Real-time Monitoring**: Track odds across multiple prediction markets
- 💰 **Arbitrage Detection**: Find spread opportunities >3% across platforms
- 🔔 **Alert System**: Notifications via Telegram, Slack, or Discord
- 📈 **Historical Tracking**: Log opportunities and trends over time
- 🎯 **Smart Filtering**: Focus on high-liquidity markets
- 🌐 **Multi-Platform**: Support for Polymarket, Kalshi, and others

## Market Context

Based on research from @securezer0 and @oddsOnPMKT:
- $260k+ in arbitrage opportunities identified across 4 prediction markets
- 2-4% spreads common during off-hours (2-6 AM EST)
- 70% of traders lose, 63% of markets are illiquid
- Cross-platform correlations show 100-200 basis point divergences
- Best windows: 2-6 AM EST when liquidity is thin but spreads are wide

## Installation

```bash
pip install prediction-market-monitor
```

Or from source:

```bash
git clone https://github.com/cladhog/prediction-market-monitor.git
cd prediction-market-monitor
pip install -e .
```

## Configuration

Create `config.json`:

```json
{
  "polymarket": {
    "enabled": true,
    "min_spread": 0.03,
    "min_liquidity": 5000
  },
  "kalshi": {
    "enabled": true,
    "api_key": "your-api-key"
  },
  "alerts": {
    "telegram": {
      "enabled": true,
      "bot_token": "your-bot-token",
      "chat_id": "your-chat-id"
    },
    "slack": {
      "enabled": false,
      "webhook_url": "https://hooks.slack.com/services/..."
    }
  }
}
```

## Usage

### Start Monitoring

```bash
pm-monitor start
```

### Run Once

```bash
pm-monitor scan
```

### Specific Platforms

```bash
pm-monitor scan --platforms polymarket,kalshi
```

### Custom Thresholds

```bash
pm-monitor start --min-spread 0.05 --min-liquidity 10000
```

### Output Format

```bash
pm-monitor scan --json > opportunities.json
```

## Example Output

```
🔍 Scanning markets...

✅ ARBITRAGE OPPORTUNITY DETECTED!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Event: Trump wins 2024 election
Polymarket: 0.52 (Yes) - $12,450 liquidity
Kalshi:      0.56 (Yes) - $8,230 liquidity
─────────────────────────────────────────────
Spread: 7.69%
Est. Profit: $2,067 (at $5k position)
Risk Rating: ⚠️ Medium
Time: 2024-01-27 03:14:22 UTC

🔔 Alert sent to Telegram

...

📊 Summary (last hour)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Opportunities found: 7
High confidence: 3
Medium confidence: 4
Avg spread: 4.82%
Total est. profit: $8,450
```

## How It Works

1. **Fetch Odds**: Poll Polymarket, Kalshi, and other platforms every 30 seconds
2. **Match Events**: Find correlated events across platforms
3. **Calculate Spreads**: Compare odds for the same outcome
4. **Filter Liquidity**: Only show markets with minimum trading volume
5. **Risk Assessment**: Evaluate confidence based on market depth, volume, history
6. **Alert**: Send notifications when spreads exceed threshold

## Supported Platforms

| Platform | Status | API |
|----------|--------|-----|
| Polymarket | ✅ Full | Official API |
| Kalshi | ✅ Full | REST API |
| Metaculus | 🚧 WIP | Community scraping |
| Manifold | 🚧 WIP | GraphQL API |
| PredictIt | ❌ Pending | No API |

## Risk Disclaimer

Prediction markets are high-risk speculative markets. This tool identifies opportunities but does not guarantee profits.

**Risks:**
- Market illiquidity can trap positions
- Resolution disputes can tie up capital for weeks
- Platform risk (fees changes, frozen markets)
- Odds can change rapidly before you can act

**Best Practices:**
- Start small with test trades
- Never bet more than you can lose
- Diversify across multiple opportunities
- Exit before fees eat your profits
- Monitor for sudden volume spikes (precede corrections)

## Architecture

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  Polymarket │    │   Kalshi    │    │   Others    │
└──────┬──────┘    └──────┬──────┘    └──────┬──────┘
       │                  │                  │
       └──────────────────┴──────────────────┘
                          │
                    ┌─────▼─────┐
                    │  Monitor  │
                    │   Core    │
                    └─────┬─────┘
                          │
                    ┌─────▼─────┐
                    │ Arb Engine │
                    └─────┬─────┘
                          │
       ┌──────────────────┼──────────────────┐
       │                  │                  │
  ┌────▼────┐      ┌────▼────┐      ┌────▼────┐
  │ Alerts  │      │ History │      │ Dashboard│
  └─────────┘      └─────────┘      └─────────┘
```

## Roadmap

- [ ] Auto-trading mode (with safeguards)
- [ ] More platforms (Metaculus, Manifold)
- [ ] Machine learning for opportunity scoring
- [ ] Web dashboard with real-time charts
- [ ] Mobile app for alerts
- [ ] Backtesting and simulation mode
- [ ] Social sentiment integration

## Contributing

Contributions welcome! Areas needing help:
- Additional platform integrations
- Improved arbitrage algorithms
- Better risk scoring
- Documentation and examples

## License

MIT License - see LICENSE file for details

## Support

- 📖 [Documentation](https://github.com/cladhog/prediction-market-monitor/wiki)
- 🐛 [Issues](https://github.com/cladhog/prediction-market-monitor/issues)
- 💬 [Discussions](https://github.com/cladhog/prediction-market-monitor/discussions)

## Acknowledgments

Research and insights from:
- @securezer0 - $260k+ arbitrage discovery
- @oddsOnPMKT - Polymarket arbitrage strategy
- @insidersdotbot - Prediction market intelligence
