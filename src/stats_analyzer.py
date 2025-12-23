"""Statistics analyzer for League of Legends match data"""

from typing import Dict, List, Any
from collections import defaultdict
import csv
from pathlib import Path
from datetime import datetime

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


class MatchupStats:
    """Statistics for a specific champion matchup"""

    def __init__(self, opponent_champion: str):
        self.opponent_champion = opponent_champion
        self.games_played = 0
        self.wins = 0
        self.losses = 0
        self.total_kills = 0
        self.total_deaths = 0
        self.total_assists = 0
        self.total_cs = 0
        self.total_game_duration = 0

    def add_game(self, participant_data: Dict[str, Any], game_duration: int):
        """Add a game to the matchup statistics"""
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
        if self.games_played == 0:
            return 0.0
        return (self.wins / self.games_played) * 100

    @property
    def kda(self) -> float:
        if self.total_deaths == 0:
            return float(self.total_kills + self.total_assists)
        return (self.total_kills + self.total_assists) / self.total_deaths

    @property
    def cs_per_min(self) -> float:
        if self.total_game_duration == 0:
            return 0.0
        total_minutes = self.total_game_duration / 60
        return self.total_cs / total_minutes

    @property
    def avg_kills(self) -> float:
        if self.games_played == 0:
            return 0.0
        return self.total_kills / self.games_played

    @property
    def avg_deaths(self) -> float:
        if self.games_played == 0:
            return 0.0
        return self.total_deaths / self.games_played

    @property
    def avg_assists(self) -> float:
        if self.games_played == 0:
            return 0.0
        return self.total_assists / self.games_played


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
        self.matchups: Dict[str, MatchupStats] = {}  # Track matchup statistics

    def add_game(
        self,
        participant_data: Dict[str, Any],
        game_duration: int,
        opponent_champion: str = None,
    ):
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

        # Track matchup statistics
        if opponent_champion:
            if opponent_champion not in self.matchups:
                self.matchups[opponent_champion] = MatchupStats(opponent_champion)
            self.matchups[opponent_champion].add_game(participant_data, game_duration)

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
        player_team = participant["teamId"]
        player_position = participant.get("teamPosition") or participant.get("individualPosition")

        # Find opponent in the same lane
        opponent_champion = None
        for p in info["participants"]:
            if p["teamId"] != player_team:
                enemy_position = p.get("teamPosition") or p.get("individualPosition")
                if enemy_position == player_position:
                    opponent_champion = p["championName"]
                    break

        # Initialize champion stats if not exists
        if champion_id not in self.champion_stats:
            self.champion_stats[champion_id] = ChampionStats(champion_name, champion_id)

        # Add game data with matchup tracking
        self.champion_stats[champion_id].add_game(participant, game_duration, opponent_champion)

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

    def export_to_excel(
        self,
        filepath: Path,
        champions: List[ChampionStats],
        summoner_name: str,
        season_year: int,
    ):
        """Export champion statistics to beautifully formatted Excel file"""
        if not OPENPYXL_AVAILABLE:
            print("openpyxl not available. Falling back to CSV export.")
            csv_path = filepath.with_suffix(".csv")
            return self.export_to_csv(csv_path, champions)

        if not champions:
            print("No champion data to export")
            return

        # Create workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Top Champions"

        # Define colors
        header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        alt_row_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
        white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

        # Define fonts
        header_font = Font(name="Arial", size=12, bold=True, color="FFFFFF")
        title_font = Font(name="Arial", size=16, bold=True, color="1F4E78")
        data_font = Font(name="Arial", size=11)

        # Define borders
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        # Add title
        ws.merge_cells("A1:J1")
        title_cell = ws["A1"]
        title_cell.value = f"{summoner_name} - Top Champions ({season_year} Season)"
        title_cell.font = title_font
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 30

        # Add generation date
        ws.merge_cells("A2:J2")
        date_cell = ws["A2"]
        date_cell.value = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        date_cell.font = Font(name="Arial", size=10, italic=True)
        date_cell.alignment = Alignment(horizontal="center")
        ws.row_dimensions[2].height = 20

        # Headers
        headers = [
            "Champion",
            "Games Played",
            "Wins",
            "Losses",
            "Winrate %",
            "Avg Kills",
            "Avg Deaths",
            "Avg Assists",
            "KDA Ratio",
            "CS/min",
        ]

        header_row = 4
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col_num)
            cell.value = header
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = thin_border

        ws.row_dimensions[header_row].height = 25

        # Data rows
        for row_num, champion in enumerate(champions, start=header_row + 1):
            stats = champion.to_dict()

            # Determine row color (alternating)
            row_fill = alt_row_fill if (row_num - header_row) % 2 == 0 else white_fill

            # Champion name
            cell = ws.cell(row=row_num, column=1, value=stats["champion_name"])
            cell.font = Font(name="Arial", size=11, bold=True)
            cell.fill = row_fill
            cell.border = thin_border

            # Games played
            cell = ws.cell(row=row_num, column=2, value=stats["games_played"])
            cell.font = data_font
            cell.fill = row_fill
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border

            # Wins
            cell = ws.cell(row=row_num, column=3, value=stats["wins"])
            cell.font = data_font
            cell.fill = row_fill
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border

            # Losses
            cell = ws.cell(row=row_num, column=4, value=stats["losses"])
            cell.font = data_font
            cell.fill = row_fill
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border

            # Winrate with color coding
            winrate = stats["winrate"]
            cell = ws.cell(row=row_num, column=5, value=f"{winrate}%")
            cell.font = data_font
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border

            # Color code winrate: green > 55%, yellow 45-55%, red < 45%
            if winrate >= 55:
                cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            elif winrate >= 45:
                cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
            else:
                cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

            # Avg Kills
            cell = ws.cell(row=row_num, column=6, value=stats["avg_kills"])
            cell.font = data_font
            cell.fill = row_fill
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border
            cell.number_format = "0.00"

            # Avg Deaths
            cell = ws.cell(row=row_num, column=7, value=stats["avg_deaths"])
            cell.font = data_font
            cell.fill = row_fill
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border
            cell.number_format = "0.00"

            # Avg Assists
            cell = ws.cell(row=row_num, column=8, value=stats["avg_assists"])
            cell.font = data_font
            cell.fill = row_fill
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border
            cell.number_format = "0.00"

            # KDA with color coding
            kda = stats["kda"]
            cell = ws.cell(row=row_num, column=9, value=kda)
            cell.font = data_font
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border
            cell.number_format = "0.00"

            # Color code KDA: green >= 3.0, yellow 2.0-3.0, red < 2.0
            if kda >= 3.0:
                cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            elif kda >= 2.0:
                cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
            else:
                cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

            # CS/min
            cell = ws.cell(row=row_num, column=10, value=stats["cs_per_min"])
            cell.font = data_font
            cell.fill = row_fill
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border
            cell.number_format = "0.0"

        # Adjust column widths
        column_widths = {
            "A": 20,  # Champion
            "B": 15,  # Games Played
            "C": 12,  # Wins
            "D": 12,  # Losses
            "E": 14,  # Winrate %
            "F": 12,  # Avg Kills
            "G": 13,  # Avg Deaths
            "H": 13,  # Avg Assists
            "I": 13,  # KDA Ratio
            "J": 12,  # CS/min
        }

        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width

        # Save workbook
        wb.save(filepath)
        print(f"Formatted Excel stats exported to: {filepath}")

    def export_to_excel_with_matchups(
        self,
        filepath: Path,
        champions: List[ChampionStats],
        summoner_name: str,
        season_year: int,
    ):
        """Export champion statistics with detailed matchup data to multi-sheet Excel file"""
        if not OPENPYXL_AVAILABLE:
            print("openpyxl not available. Falling back to CSV export.")
            csv_path = filepath.with_suffix(".csv")
            return self.export_to_csv(csv_path, champions)

        if not champions:
            print("No champion data to export")
            return

        # Create workbook
        wb = Workbook()
        wb.remove(wb.active)  # Remove default sheet

        # Define styling constants
        header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        alt_row_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
        white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
        header_font = Font(name="Arial", size=12, bold=True, color="FFFFFF")
        title_font = Font(name="Arial", size=16, bold=True, color="1F4E78")
        subtitle_font = Font(name="Arial", size=12, bold=True, color="1F4E78")
        data_font = Font(name="Arial", size=11)
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        # Create a sheet for each champion
        for champ_idx, champion in enumerate(champions):
            # Create sheet with safe name (Excel sheet names have limitations)
            sheet_name = champion.champion_name[:31]  # Excel max is 31 chars
            ws = wb.create_sheet(title=sheet_name)

            # Add title
            ws.merge_cells("A1:J1")
            title_cell = ws["A1"]
            title_cell.value = f"{champion.champion_name} - Matchup Analysis ({season_year})"
            title_cell.font = title_font
            title_cell.alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[1].height = 30

            # Add overall stats summary
            ws.merge_cells("A2:J2")
            summary_cell = ws["A2"]
            summary_cell.value = f"Overall: {champion.games_played} Games | {champion.wins}W-{champion.losses}L | {champion.winrate:.1f}% WR | {champion.kda:.2f} KDA"
            summary_cell.font = subtitle_font
            summary_cell.alignment = Alignment(horizontal="center")
            ws.row_dimensions[2].height = 25

            # Headers
            headers = [
                "Opponent",
                "Games",
                "Wins",
                "Losses",
                "Winrate %",
                "Avg Kills",
                "Avg Deaths",
                "Avg Assists",
                "KDA",
                "CS/min",
            ]

            header_row = 4
            for col_num, header in enumerate(headers, 1):
                cell = ws.cell(row=header_row, column=col_num)
                cell.value = header
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = thin_border

            ws.row_dimensions[header_row].height = 25

            # Get matchups sorted by games played
            matchups = sorted(
                champion.matchups.values(),
                key=lambda x: x.games_played,
                reverse=True
            )

            # Data rows for each matchup
            for row_num, matchup in enumerate(matchups, start=header_row + 1):
                row_fill = alt_row_fill if (row_num - header_row) % 2 == 0 else white_fill

                # Opponent name
                cell = ws.cell(row=row_num, column=1, value=f"vs {matchup.opponent_champion}")
                cell.font = Font(name="Arial", size=11, bold=True)
                cell.fill = row_fill
                cell.border = thin_border

                # Games
                cell = ws.cell(row=row_num, column=2, value=matchup.games_played)
                cell.font = data_font
                cell.fill = row_fill
                cell.alignment = Alignment(horizontal="center")
                cell.border = thin_border

                # Wins
                cell = ws.cell(row=row_num, column=3, value=matchup.wins)
                cell.font = data_font
                cell.fill = row_fill
                cell.alignment = Alignment(horizontal="center")
                cell.border = thin_border

                # Losses
                cell = ws.cell(row=row_num, column=4, value=matchup.losses)
                cell.font = data_font
                cell.fill = row_fill
                cell.alignment = Alignment(horizontal="center")
                cell.border = thin_border

                # Winrate with color coding
                winrate = matchup.winrate
                cell = ws.cell(row=row_num, column=5, value=f"{winrate:.1f}%")
                cell.font = data_font
                cell.alignment = Alignment(horizontal="center")
                cell.border = thin_border

                if winrate >= 55:
                    cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                elif winrate >= 45:
                    cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
                else:
                    cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

                # Avg Kills
                cell = ws.cell(row=row_num, column=6, value=matchup.avg_kills)
                cell.font = data_font
                cell.fill = row_fill
                cell.alignment = Alignment(horizontal="center")
                cell.border = thin_border
                cell.number_format = "0.0"

                # Avg Deaths
                cell = ws.cell(row=row_num, column=7, value=matchup.avg_deaths)
                cell.font = data_font
                cell.fill = row_fill
                cell.alignment = Alignment(horizontal="center")
                cell.border = thin_border
                cell.number_format = "0.0"

                # Avg Assists
                cell = ws.cell(row=row_num, column=8, value=matchup.avg_assists)
                cell.font = data_font
                cell.fill = row_fill
                cell.alignment = Alignment(horizontal="center")
                cell.border = thin_border
                cell.number_format = "0.0"

                # KDA with color coding
                kda = matchup.kda
                cell = ws.cell(row=row_num, column=9, value=kda)
                cell.font = data_font
                cell.alignment = Alignment(horizontal="center")
                cell.border = thin_border
                cell.number_format = "0.00"

                if kda >= 3.0:
                    cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                elif kda >= 2.0:
                    cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
                else:
                    cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

                # CS/min
                cell = ws.cell(row=row_num, column=10, value=matchup.cs_per_min)
                cell.font = data_font
                cell.fill = row_fill
                cell.alignment = Alignment(horizontal="center")
                cell.border = thin_border
                cell.number_format = "0.0"

            # Adjust column widths
            column_widths = {
                "A": 20,  # Opponent
                "B": 12,  # Games
                "C": 10,  # Wins
                "D": 10,  # Losses
                "E": 13,  # Winrate %
                "F": 12,  # Avg Kills
                "G": 13,  # Avg Deaths
                "H": 13,  # Avg Assists
                "I": 10,  # KDA
                "J": 12,  # CS/min
            }

            for col, width in column_widths.items():
                ws.column_dimensions[col].width = width

        # Save workbook
        wb.save(filepath)
        print(f"Multi-sheet matchup stats exported to: {filepath}")
