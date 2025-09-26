#!/usr/bin/env python3
"""
Audio Source Separation Script

This script separates audio tracks into individual components (vocals, drums, bass, other)
using Demucs, a state-of-the-art deep learning model for music source separation.
"""

import os
import sys
import argparse
import tempfile
import shutil
from pathlib import Path

try:
    import torch
    import torchaudio
    from demucs import pretrained
    from demucs.apply import apply_model
    from demucs.audio import save_audio
    import librosa
    import soundfile as sf
except ImportError as e:
    missing_package = str(e).split("'")[1] if "'" in str(e) else "required packages"
    print(f"Error: {missing_package} is not installed.")
    print("Please install required packages with:")
    print("pip install torch torchaudio demucs librosa soundfile")
    sys.exit(1)


class AudioSeparator:
    """High-quality audio source separation using Demucs."""
    
    def __init__(self, model_name="htdemucs", device="auto"):
        """
        Initialize the AudioSeparator.
        
        Args:
            model_name (str): Demucs model to use. Options:
                - 'htdemucs' (default): Hybrid Transformer Demucs (highest quality)
                - 'htdemucs_ft': Fine-tuned version
                - 'mdx': MDX model
                - 'mdx_extra': MDX with extra processing
            device (str): Device to use ('auto', 'cpu', 'cuda')
        """
        self.model_name = model_name
        
        # Automatically detect device
        if device == "auto":
            if torch.cuda.is_available():
                self.device = "cuda"
                print("🚀 Using GPU acceleration")
            elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                self.device = "mps"  # Apple Silicon
                print("🚀 Using Apple Silicon GPU acceleration")
            else:
                self.device = "cpu"
                print("💻 Using CPU (consider GPU for faster processing)")
        else:
            self.device = device
            
        # Load the model
        print(f"📦 Loading {model_name} model...")
        try:
            self.model = pretrained.get_model(model_name)
            self.model = self.model.to(self.device)
            self.model.eval()
            print("✅ Model loaded successfully!")
        except Exception as e:
            print(f"❌ Error loading model: {e}")
            sys.exit(1)
    
    def separate_audio(self, input_path, output_dir, extract_vocals_only=False, 
                      extract_instrumentals_only=False, sample_rate=44100):
        """
        Separate audio into individual stems.
        
        Args:
            input_path (str): Path to input audio file
            output_dir (str): Directory to save separated tracks
            extract_vocals_only (bool): Only extract vocals track
            extract_instrumentals_only (bool): Only extract instrumental (no vocals)
            sample_rate (int): Target sample rate for output files
            
        Returns:
            dict: Paths to separated audio files
        """
        input_path = Path(input_path)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        print(f"🎵 Processing: {input_path.name}")
        
        # Load audio
        try:
            # Use librosa for better format support
            audio, sr = librosa.load(str(input_path), sr=sample_rate, mono=False)
            
            # Ensure stereo
            if audio.ndim == 1:
                audio = audio[None, :]  # Add channel dimension
            elif audio.shape[0] > 2:
                audio = audio[:2]  # Take first 2 channels if more than stereo
            
            # Convert to torch tensor
            audio_tensor = torch.from_numpy(audio).float().to(self.device)
            
            # Add batch dimension if needed
            if audio_tensor.dim() == 2:
                audio_tensor = audio_tensor.unsqueeze(0)
                
        except Exception as e:
            print(f"❌ Error loading audio: {e}")
            return {}
        
        # Apply separation
        print("🔄 Separating audio sources...")
        try:
            with torch.no_grad():
                sources = apply_model(self.model, audio_tensor, device=self.device)[0]
            
            # Get stem names from model
            stem_names = self.model.sources
            
        except Exception as e:
            print(f"❌ Error during separation: {e}")
            return {}
        
        # Save separated tracks
        base_name = input_path.stem
        output_paths = {}
        
        try:
            for i, stem_name in enumerate(stem_names):
                stem_audio = sources[i].cpu().numpy()
                
                # Skip saving based on user preferences
                if extract_vocals_only and stem_name != "vocals":
                    continue
                if extract_instrumentals_only and stem_name == "vocals":
                    continue
                
                # Save individual stem
                output_path = output_dir / f"{base_name}_{stem_name}.wav"
                sf.write(str(output_path), stem_audio.T, sample_rate)
                output_paths[stem_name] = str(output_path)
                print(f"💾 Saved {stem_name}: {output_path.name}")
            
            # Create instrumental version (all stems except vocals)
            if not extract_vocals_only and "vocals" in stem_names:
                instrumental = torch.zeros_like(sources[0])
                for i, stem_name in enumerate(stem_names):
                    if stem_name != "vocals":
                        instrumental += sources[i]
                
                instrumental_path = output_dir / f"{base_name}_instrumental.wav"
                sf.write(str(instrumental_path), instrumental.cpu().numpy().T, sample_rate)
                output_paths["instrumental"] = str(instrumental_path)
                print(f"💾 Saved instrumental: {instrumental_path.name}")
                
        except Exception as e:
            print(f"❌ Error saving files: {e}")
            return {}
        
        print("✅ Audio separation completed!")
        return output_paths


