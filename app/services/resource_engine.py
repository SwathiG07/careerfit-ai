"""
Resource Recommendation Engine

Responsible for finding, ranking, and caching high-quality learning resources
for skills identified in candidate roadmaps. Supports Beginner, Intermediate,
and Advanced levels.
"""

import os
import json
import logging
import urllib.request
import urllib.parse
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

CACHE_FILE = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'resources_cache.json')

PREFERRED_CHANNELS = [
    "freecodecamp.org", "freecodecamp",
    "deeplearning.ai", 
    "andrej karpathy", 
    "statquest with josh starmer", "statquest",
    "codebasics", 
    "krish naik", 
    "campusx", 
    "fireship", 
    "traversy media", 
    "tech with tim",
    "programming with mosh",
    "sentdex"
]

class ResourceRecommendationEngine:
    def __init__(self):
        self.api_key = os.getenv("YOUTUBE_API_KEY", "")
        self.cache_file = CACHE_FILE
        self.cache = self._load_cache()
        self._api_calls_made = 0
        self._cache_hits = 0
        self._cache_misses = 0

    def _load_cache(self) -> Dict[str, Any]:
        """Load the persistent resource cache from disk."""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error("Failed to load resource cache: %s", e)
        return {}

    def save_cache(self):
        """Save the resource cache to disk."""
        try:
            os.makedirs(os.path.dirname(self.cache_file), exist_ok=True)
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2)
        except Exception as e:
            logger.error("Failed to save resource cache: %s", e)

    def check_cache(self, skill_name: str) -> Dict[str, Any]:
        """Return cached resources if available."""
        return self.cache.get(skill_name.lower().strip())

    def get_resources_for_skill(self, skill_name: str) -> Dict[str, Any]:
        """
        Main entry point to get beginner, intermediate, and advanced
        resources for a given skill.
        """
        cached = self.check_cache(skill_name)
        if cached:
            self._cache_hits += 1
            logger.info("Resource cache hit for skill: %s", skill_name)
            return cached

        self._cache_misses += 1
        logger.info("Resource cache miss for skill: %s. Querying YouTube API...", skill_name)
        
        resources = {
            "beginner": self._query_and_rank(skill_name, "beginner", "full course for beginners"),
            "intermediate": self._query_and_rank(skill_name, "intermediate", "intermediate tutorial"),
            "advanced": self._query_and_rank(skill_name, "advanced", "advanced project tutorial")
        }

        # Cache only if we got valid responses
        if any(r.get("url") for r in resources.values()):
            self.cache[skill_name.lower().strip()] = resources
            self.save_cache()

        return resources

    def _query_and_rank(self, skill_name: str, difficulty: str, query_suffix: str) -> Dict[str, str]:
        """Queries the YouTube API and returns the highest ranked resource."""
        search_query = f"{skill_name} {query_suffix}"
        results = self.query_youtube(search_query)
        
        if not results:
            return self._get_graceful_fallback(skill_name, difficulty)
            
        best_resource = self.rank_resources(results)
        best_resource["difficulty"] = difficulty
        best_resource["skill_name"] = skill_name
        return best_resource

    def query_youtube(self, search_query: str) -> List[Dict[str, Any]]:
        """Makes an HTTP request to the YouTube Data API."""
        if not self.api_key:
            logger.warning("YOUTUBE_API_KEY is not set. Using graceful fallback.")
            return []

        self._api_calls_made += 1
        url = "https://www.googleapis.com/youtube/v3/search"
        params = {
            "part": "snippet",
            "q": search_query,
            "type": "video",
            "maxResults": "10",
            "key": self.api_key,
            "relevanceLanguage": "en"
        }
        query_string = urllib.parse.urlencode(params)
        full_url = f"{url}?{query_string}"

        try:
            req = urllib.request.Request(full_url, headers={"User-Agent": "CareerFitAI/1.0"})
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode('utf-8'))
                return data.get("items", [])
        except Exception as e:
            logger.error("YouTube API request failed: %s", e)
            return []

    def rank_resources(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Ranks search results based on preferred channels and title completeness.
        A real production system would also query the 'videos' endpoint for viewCount/likeCount,
        but to save API quota, we rely on search ranking + channel heuristics.
        """
        best_score = -1
        best_video = None

        for item in items:
            snippet = item.get("snippet", {})
            title = snippet.get("title", "")
            channel = snippet.get("channelTitle", "")
            video_id = item.get("id", {}).get("videoId", "")
            
            if not video_id:
                continue

            score = 0
            channel_lower = channel.lower().strip()
            title_lower = title.lower()

            # Boost preferred channels significantly
            if any(pref in channel_lower for pref in PREFERRED_CHANNELS):
                score += 50
                
            # Boost for course completeness keywords
            if "course" in title_lower or "full" in title_lower or "complete" in title_lower:
                score += 20
                
            # Deduct for likely irrelevant/short videos
            if "short" in title_lower or "minute" in title_lower:
                score -= 10

            if score > best_score:
                best_score = score
                best_video = {
                    "title": title,
                    "url": f"https://www.youtube.com/watch?v={video_id}",
                    "channel": channel,
                    "duration": "Varies",  # Requires videos endpoint to get exact ISO duration
                    "views": "N/A"         # Requires videos endpoint
                }

        # Fallback to the first result if no heuristic fired
        if not best_video and items:
            first_item = items[0]
            vid_id = first_item.get("id", {}).get("videoId", "")
            best_video = {
                "title": first_item.get("snippet", {}).get("title", ""),
                "url": f"https://www.youtube.com/watch?v={vid_id}" if vid_id else "",
                "channel": first_item.get("snippet", {}).get("channelTitle", ""),
                "duration": "Varies",
                "views": "N/A"
            }

        return best_video or self._get_graceful_fallback("Unknown", "unknown")

    def _get_graceful_fallback(self, skill_name: str, difficulty: str) -> Dict[str, str]:
        """Returns a generic fallback resource if API fails or cache misses without API key."""
        return {
            "skill_name": skill_name,
            "difficulty": difficulty,
            "title": f"Learn {skill_name} - {difficulty.capitalize()} Guide",
            "url": f"https://www.youtube.com/results?search_query={urllib.parse.quote(skill_name + ' ' + difficulty)}",
            "channel": "CareerFit Recommendations",
            "duration": "Varies",
            "views": "N/A"
        }

    # Helper getters for testing metrics
    def get_metrics(self):
        return {
            "cache_hits": self._cache_hits,
            "cache_misses": self._cache_misses,
            "api_calls_made": self._api_calls_made
        }
