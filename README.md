# GitHub Copilot API Proxy - Python Implementation

A Python/FastAPI implementation of a GitHub Copilot API proxy that provides OpenAI-compatible endpoints. This tool extracts GitHub Copilot credentials and exposes them through a standardized API interface.

## Features

- **OpenAI Compatibility**: Exposes GitHub Copilot as OpenAI-compatible API endpoints
- **GitHub OAuth Integration**: Uses GitHub's device flow for secure authentication
- **Automatic Token Management**: Handles token refresh and storage automatically
- **Multiple Account Types**: Supports individual, business, and enterprise GitHub Copilot plans
- **Secure Storage**: Stores tokens with proper file permissions (600)
- **CLI Interface**: Easy-to-use command-line interface

## Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd copilot-python-api
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Quick Start

Start the server (will prompt for authentication if needed):
```bash
python3 run.py start
```

Or with explicit Python path:
```bash
PYTHONPATH=/path/to/copilot-python-api python3 cli.py start
```

### Authentication Only

Authenticate with GitHub without starting the server:
```bash
python3 run.py auth
```

### Available Commands

- `start`: Start the API server
- `auth`: Run authentication flow only
- `check-usage`: Show Copilot usage statistics
- `debug`: Show diagnostic information

### Command Options

#### Start Command

```bash
python3 run.py start --help
```

Options:
- `--port, -p`: Port to listen on (default: 4141)
- `--host`: Host to bind to (default: localhost)
- `--verbose, -v`: Enable verbose logging
- `--account-type, -a`: Account type (individual, business, enterprise)
- `--github-token, -g`: Provide GitHub token directly

Example:
```bash
python3 run.py start --port 8080 --account-type business --verbose
```

## API Endpoints

Once the server is running, you can access these OpenAI-compatible endpoints:

- `GET /v1/models` - List available models
- `POST /v1/chat/completions` - Create chat completions (supports streaming)
- `POST /v1/embeddings` - Create embeddings
- `GET /usage` - Get usage statistics
- `GET /token` - Get current token info (debug)

## Authentication Flow

This implementation uses GitHub's OAuth device flow:

1. The application requests a device code from GitHub
2. User is prompted to visit GitHub and enter the device code
3. Application polls GitHub for the access token
4. GitHub token is converted to a Copilot API token
5. Tokens are automatically refreshed as needed

## Configuration

The application can be configured through:

1. **Environment variables** (prefix with `COPILOT_`):
   ```bash
   export COPILOT_PORT=8080
   export COPILOT_ACCOUNT_TYPE=business
   ```

2. **Command-line arguments**:
   ```bash
   python cli.py start --port 8080 --account-type business
   ```

3. **`.env` file**:
   ```
   COPILOT_PORT=8080
   COPILOT_ACCOUNT_TYPE=business
   ```

## Token Storage

GitHub tokens are stored in platform-specific directories:

- **Linux/Unix**: `~/.local/share/copilot-python-api/github_token`
- **macOS**: `~/Library/Application Support/copilot-python-api/github_token`
- **Windows**: `%LOCALAPPDATA%\copilot-python-api\github_token`

File permissions are set to 600 (read/write for owner only) and Copilot tokens are kept in memory only and refreshed automatically.

## Example Usage with curl

```bash
# Get available models
curl http://localhost:4141/v1/models

# Create a chat completion
curl -X POST http://localhost:4141/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [
      {"role": "user", "content": "Hello, how are you?"}
    ]
  }'

# Create embeddings
curl -X POST http://localhost:4141/v1/embeddings \
  -H "Content-Type: application/json" \
  -d '{
    "model": "text-embedding-ada-002",
    "input": "Hello world"
  }'
```

## Development

Run in development mode:
```bash
python -m uvicorn src.main:app --reload --port 4141
```

## Troubleshooting

1. **Authentication Issues**: Run `python cli.py debug` to check your setup
2. **Token Expired**: The application automatically refreshes tokens, but you can re-authenticate with `python cli.py auth`
3. **Permission Errors**: Ensure proper file permissions on the token storage directory

## Security Considerations

- Tokens are stored with restricted file permissions (600)
- GitHub tokens are only used to obtain Copilot tokens
- Copilot tokens are kept in memory and refreshed automatically
- All API requests include proper authentication headers

## License

This project is for educational and development purposes. Please review GitHub's terms of service for Copilot usage.

## Disclaimer

This is a reverse-engineered proxy and is not officially supported by GitHub. Use at your own risk and in accordance with GitHub's terms of service.