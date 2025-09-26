#!/usr/bin/env python3
"""
Nuzik Main Pipeline

Complete workflow: YouTube download → Audio separation → Play vocals
Uses existing youtube_audio_downloader.py and audio_separator.py modules
"""

import os
import sys
import argparse
import tempfile
import csv
import time
from pathlib import Path

# Import existing modules
from youtube_audio_downloader import download_youtube_audio, validate_youtube_url
from audio_separator import AudioSeparator

try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

try:
    import playsound
    PLAYSOUND_AVAILABLE = True
except ImportError:
    PLAYSOUND_AVAILABLE = False


def play_audio(file_path):
    """
    Play audio file using available audio library.
    
    Args:
        file_path (str): Path to audio file to play
    """
    file_path = str(file_path)
    
    if not os.path.exists(file_path):
        print(f"❌ Audio file not found: {file_path}")
        return False
    
    print(f"🎵 Playing: {os.path.basename(file_path)}")
    print("   Press Ctrl+C to stop playback")
    
    # Try pygame first (better control)
    if PYGAME_AVAILABLE:
        try:
            pygame.mixer.music.load(file_path)
            pygame.mixer.music.play()
            
            # Wait for playback to finish
            while pygame.mixer.music.get_busy():
                pygame.time.wait(100)
            
            print("✅ Playback completed")
            return True
            
        except Exception as e:
            print(f"⚠️  Pygame playback failed: {e}")
    
    # Fallback to playsound
    if PLAYSOUND_AVAILABLE:
        try:
            playsound.playsound(file_path)
            print("✅ Playback completed")
            return True
            
        except Exception as e:
            print(f"⚠️  Playsound playback failed: {e}")
    
    # Fallback to system command
    try:
        import platform
        system = platform.system()
        
        if system == "Darwin":  # macOS
            os.system(f'afplay "{file_path}"')
        elif system == "Linux":
            os.system(f'aplay "{file_path}" 2>/dev/null || paplay "{file_path}" 2>/dev/null')
        elif system == "Windows":
            os.system(f'start "" "{file_path}"')
        else:
            print("❌ No audio playback method available for this system")
            return False
            
        print("✅ Playback completed")
        return True
        
    except Exception as e:
        print(f"❌ System audio playback failed: {e}")
        return False


def run_pipeline(youtube_url, output_base_dir="./pipeline_output", 
                audio_format="mp3", audio_quality="192", 
                separation_model="htdemucs", device="auto",
                play_vocals=True, keep_files=True):
    """
    Run the complete pipeline: Download → Separate → Play vocals
    
    Args:
        youtube_url (str): YouTube video URL
        output_base_dir (str): Base directory for all outputs
        audio_format (str): Audio format for download
        audio_quality (str): Audio quality for download
        separation_model (str): Demucs model for separation
        device (str): Device for separation processing
        play_vocals (bool): Whether to play vocals after separation
        keep_files (bool): Whether to keep intermediate files
        
    Returns:
        dict: Paths to generated files
    """
    # Create output directories
    base_path = Path(output_base_dir)
    download_dir = base_path / "downloads"
    separated_dir = base_path / "separated"
    
    download_dir.mkdir(parents=True, exist_ok=True)
    separated_dir.mkdir(parents=True, exist_ok=True)
    
    print("🎬 Starting Nuzik Pipeline...")
    print(f"📂 Output directory: {base_path.absolute()}")
    
    # Step 1: Download audio from YouTube
    print("\n📥 Step 1: Downloading audio from YouTube...")
    success = download_youtube_audio(
        url=youtube_url,
        output_dir=str(download_dir),
        audio_format=audio_format,
        audio_quality=audio_quality
    )
    
    if not success:
        print("❌ Pipeline failed at download step")
        return {}
    
    # Find the downloaded file
    downloaded_files = list(download_dir.glob(f"*.{audio_format}"))
    if not downloaded_files:
        print("❌ No downloaded file found")
        return {}
    
    downloaded_file = downloaded_files[0]  # Take the first/latest file
    print(f"✅ Downloaded: {downloaded_file.name}")
    
    # Step 2: Separate audio into stems
    print("\n🎵 Step 2: Separating audio sources...")
    try:
        separator = AudioSeparator(model_name=separation_model, device=device)
        
        separated_files = separator.separate_audio(
            input_path=str(downloaded_file),
            output_dir=str(separated_dir),
            extract_vocals_only=False,  # Get all stems
            extract_instrumentals_only=False
        )
        
        if not separated_files:
            print("❌ Pipeline failed at separation step")
            return {}
            
        print("✅ Audio separation completed!")
        
    except Exception as e:
        print(f"❌ Separation failed: {e}")
        return {}
    
    # Step 3: Play vocals (if requested)
    vocals_path = separated_files.get("vocals")
    if play_vocals and vocals_path:
        print("\n🎤 Step 3: Playing extracted vocals...")
        try:
            play_audio(vocals_path)
        except KeyboardInterrupt:
            print("\n⏹️  Playback stopped by user")
        except Exception as e:
            print(f"⚠️  Playback error: {e}")
    
    # Cleanup if requested
    if not keep_files:
        print("\n🧹 Cleaning up intermediate files...")
        try:
            downloaded_file.unlink()
            print(f"🗑️  Removed: {downloaded_file.name}")
        except Exception as e:
            print(f"⚠️  Cleanup warning: {e}")
    
    # Return all generated file paths
    result_files = {
        "downloaded_audio": str(downloaded_file),
        "separated_files": separated_files,
        "vocals_file": vocals_path
    }
    
    print(f"\n🎉 Pipeline completed successfully!")
    print(f"📁 Results saved in: {base_path.absolute()}")
    
    return result_files


