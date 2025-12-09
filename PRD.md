# Product Requirements Document: AI Debate Club

**Version:** 0.1.0

## 1. Overview

### 1.1 Product Vision
AI Debate Club is a web application that enables users to orchestrate multi-participant AI debates on any topic. Multiple AI personalities engage in structured debates, presenting diverse perspectives in real-time, culminating in a synthesized decision or summary.

### 1.2 Target Audience
- **Primary**: Educators, students, researchers, and curious individuals interested in exploring multiple perspectives on topics
- **Secondary**: Developers experimenting with LLM orchestration, debate enthusiasts, content creators

### 1.3 Problem Statement
Users want to explore complex topics from multiple angles simultaneously, but traditional single-AI interactions only provide one perspective at a time. There's a need for a tool that can simulate multi-participant discussions with distinct personalities, enabling deeper exploration of topics through structured debate.

## 2. Goals and Success Metrics

### 2.1 Goals
- Enable users to create and observe multi-participant AI debates
- Provide diverse perspectives through distinct AI personalities
- Deliver real-time streaming debate experience
- Support customization of debate participants and parameters

### 2.2 Success Metrics
- **Usability**: Users can successfully start a debate within 2 minutes of first use
- **Performance**: Debate responses stream within 3 seconds of AI turn start
- **Reliability**: 95%+ successful debate completion rate (no errors mid-debate)
- **Engagement**: Average debate session duration > 5 minutes

## 3. Features and Requirements

### 3.1 Core Features

#### 3.1.1 Debate Setup
**Description**: Users configure debate parameters before starting.

**Requirements**:
- Input field for debate topic (required, text)
- Input field for number of rounds (required, integer, min: 1, default: 2)
- Expert/personality management interface:
  - Display list of experts with name and personality fields
  - Add new expert manually
  - Remove expert
  - Edit expert name and personality
  - Visual avatar display for each expert

**Acceptance Criteria**:
- Users can enter a topic and configure rounds
- Users can add/edit/remove experts
- At least one expert must be configured to start a debate
- Expert names and personalities are editable inline

#### 3.1.2 AI-Generated Expert Personalities
**Description**: Generate 5 expert personalities based on a theme using LLM.

**Requirements**:
- Input field for theme (e.g., "famous scientists", "comic book villains")
- "Generate" button triggers LLM call
- Generated experts must be REAL, NAMED individuals from the theme
- Each expert must have:
  - `name`: Actual person's name
  - `personality`: Single sentence starting with "You are [Name]..." describing their argumentative style
- Generated experts replace current expert list
- Loading state during generation
- Error handling if generation fails

**Acceptance Criteria**:
- Generation returns exactly 5 experts
- All experts are real, named individuals
- Generated experts are valid JSON with required fields
- UI shows loading state during generation
- Graceful error handling with user feedback

#### 3.1.3 Real-Time Debate Execution
**Description**: Execute debate with streaming responses.

**Requirements**:
- Create unique session ID for each debate
- For each round:
  - Each expert takes a turn in order
  - AI receives: personality prompt + conversation history
  - Response streams in real-time via Server-Sent Events (SSE)
  - Display expert name, avatar, and round number
  - Append response to conversation history
- After all rounds:
  - "Decision Maker" AI provides summary/answer
  - Stream decision maker response
- Status updates throughout process

**Acceptance Criteria**:
- Debate executes for specified number of rounds
- Each expert speaks once per round
- Responses stream character-by-character in real-time
- Conversation history accumulates correctly
- Decision maker provides final summary
- All events properly streamed via SSE

#### 3.1.4 Avatar Management
**Description**: Fetch and display avatars for named experts.

**Requirements**:
- Attempt to fetch avatar from Wikipedia REST API
- Cache avatars locally (SHA1 hash of name as filename)
- Process images:
  - Convert to RGBA
  - Center-crop to square
  - Resize to 128x128 pixels
  - Composite on white background
  - Save as JPEG (quality 85, progressive)
- Fallback to placeholder SVG if:
  - Wikipedia API returns 404
  - Image processing fails
  - Name is empty
- Serve cached avatars on subsequent requests

**Acceptance Criteria**:
- Avatars fetch successfully for Wikipedia-available names
- Images are properly processed and cached
- Placeholder displays for unavailable avatars
- Avatar updates when expert name changes
- No broken image links

#### 3.1.5 User Interface
**Description**: Modern, responsive web interface.

