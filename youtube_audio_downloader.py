#!/usr/bin/env python3
"""
YouTube Audio Downloader Script

This script downloads audio from YouTube videos using yt-dlp.
It converts the audio to MP3 format and saves it to the current directory.
"""

import os
import sys
import argparse
from pathlib import Path

try:
    import yt_dlp
except ImportError:
    print("Error: yt-dlp is not installed. Please run: pip install yt-dlp")
    sys.exit(1)


def download_youtube_audio(url, output_dir="./downloads", audio_format="mp3", audio_quality="192"):
    """
    Download audio from a YouTube video.
    
    Args:
        url (str): YouTube video URL
        output_dir (str): Directory to save the audio file
        audio_format (str): Audio format (mp3, m4a, wav, etc.)
        audio_quality (str): Audio quality (128, 192, 256, 320, best)
    
    Returns:
        bool: True if successful, False otherwise
    """
    # Create output directory if it doesn't exist
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Configure yt-dlp options
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': audio_format,
            'preferredquality': audio_quality,
        }],
        'extractaudio': True,
        'audioformat': audio_format,
        'noplaylist': True,  # Only download single video, not playlist
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            print(f"Downloading audio from: {url}")
            ydl.download([url])
            print(f"✅ Download completed! Audio saved to: {output_dir}")
            return True
            
    except yt_dlp.DownloadError as e:
        print(f"❌ Download error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def validate_youtube_url(url):
    """
    Basic validation for YouTube URLs.
    
    Args:
        url (str): URL to validate
        
    Returns:
        bool: True if URL appears to be a valid YouTube URL
    """
    youtube_domains = [
        'youtube.com', 'www.youtube.com', 'youtu.be', 'www.youtu.be',
        'm.youtube.com', 'music.youtube.com'
    ]
    
    return any(domain in url.lower() for domain in youtube_domains)


def main():
    """Main function to handle command line arguments and execute download."""
    parser = argparse.ArgumentParser(
        description="Download audio from YouTube videos",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python youtube_audio_downloader.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
  python youtube_audio_downloader.py "https://youtu.be/dQw4w9WgXcQ" -o "./music" -f m4a -q 256
        """
    )
    
    parser.add_argument(
        'url',
        help='YouTube video URL to download audio from'
    )
    
    parser.add_argument(
        '-o', '--output',
        default='./downloads',
        help='Output directory for downloaded audio (default: ./downloads)'
    )
    
    parser.add_argument(
        '-f', '--format',
        default='mp3',
        choices=['mp3', 'm4a', 'wav', 'flac', 'ogg'],
        help='Audio format (default: mp3)'
    )
    
    parser.add_argument(
        '-q', '--quality',
        default='192',
        choices=['128', '192', '256', '320', 'best'],
        help='Audio quality in kbps (default: 192)'
    )
    
    args = parser.parse_args()
    
    # Validate URL
    if not validate_youtube_url(args.url):
        print("❌ Error: Please provide a valid YouTube URL")
        print("Supported formats:")
        print("  - https://www.youtube.com/watch?v=VIDEO_ID")
        print("  - https://youtu.be/VIDEO_ID")
        print("  - https://music.youtube.com/watch?v=VIDEO_ID")
        sys.exit(1)
    
    # Download audio
    success = download_youtube_audio(
        url=args.url,
        output_dir=args.output,
        audio_format=args.format,
        audio_quality=args.quality
    )
    
    if success:
        print("🎵 Audio download completed successfully!")
    else:
        print("❌ Audio download failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