def read_csv_urls(csv_file_path):
    """
    Read YouTube URLs from CSV file.
    
    Args:
        csv_file_path (str): Path to CSV file
        
    Returns:
        list: List of dictionaries with URL and optional metadata
    """
    urls = []
    csv_path = Path(csv_file_path)
    
    if not csv_path.exists():
        print(f"❌ CSV file not found: {csv_file_path}")
        return urls
    
    try:
        with open(csv_path, 'r', encoding='utf-8') as file:
            # Try to detect if file has headers
            sample = file.read(1024)
            file.seek(0)
            
            # Check if first line looks like a header
            sniffer = csv.Sniffer()
            has_header = sniffer.has_header(sample)
            
            reader = csv.DictReader(file) if has_header else csv.reader(file)
            
            for i, row in enumerate(reader, 1):
                try:
                    if isinstance(row, dict):
                        # CSV with headers
                        url = None
                        for key in ['url', 'youtube_url', 'link', 'youtube_link']:
                            if key in row and row[key].strip():
                                url = row[key].strip()
                                break
                        
                        if not url:
                            # Take first non-empty column
                            url = next((v.strip() for v in row.values() if v.strip()), None)
                        
                        if url and validate_youtube_url(url):
                            entry = {'url': url, 'row': i}
                            # Add other metadata if available
                            for key, value in row.items():
                                if key not in ['url', 'youtube_url', 'link', 'youtube_link'] and value.strip():
                                    entry[key] = value.strip()
                            urls.append(entry)
                        elif url:
                            print(f"⚠️  Row {i}: Invalid YouTube URL: {url}")
                    else:
                        # CSV without headers (list format)
                        if row and len(row) > 0:
                            url = row[0].strip()
                            if validate_youtube_url(url):
                                entry = {'url': url, 'row': i}
                                # Add additional columns as metadata
                                if len(row) > 1:
                                    entry['title'] = row[1].strip() if len(row) > 1 else ''
                                    entry['artist'] = row[2].strip() if len(row) > 2 else ''
                                urls.append(entry)
                            elif url:
                                print(f"⚠️  Row {i}: Invalid YouTube URL: {url}")
                                
                except Exception as e:
                    print(f"⚠️  Error processing row {i}: {e}")
                    continue
                    
    except Exception as e:
        print(f"❌ Error reading CSV file: {e}")
        return []
    
    print(f"📊 Found {len(urls)} valid YouTube URLs in CSV")
    return urls


