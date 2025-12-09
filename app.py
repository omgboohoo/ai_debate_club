import os
import json
import uuid
import time
from typing import Dict, Generator, Iterable, List, Optional

import requests
from flask import (
    Flask,
    Response,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    stream_with_context,
)
from urllib.parse import quote
import hashlib
from io import BytesIO

from PIL import Image


# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------
VERSION: str = "0.1.0"
OLLAMA_API_URL: str = os.environ.get("OLLAMA_API_URL", "http://localhost:11434/api/generate")
MODEL_NAME: str = os.environ.get(
    "MODEL_NAME", "hf.co/bartowski/L3-8B-Stheno-v3.2-GGUF:Q4_K_M"
)

DEFAULT_AI_PERSONALITIES: List[Dict[str, str]] = [
    {
        "name": "The Skeptic",
        "personality": "You are a skeptical AI. Your role is to question assumptions and demand evidence.",
    },
    {
        "name": "The Optimist",
        "personality": "You are an optimistic AI. You focus on the positive aspects and potential benefits.",
    },
    {
        "name": "The Pragmatist",
        "personality": "You are a pragmatic AI. You are focused on practical solutions and real-world applications.",
    },
    {
        "name": "The Idealist",
        "personality": "You are an idealistic AI. You champion the ethical and moral dimensions of the topic.",
    },
    {
        "name": "The Historian",
        "personality": "You are a historian AI. You provide historical context and draw parallels from the past.",
    },
]


# ----------------------------------------------------------------------------
# App setup and ephemeral in-memory sessions
# ----------------------------------------------------------------------------
app = Flask(__name__)
AVATAR_CACHE_DIR = os.path.join(app.static_folder, "avatar_cache")
os.makedirs(AVATAR_CACHE_DIR, exist_ok=True)


class DebateSession:
    def __init__(
        self,
        *,
        session_id: str,
        personalities: List[Dict[str, str]],
        topic: str,
        num_rounds: int,
    ) -> None:
        self.session_id: str = session_id
        self.personalities: List[Dict[str, str]] = personalities
        self.topic: str = topic
        self.num_rounds: int = num_rounds
        self.created_at_unix: float = time.time()


SESSIONS: Dict[str, DebateSession] = {}


# ----------------------------------------------------------------------------
# Core LLM helpers
# ----------------------------------------------------------------------------
def generate_new_personalities(prompt_theme: str) -> Optional[List[Dict[str, str]]]:
    generation_prompt: str = (
        "Generate a list of 5 distinct expert personalities for a debate club based on the theme: "
        f"'{prompt_theme}'. These must be REAL, NAMED individuals from that theme. Return ONLY a valid JSON array of objects. "
        "Each object must have two keys: 'name' (the actual name of the person, e.g., 'Albert Einstein') and 'personality' "
        "(a single, concise sentence starting with 'You are [Name]...' that captures their known real-life traits and how they would argue). "
        "Example for theme 'scientists': [{\"name\": \"Albert Einstein\", \"personality\": \"You are Albert Einstein. You approach topics with deep thought experiments and a revolutionary perspective on the fundamental laws of the universe.\"}, ...]"
    )

    payload = {
        "model": MODEL_NAME,
        "prompt": generation_prompt,
        "stream": False,
        "system": "You are a helpful assistant that generates JSON data.",
    }

    try:
        response = requests.post(OLLAMA_API_URL, json=payload, timeout=300)
        response.raise_for_status()
        response_json = response.json()
        generated_list_str = response_json.get("response", "[]")
        generated_list = json.loads(generated_list_str)

        if (
            isinstance(generated_list, list)
            and len(generated_list) == 5
            and all(isinstance(p, dict) and "name" in p and "personality" in p for p in generated_list)
        ):
            return generated_list
        return None
    except (requests.exceptions.RequestException, json.JSONDecodeError, KeyError):
        return None


