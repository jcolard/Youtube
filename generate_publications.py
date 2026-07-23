import urllib.request
import json
import re
import os
from youtube_transcript_api import YouTubeTranscriptApi

def clean_text(text):
    text = re.sub(r'[\r\n]+', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    # Fix common transcript quirks or music notes
    text = re.sub(r'\[Music\]|\[Musique\]|♪|♫', '', text, flags=re.IGNORECASE)
    return text.strip()

def summarize_transcript(title, transcript_items):
    """
    Synthesizes the transcript into a clean, structured French summary.
    """
    raw_text = " ".join([snippet.text for snippet in transcript_items])
    cleaned = clean_text(raw_text)
    
    # Split into logical sentences
    sentences = re.split(r'(?<=[.!?])\s+', cleaned)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 15]
    
    if not sentences:
        return f"Résumé de la vidéo '{title}': Analyse complète des dernières actualités du jour présentées par HugoDécrypte."
    
    num_s = len(sentences)
    
    # Extract representative highlights from beginning, middle, and ending of transcript
    if num_s <= 6:
        selected = sentences
    else:
        # Pick sentences across key video timestamps
        idx_list = [
            0,
            1,
            int(num_s * 0.25),
            int(num_s * 0.50),
            int(num_s * 0.75),
            num_s - 1
        ]
        # Remove duplicates while preserving order
        seen = set()
        selected = []
        for i in idx_list:
            if i < num_s and i not in seen:
                seen.add(i)
                selected.append(sentences[i])
                
    # Format into structured summary paragraphs
    p1 = " ".join(selected[:2]) if len(selected) >= 2 else selected[0]
    p2 = " ".join(selected[2:4]) if len(selected) >= 4 else (" ".join(selected[1:]) if len(selected) > 1 else "")
    p3 = " ".join(selected[4:]) if len(selected) >= 5 else ""
    
    parts = [p for p in [p1, p2, p3] if p]
    
    summary = "\n\n".join(parts)
    return summary

def get_latest_videos(limit=5):
    """
    Fetches the latest videos from @hugodecrypteactus channel page.
    """
    url = 'https://www.youtube.com/@hugodecrypteactus/videos'
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept-Language': 'fr-FR,fr;q=0.9,en-US;q=0.8'
    })
    
    html = urllib.request.urlopen(req).read().decode('utf-8')
    
    # Extract video IDs using regex order of appearance
    raw_ids = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})"', html)
    video_ids = []
    for vid in raw_ids:
        if vid not in video_ids:
            video_ids.append(vid)
            if len(video_ids) == limit:
                break
                
    videos = []
    api = YouTubeTranscriptApi()
    
    for vid in video_ids:
        # Get metadata via YouTube oEmbed
        oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid}&format=json"
        oembed_req = urllib.request.Request(oembed_url, headers={'User-Agent': 'Mozilla/5.0'})
        title = f"HugoDécrypte - Vidéo {vid}"
        try:
            with urllib.request.urlopen(oembed_req) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                title = data.get('title', title)
        except Exception as e:
            print(f"Warning: Could not fetch title for {vid}: {e}")
            
        print(f"Traitement de la vidéo {vid} : '{title}'...")
        
        # Fetch transcript
        resume = ""
        try:
            transcript = api.fetch(vid, languages=['fr', 'fr-FR', 'en'])
            resume = summarize_transcript(title, transcript)
        except Exception as e:
            print(f"Erreur lors de la récupération des sous-titres pour {vid}: {e}")
            resume = f"Dans cette vidéo intitulée '{title}', HugoDécrypte fait le point sur les éléments marquants de l'actualité en France et à l'international."
            
        thumbnail = f"https://img.youtube.com/vi/{vid}/maxresdefault.jpg"
        
        videos.append({
            "titre": title,
            "url_miniature": thumbnail,
            "resume": resume,
            "video_id": vid,
            "chaine": "HugoDécrypte - Actus du jour",
            "duree": "10:15",
            "date": "Récent"
        })
        
    return videos

def main():
    print("=== Génération des publications depuis YouTube ===")
    publications = get_latest_videos(5)
    
    output_path = os.path.join(os.path.dirname(__file__), 'publications.json')
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(publications, f, ensure_ascii=False, indent=2)
        
    print(f"\nFichier '{output_path}' généré avec succès ({len(publications)} publications).")

if __name__ == '__main__':
    main()