def process_csv_batch(csv_file_path, output_base_dir="./batch_output", 
                     audio_format="mp3", audio_quality="192", 
                     separation_model="htdemucs", device="auto",
                     play_vocals=True, keep_files=True, 
                     pause_between_tracks=3):
    """
    Process multiple YouTube URLs from CSV file.
    
    Args:
        csv_file_path (str): Path to CSV file with YouTube URLs
        output_base_dir (str): Base directory for all outputs
        audio_format (str): Audio format for download
        audio_quality (str): Audio quality for download
        separation_model (str): Demucs model for separation
        device (str): Device for separation processing
        play_vocals (bool): Whether to play vocals after each separation
        keep_files (bool): Whether to keep intermediate files
        pause_between_tracks (int): Seconds to pause between tracks
        
    Returns:
        list: Results for each processed URL
    """
    # Read URLs from CSV
    url_entries = read_csv_urls(csv_file_path)
    if not url_entries:
        print("❌ No valid URLs found in CSV file")
        return []
    
    # Create base output directory
    base_path = Path(output_base_dir)
    base_path.mkdir(parents=True, exist_ok=True)
    
    print(f"\n🎬 Starting Batch Processing Pipeline...")
    print(f"📊 Processing {len(url_entries)} URLs")
    print(f"📂 Output directory: {base_path.absolute()}")
    
    results = []
    failed_count = 0
    
    for i, entry in enumerate(url_entries, 1):
        url = entry['url']
        row_num = entry.get('row', i)
        title = entry.get('title', f'Track_{i}')
        
        print(f"\n{'='*60}")
        print(f"🎵 Processing {i}/{len(url_entries)}: {title}")
        print(f"🔗 URL: {url}")
        print(f"{'='*60}")
        
        try:
            # Create unique output directory for this track
            track_output = base_path / f"track_{i:03d}_{title.replace(' ', '_')[:20]}"
            
            # Process this URL
            result = run_pipeline(
                youtube_url=url,
                output_base_dir=str(track_output),
                audio_format=audio_format,
                audio_quality=audio_quality,
                separation_model=separation_model,
                device=device,
                play_vocals=play_vocals,
                keep_files=keep_files
            )
            
            if result:
                result['entry_info'] = entry
                result['track_number'] = i
                results.append(result)
                print(f"✅ Track {i} completed successfully!")
                
                # Pause between tracks (except for the last one)
                if play_vocals and i < len(url_entries) and pause_between_tracks > 0:
                    print(f"⏳ Pausing {pause_between_tracks} seconds before next track...")
                    time.sleep(pause_between_tracks)
                    
            else:
                failed_count += 1
                print(f"❌ Track {i} failed!")
                results.append({
                    'entry_info': entry,
                    'track_number': i,
                    'error': 'Pipeline failed'
                })
                
        except KeyboardInterrupt:
            print(f"\n⏹️  Batch processing stopped by user at track {i}")
            break
        except Exception as e:
            failed_count += 1
            print(f"❌ Track {i} error: {e}")
            results.append({
                'entry_info': entry,
                'track_number': i,
                'error': str(e)
            })
            continue
    
    # Summary
    successful_count = len(results) - failed_count
    print(f"\n🏁 Batch Processing Complete!")
    print(f"✅ Successful: {successful_count}")
    print(f"❌ Failed: {failed_count}")
    print(f"📊 Total: {len(results)}")
    
    return results


