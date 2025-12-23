"""Riot API client for fetching League of Legends data"""

import time
import requests
from typing import Dict, Any, Optional
from .config import Config


class RiotAPI:
    """Client for interacting with the Riot Games API"""

    BASE_URLS = {
        "euw1": "https://euw1.api.riotgames.com",
        "na1": "https://na1.api.riotgames.com",
        "kr": "https://kr.api.riotgames.com",
        "eun1": "https://eun1.api.riotgames.com",
    }

    REGIONAL_URLS = {
        "europe": "https://europe.api.riotgames.com",
        "americas": "https://americas.api.riotgames.com",
        "asia": "https://asia.api.riotgames.com",
    }

    def __init__(self, api_key: Optional[str] = None, region: Optional[str] = None):
        """Initialize the Riot API client"""
        self.api_key = api_key or Config.RIOT_API_KEY
        self.region = region or Config.REGION
        self.platform = Config.PLATFORM
        self.base_url = self.BASE_URLS.get(self.region)
        self.regional_url = self.REGIONAL_URLS.get(self.platform)

        if not self.api_key:
            raise ValueError("API key is required")

        self.headers = {"X-Riot-Token": self.api_key}
        self.last_request_time = 0
        self.request_count = 0

    def _rate_limit(self):
        """Simple rate limiting to avoid API throttling"""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time

        # Simple rate limiting: wait at least 0.05 seconds between requests
        if time_since_last_request < 0.05:
            time.sleep(0.05 - time_since_last_request)

        self.last_request_time = time.time()

    def _make_request(self, url: str) -> Dict[str, Any]:
        """Make a request to the Riot API with rate limiting"""
        self._rate_limit()

        response = requests.get(url, headers=self.headers)
        response.raise_for_status()

        return response.json()

    def get_account_by_riot_id(self, game_name: str, tag_line: str) -> Dict[str, Any]:
        """Get account information by Riot ID (game name + tag)"""
        url = f"{self.regional_url}/riot/account/v1/accounts/by-riot-id/{game_name}/{tag_line}"
        return self._make_request(url)

    def get_summoner_by_name(self, summoner_name: str) -> Dict[str, Any]:
        """Get summoner information by summoner name"""
        url = f"{self.base_url}/lol/summoner/v4/summoners/by-name/{summoner_name}"
        return self._make_request(url)

    def get_summoner_by_puuid(self, puuid: str) -> Dict[str, Any]:
        """Get summoner information by PUUID"""
        url = f"{self.base_url}/lol/summoner/v4/summoners/by-puuid/{puuid}"
        return self._make_request(url)

    def get_match_history(
        self,
        puuid: str,
        count: int = 20,
        start: int = 0,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        queue: Optional[int] = None,
    ) -> list[str]:
        """Get match history for a summoner by PUUID

        Args:
            puuid: Player UUID
            count: Number of matches to retrieve (max 100)
            start: Start index
            start_time: Epoch timestamp in seconds
            end_time: Epoch timestamp in seconds
            queue: Queue ID (420 for ranked solo/duo)
        """
        url = f"{self.regional_url}/lol/match/v5/matches/by-puuid/{puuid}/ids?count={count}&start={start}"

        if start_time:
            url += f"&startTime={start_time}"
        if end_time:
            url += f"&endTime={end_time}"
        if queue:
            url += f"&queue={queue}"

        return self._make_request(url)

    def get_match_details(self, match_id: str) -> Dict[str, Any]:
        """Get detailed information about a specific match"""
        url = f"{self.regional_url}/lol/match/v5/matches/{match_id}"
        return self._make_request(url)

    def get_league_entries(self, summoner_id: str) -> list[Dict[str, Any]]:
        """Get ranked league entries for a summoner"""
        url = f"{self.base_url}/lol/league/v4/entries/by-summoner/{summoner_id}"
        return self._make_request(url)
