"""
Core monitoring engine for prediction market arbitrage
"""

import asyncio
import json
import logging
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set
import aiohttp

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Platform(Enum):
    """Supported prediction market platforms"""
    POLYMARKET = "polymarket"
    KALSHI = "kalshi"
    METACULUS = "metaculus"
    MANIFOLD = "manifold"


class RiskLevel(Enum):
    """Risk assessment for arbitrage opportunities"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class MarketOdds:
    """Odds for a specific market outcome"""
    platform: Platform
    market_id: str
    event_title: str
    outcome: str
    yes_price: float  # 0.0 to 1.0
    liquidity: float  # In USD
    timestamp: datetime = field(default_factory=datetime.utcnow)
    raw_data: dict = field(default_factory=dict)


@dataclass
class ArbitrageOpportunity:
    """Detected arbitrage opportunity"""
    event_title: str
    outcome: str
    markets: List[MarketOdds]
    spread: float  # As percentage (e.g., 0.05 for 5%)
    min_spread_price: float
    max_spread_price: float
    estimated_profit: float  # For a $5k position
    risk_level: RiskLevel
    confidence: float  # 0.0 to 1.0
    detected_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "event_title": self.event_title,
            "outcome": self.outcome,
            "spread": f"{self.spread * 100:.2f}%",
            "min_price": f"{self.min_spread_price:.4f}",
            "max_price": f"{self.max_spread_price:.4f}",
            "estimated_profit": self.estimated_profit,
            "risk_level": self.risk_level.value,
            "confidence": f"{self.confidence:.2f}",
            "markets": [
                {
                    "platform": m.platform.value,
                    "price": f"{m.yes_price:.4f}",
                    "liquidity": m.liquidity,
                    "timestamp": m.timestamp.isoformat(),
                }
                for m in self.markets
            ],
            "detected_at": self.detected_at.isoformat(),
        }


class PolymarketAPI:
    """Interface to Polymarket API"""

    def __init__(self, session: aiohttp.ClientSession):
        self.session = session
        self.base_url = "https://api.polymarket.com"

    async def get_markets(self) -> List[MarketOdds]:
        """Fetch current markets from Polymarket"""
        try:
            url = f"{self.base_url}/markets"
            params = {"active": "true", "limit": "100"}

            async with self.session.get(url, params=params) as response:
                response.raise_for_status()
                data = await response.json()

                markets = []
                for item in data:
                    try:
                        # Extract YES price (price of "Yes" outcome)
                        yes_price = item.get("price", 0) / 100.0 if "price" in item else 0
                        liquidity = item.get("liquidity", 0)

                        if yes_price > 0 and liquidity > 0:
                            market = MarketOdds(
                                platform=Platform.POLYMARKET,
                                market_id=item.get("id", ""),
                                event_title=item.get("question", "Unknown Event"),
                                outcome="Yes",
                                yes_price=yes_price,
                                liquidity=liquidity,
                                raw_data=item,
                            )
                            markets.append(market)
                    except Exception as e:
                        logger.warning(f"Error parsing Polymarket market: {e}")
                        continue

                logger.info(f"Fetched {len(markets)} markets from Polymarket")
                return markets

        except Exception as e:
            logger.error(f"Error fetching Polymarket markets: {e}")
            return []


class KalshiAPI:
    """Interface to Kalshi API"""

    def __init__(self, session: aiohttp.ClientSession, api_key: Optional[str] = None):
        self.session = session
        self.api_key = api_key
        self.base_url = "https://api.kalshi.co/v1"

    async def get_markets(self) -> List[MarketOdds]:
        """Fetch current markets from Kalshi"""
        try:
            headers = {}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"

            url = f"{self.base_url}/markets"
            params = {"limit": "100"}

            async with self.session.get(url, params=params, headers=headers) as response:
                response.raise_for_status()
                data = await response.json()

                markets = []
                for item in data.get("markets", []):
                    try:
                        # Extract YES price
                        yes_price = item.get("yes_price", 0)
                        liquidity = item.get("volume", 0)

                        if yes_price > 0 and liquidity > 0:
                            market = MarketOdds(
                                platform=Platform.KALSHI,
                                market_id=item.get("id", ""),
                                event_title=item.get("title", "Unknown Event"),
                                outcome="Yes",
                                yes_price=yes_price,
                                liquidity=liquidity,
                                raw_data=item,
                            )
                            markets.append(market)
                    except Exception as e:
                        logger.warning(f"Error parsing Kalshi market: {e}")
                        continue

                logger.info(f"Fetched {len(markets)} markets from Kalshi")
                return markets

        except Exception as e:
            logger.error(f"Error fetching Kalshi markets: {e}")
            return []


class ArbitrageEngine:
    """Engine for detecting arbitrage opportunities"""

    def __init__(self, config: dict):
        self.config = config
        self.min_spread = config.get("min_spread", 0.03)  # 3%
        self.min_liquidity = config.get("min_liquidity", 5000)

    async def scan_for_opportunities(
        self,
        all_markets: List[MarketOdds]
    ) -> List[ArbitrageOpportunity]:
        """Scan for arbitrage opportunities across all markets"""

        # Group markets by similar events (simple keyword matching)
        event_groups = self._group_similar_events(all_markets)

        opportunities = []
        for event_title, markets in event_groups.items():
            # Find arbitrage within this group
            arbs = self._find_arbitrage_in_group(markets)
            opportunities.extend(arbs)

        logger.info(f"Found {len(opportunities)} arbitrage opportunities")
        return opportunities

    def _group_similar_events(self, markets: List[MarketOdds]) -> Dict[str, List[MarketOdds]]:
        """Group markets by similar event titles"""

        groups = {}

        for market in markets:
            # Normalize title for comparison
            normalized = self._normalize_title(market.event_title)

            # Try to find matching group
            found_match = False
            for existing_title in groups:
                if self._titles_match(normalized, existing_title):
                    groups[existing_title].append(market)
                    found_match = True
                    break

            if not found_match:
                groups[normalized] = [market]

        return groups

    def _normalize_title(self, title: str) -> str:
        """Normalize event title for comparison"""
        # Convert to lowercase, remove extra spaces
        normalized = " ".join(title.lower().split())
        # Remove common variations
        normalized = normalized.replace("wins", "win")
        normalized = normalized.replace("will", "")
        return normalized

    def _titles_match(self, title1: str, title2: str) -> bool:
        """Check if two titles refer to the same event"""

        # Simple approach: check for word overlap
        words1 = set(title1.split())
        words2 = set(title2.split())

        if not words1 or not words2:
            return False

        # Check if >60% of words match
        intersection = words1 & words2
        union = words1 | words2

        similarity = len(intersection) / len(union) if union else 0

        return similarity > 0.6

    def _find_arbitrage_in_group(
        self,
        markets: List[MarketOdds]
    ) -> List[ArbitrageOpportunity]:
        """Find arbitrage within a group of markets"""

        if len(markets) < 2:
            return []

        # Filter by minimum liquidity
        filtered = [m for m in markets if m.liquidity >= self.min_liquidity]

        if len(filtered) < 2:
            return []

        # Find min and max prices
        prices = [(m, m.yes_price) for m in filtered]
        prices.sort(key=lambda x: x[1])

        min_market, min_price = prices[0]
        max_market, max_price = prices[-1]

        # Calculate spread
        spread = max_price - min_price
        spread_pct = spread / min_price if min_price > 0 else 0

        # Check if spread exceeds threshold
        if spread_pct < self.min_spread:
            return []

        # Calculate estimated profit for $5k position
        # Profit = Position * (Spread)
        position_size = 5000
        estimated_profit = position_size * spread_pct

        # Assess risk
        risk_level = self._assess_risk(filtered)
        confidence = self._calculate_confidence(filtered)

        opportunity = ArbitrageOpportunity(
            event_title=min_market.event_title,
            outcome=min_market.outcome,
            markets=[min_market, max_market],
            spread=spread_pct,
            min_spread_price=min_price,
            max_spread_price=max_price,
            estimated_profit=estimated_profit,
            risk_level=risk_level,
            confidence=confidence,
        )

        return [opportunity]

    def _assess_risk(self, markets: List[MarketOdds]) -> RiskLevel:
        """Assess risk level for an opportunity"""

        avg_liquidity = sum(m.liquidity for m in markets) / len(markets)

        if avg_liquidity > 20000:
            return RiskLevel.LOW
        elif avg_liquidity > 10000:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.HIGH

    def _calculate_confidence(self, markets: List[MarketOdds]) -> float:
        """Calculate confidence score (0.0 to 1.0)"""

        # Higher liquidity = higher confidence
        max_liquidity = max(m.liquidity for m in markets)
        liquidity_score = min(max_liquidity / 50000, 1.0)

        # More markets = higher confidence
        count_score = min(len(markets) / 3, 1.0)

        # Combine scores
        confidence = (liquidity_score * 0.7) + (count_score * 0.3)

        return confidence


class Monitor:
    """Main monitor orchestrator"""

    def __init__(self, config: dict):
        self.config = config
        self.opportunities: List[ArbitrageOpportunity] = []

    async def scan_once(self) -> List[ArbitrageOpportunity]:
        """Perform one scan for opportunities"""

        async with aiohttp.ClientSession() as session:
            # Initialize API clients
            polymarket = PolymarketAPI(session)

            kalshi_api_key = self.config.get("kalshi", {}).get("api_key")
            kalshi = KalshiAPI(session, kalshi_api_key)

            # Fetch markets
            all_markets = []

            if self.config.get("polymarket", {}).get("enabled", True):
                polymarket_markets = await polymarket.get_markets()
                all_markets.extend(polymarket_markets)

            if self.config.get("kalshi", {}).get("enabled", False):
                kalshi_markets = await kalshi.get_markets()
                all_markets.extend(kalshi_markets)

            # Find arbitrage opportunities
            engine = ArbitrageEngine(self.config)
            opportunities = await engine.scan_for_opportunities(all_markets)

            # Store in history
            self.opportunities.extend(opportunities)

            return opportunities

    async def start_monitoring(self, interval: int = 30):
        """Start continuous monitoring"""

        logger.info(f"Starting monitoring (interval: {interval}s)")

        while True:
            try:
                opportunities = await self.scan_once()

                if opportunities:
                    logger.info(f"Found {len(opportunities)} opportunities!")

                    # Send alerts
                    await self._send_alerts(opportunities)

                else:
                    logger.info("No opportunities found in this scan")

            except Exception as e:
                logger.error(f"Error during scan: {e}")

            await asyncio.sleep(interval)

    async def _send_alerts(self, opportunities: List[ArbitrageOpportunity]):
        """Send alerts for new opportunities"""

        # Telegram alerts
        telegram_config = self.config.get("alerts", {}).get("telegram", {})
        if telegram_config.get("enabled", False):
            await self._send_telegram_alerts(opportunities, telegram_config)

        # Slack alerts
        slack_config = self.config.get("alerts", {}).get("slack", {})
        if slack_config.get("enabled", False):
            await self._send_slack_alerts(opportunities, slack_config)

    async def _send_telegram_alerts(
        self,
        opportunities: List[ArbitrageOpportunity],
        config: dict
    ):
        """Send alerts to Telegram"""

        bot_token = config.get("bot_token")
        chat_id = config.get("chat_id")

        if not bot_token or not chat_id:
            logger.warning("Telegram config incomplete, skipping alerts")
            return

        for opp in opportunities:
            message = self._format_opportunity_message(opp)

            url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
            data = {
                "chat_id": chat_id,
                "text": message,
                "parse_mode": "Markdown",
            }

            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(url, json=data) as response:
                        response.raise_for_status()
                        logger.info(f"Telegram alert sent for {opp.event_title}")
            except Exception as e:
                logger.error(f"Error sending Telegram alert: {e}")

    async def _send_slack_alerts(
        self,
        opportunities: List[ArbitrageOpportunity],
        config: dict
    ):
        """Send alerts to Slack"""

        webhook_url = config.get("webhook_url")

        if not webhook_url:
            logger.warning("Slack webhook not configured, skipping alerts")
            return

        for opp in opportunities:
            message = {
                "text": f"🚨 Arbitrage Opportunity Detected!",
                "blocks": [
                    {
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": self._format_opportunity_message(opp),
                        },
                    },
                ],
            }

            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(webhook_url, json=message) as response:
                        response.raise_for_status()
                        logger.info(f"Slack alert sent for {opp.event_title}")
            except Exception as e:
                logger.error(f"Error sending Slack alert: {e}")

    def _format_opportunity_message(self, opp: ArbitrageOpportunity) -> str:
        """Format opportunity for alert messages"""

        message = f"""✅ *ARBITRAGE OPPORTUNITY DETECTED!*

Event: {opp.event_title}

*Markets:*
"""

        for m in opp.markets:
            message += f"{m.platform.value.title()}: {m.yes_price:.4f} (${m.liquidity:,.0f} liquidity)\n"

        message += f"""
*Spread:* {opp.spread * 100:.2f}%
*Est. Profit:* ${opp.estimated_profit:,.2f} (at $5k position)
*Risk:* {opp.risk_level.value.title()}
*Confidence:* {opp.confidence:.2f}

Detected: {opp.detected_at.strftime('%Y-%m-%d %H:%M:%S')} UTC
"""

        return message
