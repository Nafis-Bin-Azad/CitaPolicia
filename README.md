# Madrid Appointment Finder - Clean Architecture v2.0

A robust, maintainable appointment finder with parallel AI analysis following SOLID principles and clean architecture patterns.

## Features

- **Clean Architecture**: Organized into layers with clear separation of concerns
- **SOLID Principles**: Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion
- **Parallel AI Analysis**: AI continuously analyzes pages in background thread while manual selectors run
- **Thread-Safe**: AI worker runs in separate thread with thread-safe cache
- **Highly Testable**: Each component can be unit tested independently
- **Extensible**: Easy to add new strategies without modifying existing code

## Architecture

```
src/appointment_finder/
├── config/          # Configuration and settings
├── core/            # Core business logic (Browser, Orchestrator)
├── strategies/      # Strategy pattern implementations
├── ai/              # AI components (Client, Analyzer, Worker, Cache)
├── actions/         # Page interaction actions
├── models/          # Data models
├── services/        # Services (Logger, Snapshot, Blocking)
└── utils/           # Utilities (Delays, Lock Manager)
```

## Installation

### Prerequisites

- Python 3.10 or higher
- Microsoft Edge browser
- Ollama with Mistral model (optional, for AI features)

### Setup

1. Install package in development mode:

```powershell
cd c:\Users\nafis\Documents\Software\CitaPrevia\CitaUpdated
pip install -e .
```

2. Install Playwright browsers:

```powershell
python -m playwright install chromium
```

3. (Optional) Install Ollama for AI features:

```powershell
# Install Ollama from https://ollama.ai
ollama pull mistral
```

## Usage

### Command Line

```powershell
# Run from anywhere after installation
appointment-finder

# Or run module directly
python -m appointment_finder
```

### Environment Variables

Configure via environment variables:

```powershell
$env:CITA_NIE = "Z4054569L"
$env:CITA_NAME = "JANNATUL NAEEM"
$env:CITA_COUNTRY = "BANGLADESH"
$env:CITA_BIRTH_YEAR = "2000"
$env:CITA_PHONE = "624033960"
$env:CITA_EMAIL = "nafis123456789@gmail.com"

# Optional configurations
$env:CITA_CHECK_INTERVAL = "30"  # seconds between checks
$env:CITA_HEADLESS = "false"     # run in headless mode
$env:OLLAMA_URL = "http://localhost:11434"
$env:OLLAMA_MODEL = "mistral"
```

## How It Works

### Parallel AI Processing

The system uses a **background AI worker thread** that continuously analyzes HTML while manual selectors run:

1. **Main Thread**: Executes manual selectors (fast, predictable)
2. **AI Worker Thread**: Analyzes HTML in parallel (slower, adaptive)
3. **AI Cache**: Stores AI suggestions with TTL
4. **Fallback**: If manual fails, use cached AI suggestion

```
Main Flow:
┌─────────────────┐
│  Manual Selector │ ──(success)──> Continue
└────────┬────────┘
         │
      (fails)
         │
         ├──> Check AI Cache
         │
         └──> Use AI Suggestion if available
```

### Clean Architecture Benefits

- **Testable**: Each component has clear dependencies
- **Maintainable**: Easy to find and fix bugs
- **Extensible**: Add new strategies without modifying core
- **Professional**: Follows industry best practices

## Project Structure

```
CitaUpdated/
├── src/appointment_finder/     # Main package
│   ├── __init__.py
│   ├── __main__.py              # Entry point
│   ├── config/                  # Configuration
│   ├── core/                    # Core logic
│   ├── strategies/              # Strategy implementations
│   ├── ai/                      # AI components
│   ├── actions/                 # Page actions
│   ├── models/                  # Data models
│   ├── services/                # Services
│   └── utils/                   # Utilities
├── tests/                       # Test suite
├── logs/                        # Runtime logs
├── snapshots/                   # Screenshots/HTML
├── pyproject.toml               # Project configuration
├── README.md                    # This file
└── .gitignore                   # Git ignore rules
```

## Development

### Run Tests

```powershell
pytest tests/
```

### Code Formatting

```powershell
black src/
ruff check src/
```

### Adding a New Strategy

1. Create new strategy class inheriting from `BookingStrategy`
2. Implement abstract methods
3. Register in `__main__.py`

Example:

```python
from strategies.base import BookingStrategy

class CustomStrategy(BookingStrategy):
    async def navigate_to_appointments(self, page) -> bool:
        # Your implementation
        pass
```

## Troubleshooting

### AI Not Working

1. Check Ollama is running: `http://localhost:11434`
2. Verify Mistral model: `ollama list`
3. Check logs for AI worker status

### Browser Connection Failed

1. Ensure Microsoft Edge is installed
2. Close any running Edge instances
3. Check port 9222 is not in use

### Import Errors

1. Reinstall in dev mode: `pip install -e .`
2. Verify Python version: `python --version` (should be 3.10+)

## License

MIT License - See LICENSE file for details

## Support

For issues and questions, please check the logs in `logs/` directory and review the HTML snapshots in `snapshots/` directory.
