# Nuzik - Audio Processing Toolkit

A comprehensive Python toolkit for audio processing including YouTube audio downloading and high-quality audio source separation.

## Features

### YouTube Audio Downloader
- Download audio from YouTube videos in various formats (MP3, M4A, WAV, FLAC, OGG)
- Configurable audio quality (128, 192, 256, 320 kbps, or best available)
- Automatic file naming based on video title
- Organized output to specified directories
- Command-line interface with helpful options

### Audio Source Separation
- **State-of-the-art AI separation** using Facebook's Demucs model
- Separate audio into **vocals, drums, bass, and other instruments**
- **GPU acceleration** support (CUDA, Apple Silicon MPS)
- Multiple quality models available (htdemucs, mdx, etc.)
- Extract vocals-only or instrumental-only tracks
- High-quality output with minimal artifacts

## Prerequisites

- Python 3.8 or higher (3.9+ recommended for optimal performance)
- FFmpeg (required for audio conversion)
- CUDA-compatible GPU (optional, for faster audio separation)
- At least 4GB RAM (8GB+ recommended for large audio files)

### Installing FFmpeg

**macOS (using Homebrew):**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install ffmpeg
```

**Windows:**
Download from [https://ffmpeg.org/download.html](https://ffmpeg.org/download.html)

## Installation

1. Clone or download this repository
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### YouTube Audio Downloader

**Basic Usage:**
```bash
python youtube_audio_downloader.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

**Advanced Usage:**
```bash
python youtube_audio_downloader.py "https://www.youtube.com/watch?v=VIDEO_ID" \
    --output "./music" \
    --format m4a \
    --quality 256
```

### Audio Source Separation

**Separate into all components (vocals, drums, bass, other):**
```bash
python audio_separator.py "song.mp3"
```

**Extract only vocals:**
```bash
python audio_separator.py "song.mp3" --vocals-only
```

**Extract only instrumental:**
```bash
python audio_separator.py "song.mp3" --instrumental-only
```

**Use high-quality model with custom output:**
```bash
python audio_separator.py "song.mp3" -o "./separated" -m htdemucs_ft
```

**Force CPU usage (if GPU issues):**
```bash
python audio_separator.py "song.mp3" --device cpu
```

### Command Line Options

#### YouTube Downloader Options
- `url` (required): YouTube video URL
- `-o, --output`: Output directory (default: `./downloads`)
- `-f, --format`: Audio format - mp3, m4a, wav, flac, ogg (default: `mp3`)
- `-q, --quality`: Audio quality - 128, 192, 256, 320, best (default: `192`)

#### Audio Separator Options
- `input_file` (required): Path to audio file to separate
- `-o, --output`: Output directory (default: `./separated_audio`)
- `-m, --model`: Demucs model - htdemucs, htdemucs_ft, mdx, mdx_extra (default: `htdemucs`)
- `--vocals-only`: Extract only vocals track
- `--instrumental-only`: Extract only instrumental track
- `--device`: Processing device - auto, cpu, cuda, mps (default: `auto`)
- `--sample-rate`: Output sample rate (default: `44100`)

### Examples

#### YouTube Download Examples

**Download as MP3 with default settings:**
```bash
python youtube_audio_downloader.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

**Download as high-quality M4A to a specific folder:**
```bash
python youtube_audio_downloader.py "https://youtu.be/dQw4w9WgXcQ" -o "./music" -f m4a -q 320
```

**Download as FLAC with best available quality:**
```bash
python youtube_audio_downloader.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ" -f flac -q best
```

#### Audio Separation Examples

**Complete workflow - Download and separate:**
```bash
# 1. Download audio from YouTube
python youtube_audio_downloader.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ" -o "./downloads"

# 2. Separate the downloaded audio
python audio_separator.py "./downloads/Never Gonna Give You Up.mp3" -o "./separated"
```

**Extract karaoke track (instrumental only):**
```bash
python audio_separator.py "song.mp3" --instrumental-only -o "./karaoke"
```

**Extract acapella (vocals only):**
```bash
python audio_separator.py "song.mp3" --vocals-only -o "./acapella"
```

**High-quality separation with fine-tuned model:**
```bash
python audio_separator.py "song.mp3" -m htdemucs_ft -o "./high_quality_separation"
```

## Supported URL Formats

- `https://www.youtube.com/watch?v=VIDEO_ID`
- `https://youtu.be/VIDEO_ID`
- `https://music.youtube.com/watch?v=VIDEO_ID`
- `https://m.youtube.com/watch?v=VIDEO_ID`

## Output

Downloaded audio files will be saved with the video title as the filename in the specified output directory. If no output directory is specified, files will be saved to `./downloads/`.

## Error Handling

The script includes error handling for:
- Invalid YouTube URLs
- Network connection issues
- Missing dependencies
- Download failures

## Legal Notice

Please respect copyright laws and YouTube's Terms of Service. Only download content that you have permission to download or that is available under appropriate licenses.

## Dependencies

### Core Dependencies
- `yt-dlp`: Modern YouTube downloader with additional features
- `FFmpeg`: Required for audio format conversion

### Audio Separation Dependencies
- `torch`: PyTorch deep learning framework
- `torchaudio`: Audio processing for PyTorch
- `demucs`: State-of-the-art music source separation
- `librosa`: Audio analysis and processing
- `soundfile`: Audio file I/O

## Models and Quality

### Available Demucs Models

1. **htdemucs** (default): Hybrid Transformer Demucs - Best overall quality
2. **htdemucs_ft**: Fine-tuned version for specific music types
3. **mdx**: MDX model - Good balance of speed and quality
4. **mdx_extra**: Enhanced MDX with extra processing

### Performance Notes

- **GPU Acceleration**: Highly recommended for faster processing
  - CUDA (NVIDIA GPUs): 5-10x faster than CPU
  - Apple Silicon (M1/M2): 3-5x faster than CPU
- **Processing Time**: Approximately 1-2 minutes per song on GPU, 5-15 minutes on CPU
- **Memory Usage**: 4-8GB RAM depending on model and audio length
- **Output Quality**: Near-professional level separation with minimal artifacts

## Troubleshooting

### YouTube Downloader Issues

**"yt-dlp is not installed" error:**
```bash
pip install yt-dlp
```

**Audio conversion fails:**
Make sure FFmpeg is installed and available in your system PATH.

**Download fails with "Video unavailable":**
The video might be private, deleted, or restricted in your region.

### Audio Separation Issues

**"torch is not installed" or similar dependency errors:**
```bash
pip install torch torchaudio demucs librosa soundfile
```

**CUDA out of memory errors:**
```bash
# Use CPU instead
python audio_separator.py "song.mp3" --device cpu

# Or use a lighter model
python audio_separator.py "song.mp3" -m mdx
```

**Slow processing on Mac:**
```bash
# Ensure you're using the correct PyTorch for Apple Silicon
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
```

**Poor separation quality:**
- Try the fine-tuned model: `python audio_separator.py "song.mp3" -m htdemucs_ft`
- Ensure input audio is high quality (not heavily compressed)
- Some songs with complex arrangements may have limitations

**Model download fails:**
Models are downloaded automatically on first use. Ensure stable internet connection and sufficient disk space (~1-2GB per model).
