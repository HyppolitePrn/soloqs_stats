"""Main entry point for the League of Legends Solo Queue Stats application"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from src.config import Config
from src.riot_api import RiotAPI
from src.stats_analyzer import StatsAnalyzer


def get_season_from_match(match: dict) -> int:
    """Extract season year from match data based on game version"""
    game_version = match["info"]["gameVersion"]
    # Game version format: "14.23.123.456" where 14 is the season (2024)
    # Season 15 = 2025, Season 14 = 2024, etc.
    major_version = int(game_version.split(".")[0])

    # Riot's season numbering: Season 14 = 2024, Season 15 = 2025
    year = 2024 if major_version == 14 else 2025 if major_version == 15 else 2023
    return year


def main():
    """Main application logic"""
    try:
        # Validate configuration
        Config.validate()
        print("Configuration validated successfully!")
        print(f"Region: {Config.REGION} | Platform: {Config.PLATFORM}")
        print(f"Summoner: {Config.SUMMONER_NAME}#{Config.SUMMONER_TAG}\n")

        # Initialize Riot API client
        api = RiotAPI()

        # Get account by Riot ID
        print(f"Fetching account data for {Config.SUMMONER_NAME}#{Config.SUMMONER_TAG}...")
        account = api.get_account_by_riot_id(Config.SUMMONER_NAME, Config.SUMMONER_TAG)
        puuid = account["puuid"]
        print(f"Found account: {account['gameName']}#{account['tagLine']}")

        # Get summoner info
        summoner = api.get_summoner_by_puuid(puuid)
        print(f"Summoner Level: {summoner.get('summonerLevel', 'N/A')}")

        # Get ranked info (only if summoner ID is available)
        summoner_id = summoner.get("id")
        if summoner_id:
            league_entries = api.get_league_entries(summoner_id)
            for entry in league_entries:
                if entry["queueType"] == "RANKED_SOLO_5x5":
                    print(
                        f"Ranked Solo/Duo: {entry['tier']} {entry['rank']} - {entry['leaguePoints']} LP"
                    )
                    print(f"Record: {entry['wins']}W - {entry['losses']}L\n")
        else:
            print("Note: Could not fetch ranked information (summoner ID not available)\n")
            league_entries = []

        print(f"Fetching ALL ranked solo/duo matches...")

        # Fetch all matches in batches (420 = ranked solo/duo queue)
        all_match_ids = []
        batch_size = 100
        start_index = 0

        while True:
            print(f"Fetching matches {start_index} to {start_index + batch_size}...")
            match_ids = api.get_match_history(
                puuid,
                count=batch_size,
                start=start_index,
                queue=420,  # Ranked Solo/Duo
            )

            if not match_ids:
                break

            all_match_ids.extend(match_ids)
            start_index += batch_size

            # If we got fewer matches than requested, we've reached the end
            if len(match_ids) < batch_size:
                break

        print(f"\nFound {len(all_match_ids)} ranked solo/duo matches")

        if not all_match_ids:
            print("No matches found. Exiting.")
            return

        # Fetch match details and filter by current year
        print("\nFetching and filtering match details for current season...")
        current_year = datetime.now().year
        matches_data = []
        matches_by_year = {}

        for i, match_id in enumerate(all_match_ids, 1):
            if i % 10 == 0 or i == 1:
                print(f"Processing match {i}/{len(all_match_ids)}...")

            try:
                match_data = api.get_match_details(match_id)

                # Determine the year/season of this match
                year = get_season_from_match(match_data)

                # Track all matches by year
                if year not in matches_by_year:
                    matches_by_year[year] = []
                matches_by_year[year].append(match_data)

                # Collect matches from current year
                if year == current_year:
                    matches_data.append(match_data)

            except Exception as e:
                print(f"Error fetching match {match_id}: {e}")
                continue

        print(f"\nMatches found by year:")
        for year in sorted(matches_by_year.keys(), reverse=True):
            print(f"  {year}: {len(matches_by_year[year])} matches")

        print(f"\nAnalyzing {len(matches_data)} matches from {current_year} season...")

        if not matches_data:
            print(f"No matches found for {current_year} season. Exiting.")
            return

        # Analyze matches
        analyzer = StatsAnalyzer(puuid)
        analyzer.analyze_matches(matches_data)

        # Get top 3 most played champions
        top_champions = analyzer.get_most_played_champions(count=3)

        print(f"\nTop 3 Most Played Champions ({current_year} Season):")
        print("=" * 80)
        for i, champ in enumerate(top_champions, 1):
            print(f"\n{i}. {champ.champion_name}")
            print(f"   Games Played: {champ.games_played}")
            print(f"   Record: {champ.wins}W - {champ.losses}L")
            print(f"   Winrate: {champ.winrate:.2f}%")
            print(f"   KDA: {champ.kda:.2f} ({champ.avg_kills:.1f}/{champ.avg_deaths:.1f}/{champ.avg_assists:.1f})")
            print(f"   CS/min: {champ.cs_per_min:.1f}")

        # Export to Excel with matchup details
        output_file = Config.DATA_DIR / f"{Config.SUMMONER_NAME}_top_champions_{current_year}.xlsx"
        analyzer.export_to_excel_with_matchups(output_file, top_champions, Config.SUMMONER_NAME, current_year)

        # Save raw match data to JSON
        json_file = Config.DATA_DIR / f"{Config.SUMMONER_NAME}_matches_{current_year}.json"
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "account": account,
                    "summoner": summoner,
                    "league_entries": league_entries,
                    "matches": matches_data,
                    "season_year": current_year,
                    "total_matches": len(matches_data),
                },
                f,
                indent=2,
            )

        print(f"\nRaw match data saved to: {json_file}")
        print(f"\n{'='*80}")
        print(f"Analysis complete! Multi-sheet Excel file created with matchup details.")
        print(f"Each champion has its own sheet showing stats vs every opponent.")
        print(f"{'='*80}")

    except ValueError as e:
        print(f"Configuration error: {e}")
        print("\nPlease make sure to:")
        print("1. Add your Riot API key to the .env file")
        print("2. Add your summoner name and tag to the .env file")
        print("3. Get your API key from: https://developer.riotgames.com/")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