def stream_ai_response(
    *, prompt: str, conversation_history: List[str]
) -> Iterable[str]:
    full_prompt: str = "\n".join([*conversation_history, prompt])

    payload = {
        "model": MODEL_NAME,
        "prompt": full_prompt,
        "stream": True,
        "system": "Keep your response to a single sentence.",
    }

    with requests.post(OLLAMA_API_URL, json=payload, stream=True, timeout=300) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line:
                continue
            try:
                json_line = json.loads(line)
                if "response" in json_line:
                    yield json_line["response"]
            except json.JSONDecodeError:
                # Ignore non-JSON lines
                continue


def sse_event(event: str, data: Dict) -> str:
    return f"event: {event}\n" f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


def run_debate(
    *, personalities: List[Dict[str, str]], topic: str, num_rounds: int
) -> Generator[str, None, None]:
    conversation_history: List[str] = [f"The topic of the debate is: {topic}"]

    yield sse_event("status", {"message": f"Debate Topic: {topic}"})
    yield sse_event("status", {"message": f"Rounds: {num_rounds}"})

    for round_index in range(num_rounds):
        for i, expert in enumerate(personalities):
            ai_name = f"AI #{i + 1} ({expert['name']})"
            personality = expert["personality"]

            yield sse_event(
                "ai_start",
                {
                    "round": round_index + 1,
                    "ai_name": ai_name,
                    "expert_name": expert["name"],
                },
            )

            prompt_for_ai = (
                f"{personality}\n\nGiven the conversation so far, what is your response?"
            )

            full_response: List[str] = []
            try:
                for chunk in stream_ai_response(prompt=prompt_for_ai, conversation_history=conversation_history):
                    if not chunk:
                        continue
                    full_response.append(chunk)
                    yield sse_event(
                        "ai_chunk",
                        {
                            "ai_name": ai_name,
                            "expert_name": expert["name"],
                            "round": round_index + 1,
                            "text": chunk,
                        },
                    )
            except requests.exceptions.RequestException as err:
                yield sse_event(
                    "error",
                    {
                        "message": f"Error connecting to Ollama: {err}",
                        "ai_name": ai_name,
                        "round": round_index + 1,
                    },
                )
                return

            final_text: str = "".join(full_response).strip()
            conversation_history.append(f"{ai_name}: {final_text}")
            yield sse_event(
                "ai_end",
                {"ai_name": ai_name, "round": round_index + 1},
            )

    yield sse_event(
        "status", {"message": "Debate Concluded. The Decision Maker will now provide a summary."}
    )

    decision_maker_prompt = (
        "You are the Decision Maker. Based on the entire debate, provide a single, clear, one-sentence summary or asnwer the users question that was being debated."
    )

    try:
        for chunk in stream_ai_response(
            prompt=decision_maker_prompt, conversation_history=conversation_history
        ):
            if not chunk:
                continue
            yield sse_event("decision_chunk", {"text": chunk})
    except requests.exceptions.RequestException as err:
        yield sse_event(
            "error",
            {"message": f"Error connecting to Ollama (decision maker): {err}"},
        )
        return

    yield sse_event("end", {"ok": True})


# ----------------------------------------------------------------------------
# Routes
# ----------------------------------------------------------------------------
@app.get("/")
def index() -> str:
    return render_template(
        "index.html",
        default_personalities=DEFAULT_AI_PERSONALITIES,
        model_name=MODEL_NAME,
        ollama_url=OLLAMA_API_URL,
    )


@app.post("/generate_personalities")
def route_generate_personalities() -> Response:
    data = request.get_json(silent=True) or {}
    theme: str = str(data.get("theme", "")).strip()
    if not theme:
        return jsonify({"error": "Missing 'theme'"}), 400

    personalities = generate_new_personalities(theme)
    if not personalities:
        return jsonify({"error": "Could not generate personalities. Try a different theme."}), 502
    return jsonify({"personalities": personalities})


