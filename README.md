# League of Legends Solo Queue Stats

A Python application to retrieve and analyze League of Legends solo queue game data using the Riot Games API.

## Features

- Fetch summoner information by name
- Retrieve ranked statistics
- Get match history
- Fetch detailed match data
- Save data to JSON files for analysis

## Prerequisites

- Python 3.8 or higher
- Riot Games API Key (get one at [https://developer.riotgames.com/](https://developer.riotgames.com/))

## Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd soloqs_stats
```

### 2. Create a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example environment file and add your Riot API key:

```bash
# The .env file already exists, just edit it
# Add your API key to the RIOT_API_KEY field
```

Edit [.env](.env) and replace `your_riot_api_key_here` with your actual Riot Games API key.

Available regions:
- `euw1` - Europe West
- `na1` - North America
- `kr` - Korea
- `eun1` - Europe Nordic & East

Available platforms (for match data):
- `europe` - Europe
- `americas` - Americas
- `asia` - Asia

## Usage

Run the main application:

```bash
python main.py
```

The application will:
1. Validate your configuration
2. Prompt for a summoner name
3. Fetch summoner data and ranked statistics
4. Retrieve recent match history
5. Save all data to the `data/` directory

## Project Structure

```
soloqs_stats/
├── src/
│   ├── __init__.py          # Package initialization
│   ├── config.py            # Configuration management
│   └── riot_api.py          # Riot API client
├── data/                    # Output directory for retrieved data
├── tests/                   # Unit tests
├── main.py                  # Main application entry point
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables (not tracked in git)
├── .env.example            # Environment variables template
├── .gitignore              # Git ignore rules
└── README.md               # This file
```

## API Rate Limits

Development API keys have the following rate limits:
- 20 requests per second
- 100 requests per 2 minutes

The application includes basic rate limiting to help avoid hitting these limits.

## Data Output

Retrieved data is saved as JSON files in the `data/` directory with the format:
- `{summoner_name}_matches.json`

Each file contains:
- Summoner information
- Ranked league entries
- Detailed match data

## Development

### Running tests

```bash
pytest
```

### Code formatting

```bash
black src/
```

### Linting

```bash
flake8 src/
```

## License

MIT License

## Resources

- [Riot Games API Documentation](https://developer.riotgames.com/docs/lol)
- [API Status](https://developer.riotgames.com/api-status/)
