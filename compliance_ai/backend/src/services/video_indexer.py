"""
Azure Video Indexer service for video processing.

Handles video download, upload, and content extraction using Azure Video Indexer API.
"""

import os
import time
import logging
import requests
import yt_dlp
from azure.identity import DefaultAzureCredential

logger = logging.getLogger(__name__)


class VideoIndexerService:
    """Service for interacting with Azure Video Indexer."""

    def __init__(self):
        """Initialize with Azure credentials and configuration."""
        self.account_id = os.getenv("AZURE_VI_ACCOUNT_ID")
        self.location = os.getenv("AZURE_VI_LOCATION")
        self.subscription_id = os.getenv("AZURE_SUBSCRIPTION_ID")
        self.resource_group = os.getenv("AZURE_RESOURCE_GROUP")
        self.vi_name = os.getenv("AZURE_VI_NAME", "compliance-ai-service")
        self.credential = DefaultAzureCredential()

    def get_access_token(self) -> str:
        """Retrieve Azure Resource Manager access token."""
        try:
            token = self.credential.get_token("https://management.azure.com/.default")
            return token.token
        except Exception as e:
            logger.error(f"Failed to acquire ARM token: {e}")
            raise

    def get_account_token(self, arm_token: str) -> str:
        """Exchange ARM token for Video Indexer account token."""
        url = (
            f"https://management.azure.com/subscriptions/{self.subscription_id}"
            f"/resourceGroups/{self.resource_group}"
            f"/providers/Microsoft.VideoIndexer/accounts/{self.vi_name}"
            f"/generateAccessToken?api-version=2024-01-01"
        )
        headers = {"Authorization": f"Bearer {arm_token}"}
        payload = {"permissionType": "Contributor", "scope": "Account"}

        response = requests.post(url, headers=headers, json=payload)
        if response.status_code != 200:
            raise Exception(f"Failed to get Video Indexer token: {response.text}")

        return response.json().get("accessToken")

    def download_youtube_video(self, url: str, output_path: str = "temp_video.mp4") -> str:
        """
        Download a YouTube video to local storage.

        Args:
            url: YouTube video URL
            output_path: Local file path for downloaded video

        Returns:
            Path to downloaded video file
        """
        logger.info(f"Downloading video: {url}")

        config = {
            "format": "best",
            "outtmpl": output_path,
            "quiet": False,
            "no_warnings": False,
            "extractor_args": {
                "youtube": {"player_client": ["android", "web"]}
            },
            "http_headers": {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        }

        try:
            with yt_dlp.YoutubeDL(config) as downloader:
                downloader.download([url])
            logger.info("Download complete")
            return output_path
        except Exception as e:
            raise Exception(f"YouTube download failed: {str(e)}")

    def upload_video(self, video_path: str, video_name: str) -> str:
        """
        Upload video file to Azure Video Indexer.

        Args:
            video_path: Local path to video file
            video_name: Name for the video in Azure

        Returns:
            Azure Video Indexer video ID
        """
        arm_token = self.get_access_token()
        vi_token = self.get_account_token(arm_token)

        upload_url = (
            f"https://api.videoindexer.ai/{self.location}"
            f"/Accounts/{self.account_id}/Videos"
        )

        params = {
            "accessToken": vi_token,
            "name": video_name,
            "privacy": "Private",
            "indexingPreset": "Default",
        }

        logger.info(f"Uploading {video_path} to Azure Video Indexer")

        with open(video_path, "rb") as video_file:
            response = requests.post(upload_url, params=params, files={"file": video_file})

        if response.status_code != 200:
            raise Exception(f"Azure upload failed: {response.text}")

        return response.json().get("id")

    def wait_for_processing(self, video_id: str, poll_interval: int = 30) -> dict:
        """
        Poll Azure Video Indexer until processing completes.

        Args:
            video_id: Azure Video Indexer video ID
            poll_interval: Seconds between status checks

        Returns:
            Video Indexer insights JSON

        Raises:
            Exception: If processing fails or video is quarantined
        """
        logger.info(f"Waiting for video {video_id} to process...")

        while True:
            arm_token = self.get_access_token()
            vi_token = self.get_account_token(arm_token)

            status_url = (
                f"https://api.videoindexer.ai/{self.location}"
                f"/Accounts/{self.account_id}/Videos/{video_id}/Index"
            )
            params = {"accessToken": vi_token}

            response = requests.get(status_url, params=params)
            data = response.json()
            state = data.get("state")

            if state == "Processed":
                return data
            elif state == "Failed":
                raise Exception("Video indexing failed in Azure")
            elif state == "Quarantined":
                raise Exception("Video quarantined (copyright/content policy)")

            logger.info(f"Status: {state} - waiting {poll_interval}s")
            time.sleep(poll_interval)

    def extract_data(self, insights: dict) -> dict:
        """
        Extract transcript and OCR data from Video Indexer response.

        Args:
            insights: Raw Video Indexer JSON response

        Returns:
            Dictionary with transcript, ocr_text, and video_metadata
        """
        transcript_lines = []
        ocr_lines = []

        for video in insights.get("videos", []):
            video_insights = video.get("insights", {})

            # Extract transcript
            for segment in video_insights.get("transcript", []):
                transcript_lines.append(segment.get("text"))

            # Extract OCR text
            for segment in video_insights.get("ocr", []):
                ocr_lines.append(segment.get("text"))

        return {
            "transcript": " ".join(transcript_lines),
            "ocr_text": ocr_lines,
            "video_metadata": {
                "duration": insights.get("summarizedInsights", {}).get("duration", {}).get("seconds"),
                "platform": "youtube",
            }
        }
