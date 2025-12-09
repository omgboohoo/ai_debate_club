# AI Debate Club

**Version:** 0.1.0

A web application that facilitates multi-participant AI debates on any topic. Multiple AI personalities take turns presenting arguments, creating an engaging debate experience with real-time streaming responses.

## Features

- **Multi-Participant Debates**: Configure multiple AI personalities to debate any topic
- **AI-Generated Experts**: Generate expert personalities based on themes (e.g., "famous scientists", "comic book villains")
- **Real-Time Streaming**: Watch debates unfold in real-time with Server-Sent Events (SSE)
- **Customizable Rounds**: Control the number of debate rounds
- **Wikipedia Avatars**: Automatic avatar fetching for named experts from Wikipedia
- **Modern Web UI**: Clean, responsive interface built with Bootstrap 5
- **Session Management**: Ephemeral in-memory session storage for debate sessions

## Requirements

- Python 3.8+
- Ollama running locally (or accessible via `OLLAMA_API_URL`)
- A compatible Ollama model (default: `hf.co/bartowski/L3-8B-Stheno-v3.2-GGUF:Q4_K_M`)

## Installation

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Ensure Ollama is running:
```bash
# Install Ollama from https://ollama.ai if not already installed
ollama serve
```

4. Pull the required model (if not already available):
```bash
ollama pull hf.co/bartowski/L3-8B-Stheno-v3.2-GGUF:Q4_K_M
```

## Configuration

The application can be configured via environment variables:

- `OLLAMA_API_URL`: Ollama API endpoint (default: `http://localhost:11434/api/generate`)
- `MODEL_NAME`: Ollama model to use (default: `hf.co/bartowski/L3-8B-Stheno-v3.2-GGUF:Q4_K_M`)
- `PORT`: Server port (default: `5000`)

Example:
```bash
export OLLAMA_API_URL="http://localhost:11434/api/generate"
export MODEL_NAME="llama2"
export PORT=8080
python app.py
```

## Usage

### Web Application

1. Start the Flask server:
```bash
python app.py
```

2. Open your browser to `http://localhost:5000`

3. Configure your debate:
   - Enter a debate topic
   - Set the number of rounds
   - Optionally generate experts based on a theme, or manually add/edit experts
   - Click "Start Debate" to begin

4. Watch the debate unfold in real-time in the Live Debate panel

### Command-Line Interface

A CLI version is also available:

```bash
python debate_club.py
```

The CLI will prompt you to:
- Customize experts (optionally generate from a theme)
- Enter a debate topic
- Set the number of rounds
- Watch the debate stream to your terminal

## Default Personalities

The application comes with 5 default AI personalities:

1. **The Skeptic**: Questions assumptions and demands evidence
2. **The Optimist**: Focuses on positive aspects and potential benefits
3. **The Pragmatist**: Emphasizes practical solutions and real-world applications
4. **The Idealist**: Champions ethical and moral dimensions
5. **The Historian**: Provides historical context and draws parallels from the past

## API Endpoints

### `GET /`
Renders the main debate interface.

### `POST /generate_personalities`
Generates 5 expert personalities based on a theme.

**Request Body:**
```json
{
  "theme": "famous scientists"
}
```

**Response:**
```json
{
  "personalities": [
    {
      "name": "Albert Einstein",
      "personality": "You are Albert Einstein. You approach topics with deep thought experiments..."
    },
    ...
  ]
}
```

### `POST /start`
Creates a new debate session.

**Request Body:**
```json
{
  "topic": "Should AI be regulated?",
  "num_rounds": 2,
  "personalities": [
    {
      "name": "The Skeptic",
      "personality": "You are a skeptical AI..."
    }
  ]
}
```

**Response:**
```json
{
  "session_id": "abc123..."
}
```

### `GET /stream/<session_id>`
Streams debate events via Server-Sent Events (SSE).

**Event Types:**
- `status`: Status updates
- `ai_start`: An AI is starting to speak
- `ai_chunk`: A chunk of AI response text
- `ai_end`: An AI has finished speaking
- `decision_chunk`: A chunk of the final decision/summary
- `end`: Debate has concluded
- `error`: An error occurred

### `GET /avatar?name=<person_name>`
Fetches an avatar image for a person by name. Attempts to fetch from Wikipedia, caches locally, and falls back to a placeholder if not found.

## Project Structure

```
debate club/
├── app.py                 # Main Flask web application
├── debate_club.py         # CLI version
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── PRD.md                # Product Requirements Document
├── templates/
│   └── index.html        # Main web interface
├── static/
│   ├── styles.css        # Custom styles
│   ├── avatar_placeholder.svg  # Default avatar
│   └── avatar_cache/     # Cached avatar images
└── .gitignore           # Git ignore rules (if present)
```

## How It Works

1. **Session Creation**: When a debate starts, a unique session ID is generated and stored in memory
2. **Debate Execution**: Each round, each personality takes a turn:
   - The AI receives its personality prompt and the conversation history
   - Responses are streamed in real-time via SSE
   - Each response is added to the conversation history
3. **Decision Making**: After all rounds, a "Decision Maker" AI provides a summary/answer
4. **Avatar Fetching**: When experts are named individuals, the app attempts to fetch their Wikipedia images, caches them locally, and processes them (square crop, resize to 128x128)

## Limitations

- Sessions are stored in-memory and will be lost on server restart
- No persistent storage of debate history
- Requires an active Ollama instance
- Avatar fetching depends on Wikipedia API availability
- Model responses are limited to single sentences (by design)

## Troubleshooting

**Ollama connection errors:**
- Ensure Ollama is running: `ollama serve`
- Check that `OLLAMA_API_URL` matches your Ollama instance
- Verify the model is available: `ollama list`

**Avatar not loading:**
- Check internet connection (Wikipedia API access required)
- Verify the person's name matches Wikipedia article title
- Check `static/avatar_cache/` directory permissions

**Debate not starting:**
- Ensure at least one expert is configured with both name and personality
- Verify the topic field is not empty
- Check browser console for JavaScript errors

## Development

The application uses:
- **Flask**: Web framework
- **Bootstrap 5**: UI framework
- **Pillow (PIL)**: Image processing for avatars
- **Requests**: HTTP client for Ollama and Wikipedia APIs

## License

[Add your license here]

## Contributing

[Add contribution guidelines here]

