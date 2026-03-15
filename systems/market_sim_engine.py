import math
import random
import string


SECTORS = ["BioNet", "Arcology", "Signal", "Defense", "Memory", "Courier", "Retail", "VoidOps", "Civic", "Synth"]
PREFIXES = ["Neo", "Syn", "Halo", "Void", "Arc", "Cipher", "Ghost", "Astra", "Pulse", "Rune", "Vanta", "Ion"]
SUFFIXES = ["Dynamics", "Forge", "Holdings", "Works", "Systems", "Labs", "Transit", "Exchange", "Media", "Logistics"]


class MarketSimEngine:
    def __init__(self, universe_size: int = 100000, visible_count: int = 12):
        self.universe_size = max(visible_count, int(universe_size))
        self.visible_count = max(6, int(visible_count))
        self.cash = 500.0
        self.pnl = 0.0
        self.rotation_index = 0
        self._tick_counter = 0
        self.news = "Opening bell: synthetic markets humming. Rumors of black-index motion under the tape."
        self.selected_ticker = None

        self._watch_ids = list(range(self.visible_count))
        self._corp_cache = {}
        self.tickers = []
        self.prices = {}
        self.history = {}
        self.portfolio = {}
        self.company_flavor = {}
        self.meta_by_ticker = {}
        self._populate_watchlist(force=True)

    def _rng(self, seed: int):
        return random.Random(seed)

    def _make_name(self, idx: int):
        rng = self._rng(idx * 17 + 11)
        return f"{rng.choice(PREFIXES)} {rng.choice(SUFFIXES)}"

    def _make_ticker(self, idx: int):
        rng = self._rng(idx * 19 + 7)
        alphabet = string.ascii_uppercase
        return "".join(rng.choice(alphabet) for _ in range(4))

    def _make_lore(self, idx: int, sector: str):
        rng = self._rng(idx * 31 + 3)
        traits = [
            "retro-compute arbitrage",
            "emotion kernel fabrication",
            "telemetry salvage contracts",
            "daemon-resistant middleware",
            "rogue archive excavation",
            "gray-market packet shipping",
            "consumer mood optimization",
            "hive-mesh maintenance",
        ]
        return f"{self._make_name(idx)} is a {sector.lower()} corp specializing in {rng.choice(traits)}."

    def _corp_data(self, idx: int):
        idx = int(idx) % self.universe_size
        if idx in self._corp_cache:
            return self._corp_cache[idx]
        rng = self._rng(idx + 101)
        sector = rng.choice(SECTORS)
        corp = {
            "id": idx,
            "ticker": self._make_ticker(idx),
            "name": self._make_name(idx),
            "sector": sector,
            "base_price": round(rng.uniform(3.0, 220.0), 2),
            "volatility": round(rng.uniform(0.01, 0.09), 3),
            "quality": round(rng.uniform(-1.0, 1.0), 3),
            "lore": self._make_lore(idx, sector),
        }
        self._corp_cache[idx] = corp
        return corp

    def _register_corp(self, corp_id: int, force: bool = False):
        corp = self._corp_data(corp_id)
        ticker = corp["ticker"]
        self.meta_by_ticker[ticker] = corp
        self.company_flavor[ticker] = corp["lore"]
        self.portfolio.setdefault(ticker, 0)
        if ticker not in self.prices or force:
            self.prices[ticker] = round(corp["base_price"], 2)
        if ticker not in self.history or force:
            self.history[ticker] = [self.prices[ticker]] * 40
        return ticker

    def _populate_watchlist(self, force: bool = False):
        self.tickers = []
        for corp_id in self._watch_ids:
            ticker = self._register_corp(corp_id, force=force)
            self.tickers.append(ticker)
        if not self.selected_ticker or self.selected_ticker not in self.tickers:
            self.selected_ticker = self.tickers[0] if self.tickers else None

    def rotate_watchlist(self):
        self.rotation_index = (self.rotation_index + self.visible_count) % self.universe_size
        self._watch_ids = [(self.rotation_index + i) % self.universe_size for i in range(self.visible_count)]
        self._populate_watchlist(force=False)
        self.news = (
            f"Watchlist rotated. Monitoring tranche {self.rotation_index:,} "
            f"of {self.universe_size:,} corporations."
        )
        self._recalc_pnl()
        return True

    def _advance_price(self, ticker: str):
        corp = self.meta_by_ticker.get(ticker)
        if not corp:
            return
        corp_id = corp["id"]
        q = corp["quality"]
        vol = corp["volatility"]
        seasonal = math.sin((self._tick_counter + corp_id) / 22.0) * 0.0022
        anomaly = 0.006 if (self._tick_counter + corp_id) % 161 == 0 else 0.0
        drift = q * 0.0016 + seasonal + anomaly + random.uniform(-vol * 0.32, vol * 0.32)
        new_price = max(0.5, self.prices.get(ticker, corp["base_price"]) * (1.0 + drift))
        self.prices[ticker] = round(new_price, 2)
        hist = self.history.setdefault(ticker, [self.prices[ticker]] * 40)
        hist.append(self.prices[ticker])
        if len(hist) > 60:
            hist.pop(0)

    def tick(self):
        self._tick_counter += 1
        if self._tick_counter % 240 == 0:
            self.rotate_watchlist()
        if self._tick_counter % 12 != 0:
            return

        active_tickers = set(self.tickers)
        active_tickers.update(t for t, qty in self.portfolio.items() if qty > 0)
        for ticker in list(active_tickers):
            self._advance_price(ticker)

        if self.tickers:
            movers = []
            for ticker in self.tickers:
                hist = self.history.get(ticker, [])
                open_price = hist[0] if hist else self.prices.get(ticker, 0.0)
                current = self.prices.get(ticker, 0.0)
                pct = ((current / open_price) - 1.0) * 100.0 if open_price else 0.0
                movers.append((pct, ticker))
            movers.sort()
            loser = movers[0][1]
            winner = movers[-1][1]
            self.news = (
                f"Market pulse: {winner} surges while {loser} cools. "
                f"{self.visible_count} active corps from a virtual universe of {self.universe_size:,}. "
                f"Whispers say the black index is favoring quality balance sheets tonight."
            )
        self._recalc_pnl()

    def buy(self, ticker: str, qty: int = 1) -> bool:
        ticker = (ticker or "").upper()
        qty = max(1, int(qty))
        if ticker not in self.prices:
            return False
        cost = self.prices[ticker] * qty
        if self.cash < cost:
            return False
        self.cash -= cost
        self.portfolio[ticker] = self.portfolio.get(ticker, 0) + qty
        self._recalc_pnl()
        return True

    def sell(self, ticker: str, qty: int = 1) -> bool:
        ticker = (ticker or "").upper()
        qty = max(1, int(qty))
        if self.portfolio.get(ticker, 0) < qty:
            return False
        self.portfolio[ticker] -= qty
        self.cash += self.prices.get(ticker, 0.0) * qty
        if self.portfolio.get(ticker, 0) <= 0:
            self.portfolio[ticker] = 0
        self._recalc_pnl()
        return True

    def _recalc_pnl(self):
        total_value = sum(self.prices.get(t, 0.0) * qty for t, qty in self.portfolio.items() if qty > 0)
        self.pnl = round(total_value + self.cash - 500.0, 2)

    def portfolio_breakdown(self):
        holdings = []
        total = sum(self.prices.get(t, 0.0) * qty for t, qty in self.portfolio.items() if qty > 0)
        if total <= 0:
            return []
        for ticker, qty in self.portfolio.items():
            if qty <= 0:
                continue
            value = round(self.prices.get(ticker, 0.0) * qty, 2)
            corp = self.meta_by_ticker.get(ticker, {})
            holdings.append({
                "ticker": ticker,
                "name": corp.get("name", ticker),
                "sector": corp.get("sector", "Unknown"),
                "shares": qty,
                "value": value,
                "pct": round((value / total) * 100.0, 1),
            })
        holdings.sort(key=lambda x: x["value"], reverse=True)
        return holdings

    def corp_cards(self):
        cards = []
        for corp_id in self._watch_ids:
            corp = self._corp_data(corp_id)
            ticker = corp["ticker"]
            hist = self.history.get(ticker, [])
            current = self.prices.get(ticker, corp["base_price"])
            open_price = hist[0] if hist else current
            delta = round(current - open_price, 2)
            pct = round(((current / open_price) - 1.0) * 100.0, 2) if open_price else 0.0
            cards.append({
                "ticker": ticker,
                "name": corp["name"],
                "sector": corp["sector"],
                "price": round(current, 2),
                "delta": delta,
                "pct": pct,
                "volatility": corp["volatility"],
                "lore": corp["lore"],
                "held": self.portfolio.get(ticker, 0),
            })
        return cards
