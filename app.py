from flask import Flask, render_template, jsonify, request
import requests
from functools import lru_cache
import json
import os
import random

app = Flask(__name__)

# API endpoints for unlimited jokes
JOKE_API = "https://official-joke-api.appspot.com/random_joke"
JOKE_API_BY_TYPE = "https://official-joke-api.appspot.com/jokes/{}/random"
DAD_JOKE_API = "https://icanhazdadjoke.com/"
COMMUNITY_JOKES_FILE = "community_jokes.json"

def load_community_jokes():
    if not os.path.exists(COMMUNITY_JOKES_FILE):
        return []
    try:
        with open(COMMUNITY_JOKES_FILE, 'r') as f:
            return json.load(f)
    except:
        return []

def save_community_joke(joke):
    jokes = load_community_jokes()
    jokes.append(joke)
    with open(COMMUNITY_JOKES_FILE, 'w') as f:
        json.dump(jokes, f, indent=4)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/joke')
def get_random_joke():
    try:
        response = requests.get(JOKE_API, timeout=5)
        if response.status_code == 200:
            data = response.json()
            return jsonify({
                'category': data.get('type', 'general'),
                'setup': data.get('setup', ''),
                'punchline': data.get('punchline', ''),
                'source': 'official-joke-api'
            })
    except Exception as e:
        print(f"Error fetching joke: {e}")
    
    return jsonify({'error': 'Failed to fetch joke'}), 500

@app.route('/api/joke/dad')
def get_dad_joke():
    try:
        headers = {'Accept': 'application/json'}
        response = requests.get(DAD_JOKE_API, headers=headers, timeout=5)
        if response.status_code == 200:
            data = response.json()
            joke_text = data.get('joke', '')
            # Try to split into setup and punchline
            if '?' in joke_text:
                parts = joke_text.split('?', 1)
                setup = parts[0] + '?'
                punchline = parts[1].strip()
            else:
                setup = joke_text
                punchline = "😄"
            
            return jsonify({
                'category': 'dad',
                'setup': setup,
                'punchline': punchline,
                'source': 'icanhazdadjoke'
            })
    except Exception as e:
        print(f"Error fetching dad joke: {e}")
    
    return jsonify({'error': 'Failed to fetch dad joke'}), 500

@app.route('/api/joke/community')
def get_community_joke():
    jokes = load_community_jokes()
    if not jokes:
        return jsonify({'error': 'No community jokes yet! Be the first to add one.'}), 404
    
    joke = random.choice(jokes)
    return jsonify(joke)

@app.route('/api/joke/submit', methods=['POST'])
def submit_joke():
    data = request.json
    if not data or 'setup' not in data or 'punchline' not in data:
        return jsonify({'error': 'Invalid data'}), 400
    
    new_joke = {
        'category': 'community',
        'setup': data['setup'],
        'punchline': data['punchline'],
        'source': 'community'
    }
    save_community_joke(new_joke)
    return jsonify({'success': True, 'message': 'Joke submitted successfully!'})

@app.route('/api/joke/<category>')
def get_joke_by_category(category):
    # Map frontend categories to API types
    category_map = {
        'programming': 'programming',
        'general': 'general',
        'knock-knock': 'knock-knock',
        'dad': 'dad',
        'community': 'community'
    }
    
    if category == 'dad':
        return get_dad_joke()
    
    if category == 'community':
        return get_community_joke()
    
    api_category = category_map.get(category, 'general')
    
    try:
        url = JOKE_API_BY_TYPE.format(api_category)
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                joke = data[0]
                return jsonify({
                    'category': joke.get('type', category),
                    'setup': joke.get('setup', ''),
                    'punchline': joke.get('punchline', ''),
                    'source': 'official-joke-api'
                })
    except Exception as e:
        print(f"Error fetching joke by category: {e}")
    
    # Fallback to random joke
    return get_random_joke()

@app.route('/api/categories')
def get_categories():
    return jsonify({
        'categories': ['programming', 'general', 'knock-knock', 'dad', 'community', 'random']
    })

if __name__ == '__main__':
    app.run(debug=True, port=5004)