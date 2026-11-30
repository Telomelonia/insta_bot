"""
Instagram Data Parser Module

This module handles parsing and processing of Instagram data exports.
"""

import os
import re
import zipfile
import logging
from datetime import datetime, timedelta
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# If your oldest follower is this much newer than the oldest account you
# follow, the export was almost certainly made with a limited date range.
PARTIAL_EXPORT_GAP = timedelta(days=90)


def parse_timestamp(text):
    """Parse an export timestamp like "Nov 30, 2025 6:03 am". Returns None if unparseable."""
    try:
        return datetime.strptime(text.strip().upper(), "%b %d, %Y %I:%M %p")
    except (ValueError, AttributeError):
        return None


def export_date_from_filename(path):
    """Instagram names exports like instagram-<user>-2025-11-29-<id>.zip; return that date."""
    match = re.search(r"(\d{4})-(\d{2})-(\d{2})", os.path.basename(path))
    if not match:
        return None
    try:
        return datetime(*map(int, match.groups())).date()
    except ValueError:
        return None

class InstagramDataParser:
    """
    Parser for Instagram data exports.
    
    This class handles extracting and parsing HTML files from Instagram's
    data exports to collect information about followers, following,
    and follow requests.
    """
    
    def __init__(self):
        """Initialize the parser with empty data structures."""
        self.reset()

    def reset(self):
        """Clear parsed data. The tab views hold a reference to this object, so it is reused."""
        self.follow_requests = []
        self.followers = []
        self.following = []
        self.non_followers = []  # People you follow who don't follow you back
        self.pending_sent_requests = []  # People you've requested to follow
    
    def extract_zip(self, zip_path, extract_dir):
        """
        Extract Instagram data zip file.
        
        Args:
            zip_path (str): Path to the Instagram data zip file
            extract_dir (str): Directory to extract files to
            
        Returns:
            bool: True if extraction succeeded, False otherwise
        """
        try:
            logger.info(f"Extracting {zip_path} to {extract_dir}")
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
            return True
        except Exception as e:
            logger.error(f"Error extracting zip: {e}", exc_info=True)
            return False
    
    def parse_html_file(self, file_path):
        """
        Parse an export HTML file and extract username data.

        Handles every layout Instagram has used so far:
          - link text is the username (followers; following before 2026)
          - username in an <h2>, link text is the full URL (following, 2026+)
          - Name/Username table with no link (follow requests, 2026+)

        Args:
            file_path (str): Path to the HTML file to parse

        Returns:
            list: List of dicts with "username", "url" and "timestamp"
        """
        try:
            logger.info(f"Parsing HTML file: {file_path}")
            with open(file_path, 'r', encoding='utf-8') as file:
                soup = BeautifulSoup(file.read(), 'html.parser')

            # The table layout nests an identical block inside the outer one,
            # so only take outermost entry blocks to avoid double counting.
            blocks = [b for b in soup.select("div._a6-g")
                      if b.find_parent("div", class_="_a6-g") is None]

            results = []
            seen = set()
            for block in blocks:
                username = self._block_username(block)
                if not username or username.lower() in seen:
                    continue
                seen.add(username.lower())
                results.append({
                    "username": username,
                    "url": f"https://www.instagram.com/{username}/",
                    "timestamp": self._block_timestamp(block),
                })

            logger.info(f"Found {len(results)} users in {file_path}")
            return results
        except Exception as e:
            logger.error(f"Error parsing HTML file {file_path}: {e}", exc_info=True)
            return []

    @staticmethod
    def _username_from_url(href):
        if "instagram.com/" not in href:
            return ""
        path = href.split("instagram.com/", 1)[1].split("?")[0].strip("/")
        if path.startswith("_u/"):
            path = path[3:]
        return path.split("/")[0]

    def _block_username(self, block):
        for label in block.select("td._a6_q"):
            if label.get_text(strip=True).lower() == "username":
                value = label.find_next_sibling("td")
                if value:
                    return value.get_text(strip=True)

        heading = block.find("h2")
        if heading and heading.get_text(strip=True):
            return heading.get_text(strip=True)

        link = block.find("a", href=True)
        if link:
            text = link.get_text(strip=True)
            if text and "instagram.com/" not in text:
                return text
            return self._username_from_url(link["href"])
        return ""

    @staticmethod
    def _block_timestamp(block):
        footer = block.select_one("div._a6-o")
        if footer:
            return footer.get_text(strip=True)
        link = block.find("a")
        if link and link.parent:
            date_div = link.parent.find_next_sibling("div")
            if date_div:
                return date_div.get_text(strip=True)
        return ""

    def _parse_files(self, file_paths):
        """Parse one path or a list of paths (e.g. followers_1.html, followers_2.html)."""
        if isinstance(file_paths, (str, os.PathLike)):
            file_paths = [file_paths]
        results, seen = [], set()
        for path in file_paths:
            for user in self.parse_html_file(path):
                if user["username"].lower() not in seen:
                    seen.add(user["username"].lower())
                    results.append(user)
        return results

    def parse_follow_requests(self, file_path):
        """
        Parse follow requests HTML file.
        
        Args:
            file_path (str): Path to the follow requests HTML file
            
        Returns:
            list: List of follow requests
        """
        self.follow_requests = self.parse_html_file(file_path)
        return self.follow_requests
    
    def parse_pending_sent_requests(self, file_path):
        """
        Parse pending follow requests you've sent HTML file.
        
        Args:
            file_path (str): Path to the pending follow requests HTML file
            
        Returns:
            list: List of pending follow requests you've sent
        """
        self.pending_sent_requests = self.parse_html_file(file_path)
        return self.pending_sent_requests
        
    def parse_followers(self, file_path):
        """
        Parse followers HTML file.
        
        Args:
            file_path (str): Path to the followers HTML file
            
        Returns:
            list: List of followers
        """
        self.followers = self._parse_files(file_path)
        return self.followers
    
    def parse_following(self, file_path):
        """
        Parse following HTML file.
        
        Args:
            file_path (str): Path to the following HTML file
            
        Returns:
            list: List of users you follow
        """
        self.following = self._parse_files(file_path)
        return self.following
    
    def find_non_followers(self):
        """
        Find people you follow who don't follow you back.
        
        Returns:
            list: List of non-followers
        """
        follower_usernames = {follower["username"].lower() for follower in self.followers}
        
        # Find users you follow who aren't in your followers list
        self.non_followers = [
            user for user in self.following 
            if user["username"].lower() not in follower_usernames
        ]
        
        logger.info(f"Found {len(self.non_followers)} non-followers")
        return self.non_followers

    def merge_followers(self, extra_followers):
        """Add followers from another export (e.g. an earlier all-time one), skipping duplicates."""
        known = {f["username"].lower() for f in self.followers}
        for user in extra_followers:
            if user["username"].lower() not in known:
                known.add(user["username"].lower())
                self.followers.append(user)

    @staticmethod
    def _oldest(users):
        dates = [d for d in (parse_timestamp(u["timestamp"]) for u in users) if d]
        return min(dates) if dates else None

    def oldest_follower_date(self):
        return self._oldest(self.followers)

    def looks_partial(self):
        """True when followers start far later than following, i.e. a limited date range export."""
        oldest_follower = self._oldest(self.followers)
        oldest_following = self._oldest(self.following)
        if not oldest_follower or not oldest_following:
            return False
        return oldest_follower - oldest_following > PARTIAL_EXPORT_GAP
