"""Riot API client for fetching League of Legends data"""

import time
import requests
from typing import Dict, Any, Optional, List
from collections import deque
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

    # Development API key limits
    RATE_LIMIT_PER_SECOND = 20
    RATE_LIMIT_PER_2_MINUTES = 100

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

        # Track request timestamps for rate limiting
        self.request_times_second: deque = deque()
        self.request_times_2min: deque = deque()

    def _rate_limit(self):
        """Advanced rate limiting to respect API limits"""
        current_time = time.time()

        # Clean up old timestamps
        # Remove requests older than 1 second
        while self.request_times_second and current_time - self.request_times_second[0] > 1:
            self.request_times_second.popleft()

        # Remove requests older than 2 minutes
        while self.request_times_2min and current_time - self.request_times_2min[0] > 120:
            self.request_times_2min.popleft()

        # Check if we need to wait for per-second limit
        if len(self.request_times_second) >= self.RATE_LIMIT_PER_SECOND:
            sleep_time = 1 - (current_time - self.request_times_second[0])
            if sleep_time > 0:
                print(f"Rate limit: waiting {sleep_time:.2f}s (per-second limit)")
                time.sleep(sleep_time)
                current_time = time.time()
                # Clean up again after sleeping
                while self.request_times_second and current_time - self.request_times_second[0] > 1:
                    self.request_times_second.popleft()

        # Check if we need to wait for 2-minute limit
        if len(self.request_times_2min) >= self.RATE_LIMIT_PER_2_MINUTES:
            sleep_time = 120 - (current_time - self.request_times_2min[0])
            if sleep_time > 0:
                print(f"Rate limit: waiting {sleep_time:.2f}s (2-minute limit)")
                time.sleep(sleep_time)
                current_time = time.time()
                # Clean up again after sleeping
                while self.request_times_2min and current_time - self.request_times_2min[0] > 120:
                    self.request_times_2min.popleft()

        # Record this request
        self.request_times_second.append(current_time)
        self.request_times_2min.append(current_time)

    def _make_request(self, url: str, max_retries: int = 3) -> Dict[str, Any]:
        """Make a request to the Riot API with rate limiting and retry logic"""
        for attempt in range(max_retries):
            self._rate_limit()

            try:
                response = requests.get(url, headers=self.headers)

                # Handle rate limiting (429 status code)
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", 120))
                    print(f"Rate limited by API. Waiting {retry_after} seconds...")
                    time.sleep(retry_after)
                    continue

                response.raise_for_status()
                return response.json()

            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 429:
                    # Already handled above, but just in case
                    continue
                elif attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    print(f"Request failed (attempt {attempt + 1}/{max_retries}). Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    raise

            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"Request error (attempt {attempt + 1}/{max_retries}). Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    raise

        raise Exception(f"Failed to make request after {max_retries} attempts")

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
