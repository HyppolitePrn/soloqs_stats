"""Statistics analyzer for League of Legends match data"""

from typing import Dict, List, Any
from collections import defaultdict
import csv
from pathlib import Path


class ChampionStats:
    """Statistics for a specific champion"""

    def __init__(self, champion_name: str, champion_id: int):
        self.champion_name = champion_name
        self.champion_id = champion_id
        self.games_played = 0
        self.wins = 0
        self.losses = 0
        self.total_kills = 0
        self.total_deaths = 0
        self.total_assists = 0
        self.total_cs = 0
        self.total_game_duration = 0  # in seconds

    def add_game(self, participant_data: Dict[str, Any], game_duration: int):
        """Add a game to the champion statistics"""
        self.games_played += 1

        if participant_data["win"]:
            self.wins += 1
        else:
            self.losses += 1

        self.total_kills += participant_data["kills"]
        self.total_deaths += participant_data["deaths"]
        self.total_assists += participant_data["assists"]
        self.total_cs += (
            participant_data["totalMinionsKilled"]
            + participant_data["neutralMinionsKilled"]
        )
        self.total_game_duration += game_duration

    @property
    def winrate(self) -> float:
        """Calculate winrate percentage"""
        if self.games_played == 0:
            return 0.0
        return (self.wins / self.games_played) * 100

    @property
    def avg_kills(self) -> float:
        """Average kills per game"""
        if self.games_played == 0:
            return 0.0
        return self.total_kills / self.games_played

    @property
    def avg_deaths(self) -> float:
        """Average deaths per game"""
        if self.games_played == 0:
            return 0.0
        return self.total_deaths / self.games_played

    @property
    def avg_assists(self) -> float:
        """Average assists per game"""
        if self.games_played == 0:
            return 0.0
        return self.total_assists / self.games_played

    @property
    def kda(self) -> float:
        """Calculate KDA ratio"""
        if self.total_deaths == 0:
            return float(self.total_kills + self.total_assists)
        return (self.total_kills + self.total_assists) / self.total_deaths

    @property
    def cs_per_min(self) -> float:
        """Calculate CS per minute"""
        if self.total_game_duration == 0:
            return 0.0
        total_minutes = self.total_game_duration / 60
        return self.total_cs / total_minutes

    def to_dict(self) -> Dict[str, Any]:
        """Convert stats to dictionary format"""
        return {
            "champion_name": self.champion_name,
            "games_played": self.games_played,
            "wins": self.wins,
            "losses": self.losses,
            "winrate": round(self.winrate, 2),
            "avg_kills": round(self.avg_kills, 2),
            "avg_deaths": round(self.avg_deaths, 2),
            "avg_assists": round(self.avg_assists, 2),
            "kda": round(self.kda, 2),
            "cs_per_min": round(self.cs_per_min, 2),
        }


class StatsAnalyzer:
    """Analyze match data and calculate statistics"""

    def __init__(self, puuid: str):
        self.puuid = puuid
        self.champion_stats: Dict[int, ChampionStats] = {}

    def analyze_matches(self, matches: List[Dict[str, Any]]):
        """Analyze a list of matches and collect champion statistics"""
        for match in matches:
            self._analyze_match(match)

    def _analyze_match(self, match: Dict[str, Any]):
        """Analyze a single match"""
        info = match["info"]
        game_duration = info["gameDuration"]

        # Find the participant data for our player
        participant = None
        for p in info["participants"]:
            if p["puuid"] == self.puuid:
                participant = p
                break

        if not participant:
            return

        champion_id = participant["championId"]
        champion_name = participant["championName"]

        # Initialize champion stats if not exists
        if champion_id not in self.champion_stats:
            self.champion_stats[champion_id] = ChampionStats(champion_name, champion_id)

        # Add game data
        self.champion_stats[champion_id].add_game(participant, game_duration)

    def get_most_played_champions(self, count: int = 3) -> List[ChampionStats]:
        """Get the top N most played champions"""
        sorted_champions = sorted(
            self.champion_stats.values(), key=lambda x: x.games_played, reverse=True
        )
        return sorted_champions[:count]

    def export_to_csv(self, filepath: Path, champions: List[ChampionStats]):
        """Export champion statistics to CSV file"""
        if not champions:
            print("No champion data to export")
            return

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            fieldnames = [
                "champion_name",
                "games_played",
                "wins",
                "losses",
                "winrate",
                "avg_kills",
                "avg_deaths",
                "avg_assists",
                "kda",
                "cs_per_min",
            ]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for champion in champions:
                writer.writerow(champion.to_dict())

        print(f"Stats exported to: {filepath}")