**Requirements**:
- Bootstrap 5 styling
- Two-column layout:
  - Left: Setup panel (debate configuration)
  - Right: Live debate panel (transcript and decision)
- Real-time transcript display:
  - Show expert avatars
  - Display round number and expert name
  - Speech bubbles for responses
  - Auto-scroll to latest message
- Decision maker section:
  - Highlighted display area
  - Streams final summary
- Status indicator
- Model and API information display

**Acceptance Criteria**:
- Responsive design (mobile-friendly)
- Clean, modern UI
- Real-time updates visible
- No layout breaks during debate
- Accessible (keyboard navigation, screen reader friendly)

### 3.2 Technical Requirements

#### 3.2.1 Backend
- **Framework**: Flask
- **Session Storage**: In-memory dictionary (ephemeral)
- **Streaming**: Server-Sent Events (SSE)
- **Image Processing**: Pillow (PIL)
- **HTTP Client**: Requests library

#### 3.2.2 Frontend
- **Framework**: Vanilla JavaScript (no build step)
- **UI Library**: Bootstrap 5
- **Icons**: Bootstrap Icons
- **Event Handling**: EventSource API for SSE

#### 3.2.3 External Dependencies
- **Ollama**: Local LLM API (configurable endpoint)
- **Wikipedia REST API**: Avatar fetching
- **Model**: Configurable via environment variable

#### 3.2.4 Configuration
- Environment variables for:
  - `OLLAMA_API_URL` (default: `http://localhost:11434/api/generate`)
  - `MODEL_NAME` (default: `hf.co/bartowski/L3-8B-Stheno-v3.2-GGUF:Q4_K_M`)
  - `PORT` (default: `5000`)

### 3.3 API Specifications

#### 3.3.1 `POST /generate_personalities`
**Purpose**: Generate expert personalities from theme.

**Request**:
```json
{
  "theme": "famous scientists"
}
```

**Response (Success)**:
```json
{
  "personalities": [
    {
      "name": "Albert Einstein",
      "personality": "You are Albert Einstein. You approach topics with deep thought experiments..."
    }
  ]
}
```

**Response (Error)**:
```json
{
  "error": "Could not generate personalities. Try a different theme."
}
```

**Status Codes**: 200 (success), 400 (missing theme), 502 (generation failed)

#### 3.3.2 `POST /start`
**Purpose**: Create new debate session.

**Request**:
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

**Response (Success)**:
```json
{
  "session_id": "abc123def456..."
}
```

**Response (Error)**:
```json
{
  "error": "Missing 'topic'"
}
```

**Status Codes**: 200 (success), 400 (validation error)

#### 3.3.3 `GET /stream/<session_id>`
**Purpose**: Stream debate events via SSE.

**Event Types**:
- `status`: `{"message": "Starting debate..."}`
- `ai_start`: `{"round": 1, "ai_name": "AI #1 (Einstein)", "expert_name": "Einstein"}`
- `ai_chunk`: `{"ai_name": "...", "expert_name": "...", "round": 1, "text": "chunk"}`
- `ai_end`: `{"ai_name": "...", "round": 1}`
- `decision_chunk`: `{"text": "chunk"}`
- `end`: `{"ok": true}`
- `error`: `{"message": "Error message", ...}`

**Status Codes**: 200 (streaming), 404 (session not found)

#### 3.3.4 `GET /avatar?name=<person_name>`
**Purpose**: Fetch avatar image for person.

**Query Parameters**:
- `name`: Person's name (optional)

**Response**: JPEG image or SVG placeholder

**Status Codes**: 200 (image), 404 (not found, returns placeholder)

## 4. User Stories

### 4.1 As a user, I want to...
1. **Start a debate quickly**: "I want to enter a topic and start a debate with default experts in under 30 seconds"
2. **Customize experts**: "I want to generate experts based on a theme like 'famous philosophers'"
3. **Watch debates in real-time**: "I want to see responses stream in real-time as they're generated"
4. **Control debate length**: "I want to set how many rounds the debate runs"
5. **See visual avatars**: "I want to see avatars for named experts automatically fetched from Wikipedia"

## 5. Non-Functional Requirements

### 5.1 Performance
- Debate start latency: < 1 second
- First AI response: < 3 seconds
- Avatar fetch: < 2 seconds (cached: < 100ms)
- SSE connection stability: No timeouts for debates < 10 minutes

### 5.2 Reliability
- Graceful error handling for:
  - Ollama API failures
  - Wikipedia API failures
  - Invalid JSON responses
  - Network timeouts