def main():
    """Main function to handle command line arguments and execute separation."""
    parser = argparse.ArgumentParser(
        description="Separate audio tracks using state-of-the-art AI models",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Separate into all components (vocals, drums, bass, other)
  python audio_separator.py "song.mp3"
  
  # Extract only vocals
  python audio_separator.py "song.mp3" --vocals-only
  
  # Extract only instrumental
  python audio_separator.py "song.mp3" --instrumental-only
  
  # Use different model and output directory
  python audio_separator.py "song.mp3" -o "./separated" -m mdx_extra
  
  # Force CPU usage
  python audio_separator.py "song.mp3" --device cpu
        """
    )
    
    parser.add_argument(
        'input_file',
        help='Path to input audio file (supports MP3, WAV, FLAC, M4A, etc.)'
    )
    
    parser.add_argument(
        '-o', '--output',
        default='./separated_audio',
        help='Output directory for separated tracks (default: ./separated_audio)'
    )
    
    parser.add_argument(
        '-m', '--model',
        default='htdemucs',
        choices=['htdemucs', 'htdemucs_ft', 'mdx', 'mdx_extra'],
        help='Demucs model to use (default: htdemucs - highest quality)'
    )
    
    parser.add_argument(
        '--vocals-only',
        action='store_true',
        help='Extract only the vocals track'
    )
    
    parser.add_argument(
        '--instrumental-only',
        action='store_true',
        help='Extract only the instrumental (no vocals)'
    )
    
    parser.add_argument(
        '--device',
        default='auto',
        choices=['auto', 'cpu', 'cuda', 'mps'],
        help='Device to use for processing (default: auto)'
    )
    
    parser.add_argument(
        '--sample-rate',
        type=int,
        default=44100,
        help='Sample rate for output files (default: 44100)'
    )
    
    args = parser.parse_args()
    
    # Validate input file
    if not os.path.exists(args.input_file):
        print(f"❌ Error: Input file not found: {args.input_file}")
        sys.exit(1)
    
    # Initialize separator
    try:
        separator = AudioSeparator(
            model_name=args.model,
            device=args.device
        )
    except Exception as e:
        print(f"❌ Error initializing separator: {e}")
        sys.exit(1)
    
    # Perform separation
    try:
        output_paths = separator.separate_audio(
            input_path=args.input_file,
            output_dir=args.output,
            extract_vocals_only=args.vocals_only,
            extract_instrumentals_only=args.instrumental_only,
            sample_rate=args.sample_rate
        )
        
        if output_paths:
            print(f"\n🎉 Success! Separated audio files saved to: {args.output}")
            print("\n📁 Output files:")
            for stem, path in output_paths.items():
                print(f"  • {stem}: {os.path.basename(path)}")
        else:
            print("❌ No output files were created. Check for errors above.")
            sys.exit(1)
            
    except Exception as e:
        print(f"❌ Error during separation: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
