import os
import random
import requests
import urllib.parse
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# User Agent to avoid headers blockade
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

def get_reddit_live(query: str, limit: int) -> list[dict]:
    """
    Fetches real-time posts from Reddit using the public .json endpoint (No API keys needed!).
    """
    try:
        query_encoded = urllib.parse.quote(query)
        url = f"https://www.reddit.com/search.json?q={query_encoded}&limit={limit}&sort=relevance"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) UniversityParallelComputingApp/1.0"
        }
        
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code != 200:
            return []
            
        data = response.json()
        children = data.get("data", {}).get("children", [])
        
        posts = []
        for i, child in enumerate(children):
            post_data = child.get("data", {})
            title = post_data.get("title", "")
            selftext = post_data.get("selftext", "")
            # Combine title and selftext
            content = f"**{title}**\n\n{selftext}" if selftext else title
            
            # Truncate content to keep it manageable if it is too long
            if len(content) > 600:
                content = content[:600] + "..."
                
            post_url = f"https://www.reddit.com{post_data.get('permalink', '')}"
            author_raw = post_data.get('author', 'anonymous')
            if (author_raw == "[deleted]" or 
                "deleted" in selftext.lower() or 
                "removed" in selftext.lower() or 
                "deleted" in title.lower() or
                "removed" in title.lower() or
                not post_data.get('permalink')):
                continue
                
            author = f"u/{author_raw}"
            likes = post_data.get("ups", 0)
            
            posts.append({
                "id": f"reddit_live_{post_data.get('id', i)}",
                "author": author,
                "content": content,
                "likes": likes,
                "timestamp": post_data.get("created_utc", 0),
                "platform": "Reddit",
                "url": post_url
            })
        return posts
    except Exception as e:
        print(f"Error fetching Reddit live data: {e}")
        return []

def get_youtube_live(query: str, limit: int, api_key: str = None) -> list[dict]:
    """
    Fetches real-time videos and their comments from YouTube using API Key.
    """
    if not api_key:
        api_key = os.getenv("YOUTUBE_API_KEY")
        
    if not api_key:
        # Fallback to simulated/curated URLs if no key provided
        return []
        
    try:
        query_encoded = urllib.parse.quote(query)
        # 1. Search videos
        search_url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&q={query_encoded}&maxResults={limit}&type=video&key={api_key}"
        response = requests.get(search_url, timeout=5)
        if response.status_code != 200:
            return []
            
        search_data = response.json()
        items = search_data.get("items", [])
        
        posts = []
        for item in items:
            video_id = item.get("id", {}).get("videoId")
            video_title = item.get("snippet", {}).get("title")
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            channel_name = item.get("snippet", {}).get("channelTitle")
            
            # 2. Get comments for each video
            comments_url = f"https://www.googleapis.com/youtube/v3/commentThreads?part=snippet&videoId={video_id}&maxResults=1&key={api_key}"
            comm_resp = requests.get(comments_url, timeout=5)
            
            content = f"Video: {video_title}"
            raw_channel = channel_name
            author = raw_channel if raw_channel.startswith('@') else f"@{raw_channel}"
            real_likes = 0
            comment_id = ""
            
            if comm_resp.status_code == 200:
                comm_data = comm_resp.json()
                comm_items = comm_data.get("items", [])
                if comm_items:
                    comment_item = comm_items[0]
                    comment_id = comment_item.get("id", "")
                    top_comment = comment_item.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
                    
                    raw_author = top_comment.get('authorDisplayName', channel_name)
                    author = raw_author if raw_author.startswith('@') else f"@{raw_author}"
                    content = top_comment.get("textDisplay", video_title)
                    real_likes = top_comment.get("likeCount", 0)
            
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            if comment_id:
                video_url += f"&lc={comment_id}"
            
            posts.append({
                "id": f"youtube_live_{video_id}",
                "author": author,
                "content": content,
                "likes": real_likes,
                "timestamp": item.get("snippet", {}).get("publishedAt"),
                "platform": "YouTube",
                "url": video_url
            })
        return posts
    except Exception as e:
        print(f"Error fetching YouTube live data: {e}")
        return []

def get_twitter_live(query: str, limit: int, bearer_token: str = None) -> list[dict]:
    """
    Fetches real-time tweets from X/Twitter using API Bearer Token (API v2).
    """
    if not bearer_token:
        bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
        
    if not bearer_token:
        return []
        
    try:
        query_encoded = urllib.parse.quote(query)
        url = f"https://api.twitter.com/2/tweets/search/recent?query={query_encoded}&max_results={limit}&tweet.fields=public_metrics,author_id,created_at&expansions=author_id"
        headers = {
            "Authorization": f"Bearer {bearer_token}",
            "User-Agent": "v2RecentSearchPython"
        }
        
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code != 200:
            return []
            
        data = response.json()
        tweets = data.get("data", [])
        includes = data.get("includes", {}).get("users", [])
        
        # Map author_id to username
        user_map = {u["id"]: u["username"] for u in includes}
        
        posts = []
        for tweet in tweets:
            tweet_id = tweet.get("id")
            author_id = tweet.get("author_id")
            username = user_map.get(author_id, "twitter_user")
            content = tweet.get("text")
            metrics = tweet.get("public_metrics", {})
            likes = metrics.get("like_count", 0)
            
            tweet_url = f"https://x.com/{username}/status/{tweet_id}"
            
            posts.append({
                "id": f"twitter_live_{tweet_id}",
                "author": f"@{username}",
                "content": content,
                "likes": likes,
                "timestamp": tweet.get("created_at"),
                "platform": "X",
                "url": tweet_url
            })
        return posts
    except Exception as e:
        print(f"Error fetching Twitter live data: {e}")
        return []

def get_tiktok_live(query: str, limit: int, session_id: str = None) -> list[dict]:
    """
    Fetches real-time TikTok posts using internal Web Search API with session_id cookies.
    """
    if not session_id:
        session_id = os.getenv("TIKTOK_SESSION_ID")
        
    if not session_id:
        return []
        
    try:
        query_encoded = urllib.parse.quote(query)
        url = f"https://www.tiktok.com/api/search/item/full/?keyword={query_encoded}&count={limit}&offset=0"
        
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "*/*",
            "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
            "Referer": "https://www.tiktok.com/"
        }
        cookies = {
            "sessionid": session_id
        }
        
        response = requests.get(url, headers=headers, cookies=cookies, timeout=6)
        if response.status_code != 200:
            return []
            
        data = response.json()
        item_list = data.get("item_list", [])
        
        posts = []
        for i, item in enumerate(item_list):
            desc = item.get("desc", "")
            video_id = item.get("id")
            author_info = item.get("author", {})
            unique_id = author_info.get("uniqueId", "tiktok_user")
            nickname = author_info.get("nickname", unique_id)
            
            stats = item.get("stats", {})
            likes = stats.get("diggCount", 0)
            
            video_url = f"https://www.tiktok.com/@{unique_id}/video/{video_id}"
            
            posts.append({
                "id": f"tiktok_live_{video_id}",
                "author": f"@{unique_id}",
                "content": desc if desc else f"Video de TikTok de {nickname}",
                "likes": likes,
                "timestamp": item.get("createTime", 0),
                "platform": "TikTok",
                "url": video_url
            })
        return posts
    except Exception as e:
        print(f"Error fetching TikTok live data: {e}")
        return []