- Session cleanup: Sessions expire after 1 hour of inactivity (future enhancement)

### 5.3 Security
- Input validation on all endpoints
- XSS prevention (Flask auto-escaping)
- No persistent storage of sensitive data
- Avatar cache directory permissions managed

### 5.4 Usability
- Intuitive UI requiring no documentation
- Clear error messages
- Loading states for async operations
- Responsive design (mobile, tablet, desktop)

## 6. Future Enhancements

### 6.1 Phase 2 Features
- **Debate History**: Persistent storage of past debates
- **Export Options**: Download debate transcripts as PDF/Markdown
- **Custom Models**: Support for multiple LLM providers (OpenAI, Anthropic, etc.)
- **Debate Templates**: Pre-configured expert sets for common topics
- **Voting System**: Users vote on which expert made the best argument
- **Debate Analytics**: Track argument quality, response length, etc.

### 6.2 Phase 3 Features
- **Multi-User Debates**: Real-time collaborative debates
- **Debate Rooms**: Shareable debate sessions
- **Expert Marketplace**: Community-shared expert personalities
- **Advanced Moderation**: Content filtering, toxicity detection
- **Voice Synthesis**: Text-to-speech for debate responses

## 7. Technical Architecture

### 7.1 System Architecture
```
┌─────────────┐
│   Browser   │
│  (Frontend) │
└──────┬──────┘
       │ HTTP/SSE
       │
┌──────▼──────┐
│   Flask     │
│   Server    │
└──────┬──────┘
       │
       ├──► Ollama API (LLM)
       │
       └──► Wikipedia API (Avatars)
```

### 7.2 Data Flow
1. User configures debate → `POST /start` → Session created
2. Frontend connects → `GET /stream/<session_id>` → SSE connection
3. Backend executes debate → Streams events → Frontend displays
4. Avatar requests → `GET /avatar?name=X` → Cache check → Wikipedia fetch → Process → Cache → Return

### 7.3 Session Management
- **Storage**: In-memory dictionary (`SESSIONS`)
- **Session ID**: UUID hex string
- **Lifetime**: Ephemeral (lost on server restart)
- **Future**: Add TTL and cleanup

## 8. Testing Strategy

### 8.1 Unit Tests
- Expert personality generation validation
- Session creation and retrieval
- Avatar caching logic
- Image processing functions

### 8.2 Integration Tests
- Full debate execution flow
- SSE event streaming
- Wikipedia API integration
- Ollama API integration

### 8.3 E2E Tests
- Complete user workflow (setup → debate → decision)
- Error scenarios (API failures, invalid inputs)
- UI interactions (add/remove experts, generate personalities)

## 9. Deployment Considerations

### 9.1 Environment Setup
- Python 3.8+ required
- Ollama must be running and accessible
- Required model must be available in Ollama
- Port availability for Flask server

### 9.2 Production Considerations
- Use production WSGI server (Gunicorn, uWSGI)
- Configure reverse proxy (Nginx) for static files
- Set up proper logging
- Monitor Ollama API health
- Consider session persistence (Redis) for scalability
- Rate limiting for API endpoints
- CORS configuration if needed

## 10. Success Criteria

### 10.1 MVP Success
- ✅ Users can start debates with custom topics
- ✅ Multiple AI personalities participate
- ✅ Real-time streaming works reliably
- ✅ Avatars display for Wikipedia-available names
- ✅ Decision maker provides summary

### 10.2 Future Success Metrics
- 1000+ debates created per month
- Average 3+ rounds per debate
- 80%+ user satisfaction rating
- < 5% error rate

## 11. Open Questions / Decisions Needed

1. **Session Persistence**: Should debates be saved? If so, what storage backend?
2. **Model Selection**: Should users be able to choose different models per expert?
3. **Response Length**: Currently limited to single sentences. Should this be configurable?
4. **Concurrent Debates**: How many simultaneous debates should be supported?
5. **Rate Limiting**: Should there be limits on debate creation or expert generation?

## 12. Appendix

### 12.1 Default Personalities
See `DEFAULT_AI_PERSONALITIES` in `app.py` for the 5 default expert personalities.

### 12.2 Dependencies
- Flask >= 3.0.0
- Pillow >= 10.0.0
- Requests (latest)

### 12.3 Browser Support
- Chrome/Edge (latest)
- Firefox (latest)
- Safari (latest)
- Requires EventSource API support

