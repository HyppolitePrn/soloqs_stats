"""Main entry point for the League of Legends Solo Queue Stats application"""

import json
from pathlib import Path
from src.config import Config
from src.riot_api import RiotAPI


def main():
    """Main application logic"""
    try:
        # Validate configuration
        Config.validate()
        print("Configuration validated successfully!")

        # Initialize Riot API client
        api = RiotAPI()
        print(f"Connected to Riot API - Region: {Config.REGION}")

        # Example: Fetch summoner data
        summoner_name = input("Enter summoner name: ").strip()

        if summoner_name:
            print(f"\nFetching data for summoner: {summoner_name}")

            # Get summoner info
            summoner = api.get_summoner_by_name(summoner_name)
            print(f"Summoner Level: {summoner['summonerLevel']}")
            print(f"PUUID: {summoner['puuid']}")

            # Get ranked info
            league_entries = api.get_league_entries(summoner["id"])
            for entry in league_entries:
                if entry["queueType"] == "RANKED_SOLO_5x5":
                    print(
                        f"\nRanked Solo/Duo: {entry['tier']} {entry['rank']} - {entry['leaguePoints']} LP"
                    )
                    print(f"Wins: {entry['wins']} | Losses: {entry['losses']}")

            # Get match history
            print(f"\nFetching recent matches...")
            match_ids = api.get_match_history(summoner["puuid"], count=5)
            print(f"Found {len(match_ids)} recent matches")

            # Fetch and save match details
            matches_data = []
            for i, match_id in enumerate(match_ids, 1):
                print(f"Fetching match {i}/{len(match_ids)}: {match_id}")
                match_data = api.get_match_details(match_id)
                matches_data.append(match_data)

            # Save data to file
            output_file = Config.DATA_DIR / f"{summoner_name}_matches.json"
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "summoner": summoner,
                        "league_entries": league_entries,
                        "matches": matches_data,
                    },
                    f,
                    indent=2,
                )

            print(f"\nData saved to: {output_file}")

    except ValueError as e:
        print(f"Configuration error: {e}")
        print("\nPlease make sure to:")
        print("1. Copy .env.example to .env")
        print("2. Add your Riot API key to the .env file")
        print("3. Get your API key from: https://developer.riotgames.com/")

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
