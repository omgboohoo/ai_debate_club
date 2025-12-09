import requests
import json
import time
import sys

# Configuration
OLLAMA_API_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "hf.co/bartowski/L3-8B-Stheno-v3.2-GGUF:Q4_K_M"

AI_PERSONALITIES = [
    {"name": "The Skeptic", "personality": "You are a skeptical AI. Your role is to question assumptions and demand evidence."},
    {"name": "The Optimist", "personality": "You are an optimistic AI. You focus on the positive aspects and potential benefits."},
    {"name": "The Pragmatist", "personality": "You are a pragmatic AI. You are focused on practical solutions and real-world applications."},
    {"name": "The Idealist", "personality": "You are an idealistic AI. You champion the ethical and moral dimensions of the topic."},
    {"name": "The Historian", "personality": "You are a historian AI. You provide historical context and draw parallels from the past."}
]

def generate_new_personalities(prompt_theme):
    """
    Generates new AI personalities based on a theme using Ollama.
    """
    generation_prompt = f"Generate a list of 5 distinct expert personalities for a debate club based on the theme: '{prompt_theme}'. These must be REAL, NAMED individuals from that theme. Return ONLY a valid JSON array of objects. Each object must have two keys: 'name' (the actual name of the person, e.g., 'Albert Einstein') and 'personality' (a single, concise sentence starting with 'You are [Name]...' that captures their known real-life traits and how they would argue). Example for theme 'scientists': [{{\"name\": \"Albert Einstein\", \"personality\": \"You are Albert Einstein. You approach topics with deep thought experiments and a revolutionary perspective on the fundamental laws of the universe.\"}}, ...]"
    
    payload = {
        "model": MODEL_NAME,
        "prompt": generation_prompt,
        "stream": False,
        "system": "You are a helpful assistant that generates JSON data."
    }
    
    try:
        print("\nGenerating new experts... please wait.")
        response = requests.post(OLLAMA_API_URL, json=payload)
        response.raise_for_status()
        response_json = response.json()
        generated_list_str = response_json.get('response', '[]')
        generated_list = json.loads(generated_list_str)
        
        if (isinstance(generated_list, list) and len(generated_list) == 5 and
                all(isinstance(p, dict) and 'name' in p and 'personality' in p for p in generated_list)):
            print("New experts generated successfully!")
            return generated_list
        else:
            print("AI did not return a valid list of personalities. Using defaults.")
            return None
    except (requests.exceptions.RequestException, json.JSONDecodeError, KeyError) as e:
        print(f"Error generating personalities: {e}. Using defaults.")
        return None

def get_ai_response(prompt, conversation_history):
    """
    Sends a prompt to the Ollama API and gets a response.
    """
    full_prompt = "\n".join(conversation_history + [prompt])
    
    payload = {
        "model": MODEL_NAME,
        "prompt": full_prompt,
        "stream": True,
        "system": "Keep your response to a single sentence."
    }
    
    try:
        with requests.post(OLLAMA_API_URL, json=payload, stream=True) as response:
            response.raise_for_status()
            full_response = ""
            for line in response.iter_lines():
                if line:
                    try:
                        json_line = json.loads(line)
                        if 'response' in json_line:
                            response_piece = json_line['response']
                            for char in response_piece:
                                print(char, end='', flush=True)
                            full_response += response_piece
                    except json.JSONDecodeError:
                        continue # Ignore lines that are not valid JSON
            print() # for a new line after the streaming is done
            return full_response.strip()

    except requests.exceptions.RequestException as e:
        return f"Error connecting to Ollama: {e}"

def main():
    """
    Main function to run the AI debate.
    """
    global AI_PERSONALITIES

    print("Welcome to the AI Debate Club!")
    
    print("\nCurrent Default Experts:")
    for i, expert in enumerate(AI_PERSONALITIES):
        print(f"  {i+1}. {expert['name']}: {expert['personality']}")

    customize = input("\nDo you want to customize the experts with AI? (y/n, default: n): ").lower().strip()
    
    if customize == 'y':
        theme = input("Enter a theme for the new experts (e.g., 'famous scientists', 'comic book villains'): ")
        if theme:
            new_personalities = generate_new_personalities(theme)
            if new_personalities:
                AI_PERSONALITIES = new_personalities
        else:
            print("No theme entered. Using default experts.")

    print("\n" + "="*50)
    print("Final Expert Lineup:")
    for i, expert in enumerate(AI_PERSONALITIES):
        print(f"  {i+1}. {expert['name']}: {expert['personality']}")
    print("="*50 + "\n")

    topic = input("Please enter the debate topic: ")

    rounds_input = input("How many rounds should the debate last? (default: 2): ")
    try:
        num_rounds = int(rounds_input) if rounds_input else 2
    except ValueError:
        print("Invalid input. Using default of 2 rounds.")
        num_rounds = 2

    print("\n" + "="*50)
    print(f"Debate Topic: {topic}")
    print("="*50 + "\n")

    conversation_history = [f"The topic of the debate is: {topic}"]
    
    # Let's run the debate for the specified number of rounds
    for round_num in range(num_rounds): 
        for i, expert in enumerate(AI_PERSONALITIES):
            ai_name = f"AI #{i+1} ({expert['name']})"
            personality = expert['personality']
            
            print(f"----- Round {round_num + 1}: {ai_name} is thinking... -----")
            
            # The prompt for the AI is its personality and the conversation so far
            prompt_for_ai = f"{personality}\n\nGiven the conversation so far, what is your response?"
            
            print(f"{ai_name}: ", end="", flush=True)
            response = get_ai_response(prompt_for_ai, conversation_history)
            
            conversation_history.append(f"{ai_name}: {response}")
            print() # for a new line after the streaming is done

    print("="*50)
    print("Debate Concluded. The Decision Maker will now provide a summary.")
    print("="*50)

    decision_maker_prompt = "You are the Decision Maker. Based on the entire debate, provide a single, clear, one-sentence summary or asnwer the users question that was being debated."
    print("Decision Maker: ", end="", flush=True)
    get_ai_response(decision_maker_prompt, conversation_history)


if __name__ == "__main__":
    main()
