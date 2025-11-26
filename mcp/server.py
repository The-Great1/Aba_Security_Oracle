from flask import Flask, request, jsonify
import requests
from bs4 import BeautifulSoup

app = Flask(__name__)

@app.route('/tool/web_search', methods=['POST'])
def web_search():
    data = request.json
    query = data.get('query', 'Abia crime')
    url = f"https://www.bbc.com/news/search?q={query.replace(' ', '+')}"
    resp = requests.get(url)
    soup = BeautifulSoup(resp.text, 'html.parser')
    return jsonify([h.text for h in soup.find_all('h3')[:5]])

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)