def main():
    """Main function to handle command line arguments."""
    parser = argparse.ArgumentParser(
        description="Complete YouTube to vocals pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage - single URL
  python main.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
  
  # Process CSV file with multiple URLs
  python main.py --csv list.csv
  
  # Batch process with custom settings
  python main.py --csv list.csv -o "./my_batch" -q 320 -m htdemucs_ft
  
  # Process CSV but don't play (silent batch)
  python main.py --csv list.csv --no-play
  
  # Process with longer pause between tracks
  python main.py --csv list.csv --pause 10
        """
    )
    
    parser.add_argument(
        'youtube_url',
        nargs='?',
        help='YouTube video URL to process (not needed if using --csv)'
    )
    
    parser.add_argument(
        '--csv',
        help='Path to CSV file containing YouTube URLs for batch processing'
    )
    
    parser.add_argument(
        '-o', '--output',
        default='./pipeline_output',
        help='Base output directory (default: ./pipeline_output)'
    )
    
    parser.add_argument(
        '-f', '--format',
        default='mp3',
        choices=['mp3', 'm4a', 'wav', 'flac'],
        help='Audio format for download (default: mp3)'
    )
    
    parser.add_argument(
        '-q', '--quality',
        default='192',
        choices=['128', '192', '256', '320', 'best'],
        help='Audio quality for download (default: 192)'
    )
    
    parser.add_argument(
        '-m', '--model',
        default='htdemucs',
        choices=['htdemucs', 'htdemucs_ft', 'mdx', 'mdx_extra'],
        help='Demucs separation model (default: htdemucs)'
    )
    
    parser.add_argument(
        '--device',
        default='auto',
        choices=['auto', 'cpu', 'cuda', 'mps'],
        help='Processing device (default: auto)'
    )
    
    parser.add_argument(
        '--no-play',
        action='store_true',
        help='Skip playing the vocals after separation'
    )
    
    parser.add_argument(
        '--clean',
        action='store_true',
        help='Remove intermediate files after processing'
    )
    
    parser.add_argument(
        '--pause',
        type=int,
        default=3,
        help='Seconds to pause between tracks in batch mode (default: 3)'
    )
    
    args = parser.parse_args()
    
    # Validate arguments
    if not args.csv and not args.youtube_url:
        print("❌ Error: Must provide either a YouTube URL or --csv file")
        print("Use --help for usage examples")
        sys.exit(1)
    
    # Validate YouTube URL (only if not using CSV)
    if args.youtube_url and not validate_youtube_url(args.youtube_url):
        print("❌ Error: Invalid YouTube URL")
        print("Supported formats:")
        print("  - https://www.youtube.com/watch?v=VIDEO_ID")
        print("  - https://youtu.be/VIDEO_ID")
        sys.exit(1)
    
    # Check audio playback availability if needed
    if not args.no_play and not (PYGAME_AVAILABLE or PLAYSOUND_AVAILABLE):
        print("⚠️  Warning: No audio playback libraries available")
        print("Install with: pip install pygame playsound")
        print("Continuing without playback...")
        args.no_play = True
    
    # Run the appropriate pipeline
    try:
        if args.csv:
            # Batch processing mode
            results = process_csv_batch(
                csv_file_path=args.csv,
                output_base_dir=args.output,
                audio_format=args.format,
                audio_quality=args.quality,
                separation_model=args.model,
                device=args.device,
                play_vocals=not args.no_play,
                keep_files=not args.clean,
                pause_between_tracks=args.pause
            )
            
            if results:
                successful_results = [r for r in results if 'error' not in r]
                print(f"\n📋 Batch Results Summary:")
                print(f"✅ Successfully processed {len(successful_results)} tracks")
                
                for result in successful_results:
                    track_num = result.get('track_number', 'Unknown')
                    entry_info = result.get('entry_info', {})
                    title = entry_info.get('title', f'Track_{track_num}')
                    print(f"  🎵 Track {track_num}: {title}")
            else:
                print("❌ Batch processing failed!")
                sys.exit(1)
        else:
            # Single URL processing mode
            result_files = run_pipeline(
                youtube_url=args.youtube_url,
                output_base_dir=args.output,
                audio_format=args.format,
                audio_quality=args.quality,
                separation_model=args.model,
                device=args.device,
                play_vocals=not args.no_play,
                keep_files=not args.clean
            )
            
            if result_files:
                print("\n📋 Generated Files:")
                if "vocals_file" in result_files and result_files["vocals_file"]:
                    print(f"  🎤 Vocals: {os.path.basename(result_files['vocals_file'])}")
                
                separated = result_files.get("separated_files", {})
                for stem, path in separated.items():
                    if stem != "vocals":  # Already showed vocals above
                        print(f"  🎵 {stem.title()}: {os.path.basename(path)}")
            else:
                print("❌ Pipeline failed!")
                sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n⏹️  Pipeline stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Pipeline error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