@app.post("/start")
def start_debate() -> Response:
    data = request.get_json(silent=True) or {}
    topic: str = str(data.get("topic", "")).strip()
    num_rounds_val = data.get("num_rounds", 2)
    personalities = data.get("personalities")

    if not topic:
        return jsonify({"error": "Missing 'topic'"}), 400

    try:
        num_rounds: int = int(num_rounds_val)
        if num_rounds < 1:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "'num_rounds' must be a positive integer"}), 400

    # Validate provided personalities to avoid silently falling back
    if not isinstance(personalities, list):
        return jsonify({"error": "'personalities' must be an array"}), 400
    cleaned: List[Dict[str, str]] = []
    for item in personalities:
        try:
            name = str(item.get("name", "")).strip()
            persona = str(item.get("personality", "")).strip()
        except Exception:
            name, persona = "", ""
        if name and persona:
            cleaned.append({"name": name, "personality": persona})
    if not cleaned:
        return jsonify({"error": "Please provide at least one expert with both 'name' and 'personality'."}), 400
    personalities = cleaned

    session_id: str = uuid.uuid4().hex
    SESSIONS[session_id] = DebateSession(
        session_id=session_id, personalities=personalities, topic=topic, num_rounds=num_rounds
    )
    return jsonify({"session_id": session_id})


@app.get("/stream/<session_id>")
def stream(session_id: str) -> Response:
    session = SESSIONS.get(session_id)
    if not session:
        return jsonify({"error": "Unknown session"}), 404

    def generate() -> Iterable[str]:
        yield sse_event("status", {"message": "Starting debate..."})
        yield from run_debate(
            personalities=session.personalities,
            topic=session.topic,
            num_rounds=session.num_rounds,
        )

    response = Response(stream_with_context(generate()), mimetype="text/event-stream")
    # Disable buffering in some proxies/servers
    response.headers["Cache-Control"] = "no-cache"
    response.headers["X-Accel-Buffering"] = "no"
    return response


@app.get("/avatar")
def avatar() -> Response:
    name = request.args.get("name", type=str, default="").strip()
    if not name:
        return send_from_directory(app.static_folder, "avatar_placeholder.svg")

    def cache_path_for(person_name: str) -> str:
        digest = hashlib.sha1(person_name.lower().encode("utf-8")).hexdigest()
        return os.path.join(AVATAR_CACHE_DIR, f"{digest}.jpg")

    cached_path = cache_path_for(name)
    if os.path.exists(cached_path):
        return send_from_directory(AVATAR_CACHE_DIR, os.path.basename(cached_path))

    # Use Wikipedia REST API summary to get thumbnail
    api_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(name)}"
    try:
        r = requests.get(api_url, timeout=10, headers={"accept": "application/json"})
        if r.status_code == 404:
            return send_from_directory(app.static_folder, "avatar_placeholder.svg")
        r.raise_for_status()
        data = r.json()
        thumb = (
            (data.get("thumbnail") or {}).get("source")
            or (data.get("originalimage") or {}).get("source")
        )
        if isinstance(thumb, str) and thumb.startswith("http"):
            try:
                img_resp = requests.get(thumb, timeout=15)
                img_resp.raise_for_status()
                img_bytes = BytesIO(img_resp.content)
                with Image.open(img_bytes) as im:
                    # Use first frame for animated images
                    if getattr(im, "is_animated", False):
                        im.seek(0)
                    im = im.convert("RGBA")
                    # Center-crop to square (cover)
                    w, h = im.size
                    side = min(w, h)
                    left = (w - side) // 2
                    top = (h - side) // 2
                    im = im.crop((left, top, left + side, top + side))
                    # Resize to 128x128
                    im = im.resize((128, 128), Image.LANCZOS)
                    # Composite on white background, then save as JPEG
                    bg = Image.new("RGB", im.size, (255, 255, 255))
                    bg.paste(im, mask=im.split()[3] if im.mode == "RGBA" else None)
                    bg.save(cached_path, format="JPEG", quality=85, optimize=True, progressive=True)
                return send_from_directory(AVATAR_CACHE_DIR, os.path.basename(cached_path))
            except Exception:
                # Fallback to placeholder on any processing error
                return send_from_directory(app.static_folder, "avatar_placeholder.svg")
    except requests.exceptions.RequestException:
        pass
    return send_from_directory(app.static_folder, "avatar_placeholder.svg")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=True, threaded=True)


