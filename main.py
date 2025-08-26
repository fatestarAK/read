import os
import requests
from flask import Flask, jsonify, request
from bs4 import BeautifulSoup
import concurrent.futures

app = Flask(__name__)

@app.route('/')
def home():
    return "Question Generator API is running! 🚀"

@app.route('/scrape', methods=['POST'])
def scrape_content():
    try:
        data = request.get_json()
        urls = data.get('urls', [])
        
        if not urls:
            return jsonify({'error': 'No URLs provided'}), 400
        
        results = []
        
        # Process URLs concurrently for speed
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            future_to_url = {executor.submit(scrape_single_url, url): url for url in urls}
            
            for future in concurrent.futures.as_completed(future_to_url):
                url = future_to_url[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    results.append({'url': url, 'error': str(e)})
        
        return jsonify({'success': True, 'data': results})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def scrape_single_url(url):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
            element.decompose()
        
        # Extract title
        title = soup.find('title')
        title = title.get_text().strip() if title else 'No title found'
        
        # Extract main content
        content = soup.get_text(separator=' ', strip=True)
        
        # Limit content length to avoid token limits
        max_length = 8000
        if len(content) > max_length:
            content = content[:max_length] + "..."
        
        return {
            'url': url,
            'title': title,
            'content': content,
            'length': len(content)
        }
    
    except Exception as e:
        return {'url': url, 'error': str(e)}

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False)