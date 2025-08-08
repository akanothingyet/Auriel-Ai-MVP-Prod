"""
Audio Feature Extractor
======================

Extracts audio features using librosa and torchaudio for pattern recognition.
"""

from typing import List, Optional, Union, Dict, Any, Tuple
import torch
import torch.nn as nn
import numpy as np
import warnings
from pathlib import Path

# Make torchaudio optional
try:
    import torchaudio
    import torchaudio.transforms as T
    TORCHAUDIO_AVAILABLE = True
except ImportError:
    TORCHAUDIO_AVAILABLE = False
    warnings.warn("torchaudio not available, using librosa only")
    T = None

try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    warnings.warn("librosa not available")

from ..core.base_model import BaseModel
from ..core.interfaces import FeatureExtractorInterface
from ..config.model_config import ModelConfig, get_audio_feature_config
from .feature_vector import FeatureVector, FeatureMetadata
import logging

logger = logging.getLogger(__name__)


class AudioFeatureExtractor(BaseModel, FeatureExtractorInterface):
    """Extracts audio features from audio streams and files."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        """
        Initialize audio feature extractor.
        
        Args:
            config: Model configuration
            **kwargs: Additional arguments
        """
        if config is None:
            config = get_audio_feature_config()
        
        super().__init__(config, **kwargs)
        
        # Extract audio parameters from config
        self.sample_rate = config.custom_params.get('sample_rate', 16000)
        self.n_mels = config.custom_params.get('n_mels', 128)
        self.n_fft = config.custom_params.get('n_fft', 2048)
        self.hop_length = config.custom_params.get('hop_length', 512)
        self.n_mfcc = config.custom_params.get('n_mfcc', 13)
        
        # Initialize transforms
        self._init_transforms()
        
        # Initialize feature extraction network
        self._init_network()
        
        # Move to device
        self.post_init()
    
    def _init_transforms(self):
        """Initialize audio transforms."""
        # Mel spectrogram transform
        self.mel_spectrogram = T.MelSpectrogram(
            sample_rate=self.sample_rate,
            n_fft=self.n_fft,
            hop_length=self.hop_length,
            n_mels=self.n_mels,
            normalized=True
        )
        
        # MFCC transform
        self.mfcc_transform = T.MFCC(
            sample_rate=self.sample_rate,
            n_mfcc=self.n_mfcc,
            melkwargs={
                'n_fft': self.n_fft,
                'hop_length': self.hop_length,
                'n_mels': self.n_mels
            }
        )
        
        # Amplitude to DB transform
        self.amplitude_to_db = T.AmplitudeToDB()
    
    def _init_network(self):
        """Initialize feature extraction network."""
        # Calculate input dimension based on mel spectrogram
        # Assuming 1 second of audio at sample_rate
        time_steps = (self.sample_rate // self.hop_length) + 1
        
        # CNN for spectrogram feature extraction
        self.conv_layers = nn.Sequential(
            # First conv block
            nn.Conv2d(1, 32, kernel_size=(3, 3), stride=(1, 1), padding=(1, 1)),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=(2, 2)),
            
            # Second conv block
            nn.Conv2d(32, 64, kernel_size=(3, 3), stride=(1, 1), padding=(1, 1)),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=(2, 2)),
            
            # Third conv block
            nn.Conv2d(64, 128, kernel_size=(3, 3), stride=(1, 1), padding=(1, 1)),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=(2, 2)),
            
            # Global average pooling
            nn.AdaptiveAvgPool2d((1, 1))
        )
        
        # Projection to feature dimension
        conv_output_dim = 128  # From last conv layer
        
        # Combine CNN features with statistical features
        combined_dim = conv_output_dim + self.n_mfcc * 4  # mean, std, min, max for each MFCC
        
        self.projection = nn.Sequential(
            nn.Linear(combined_dim, self.config.hidden_dims[0]),
            nn.ReLU(),
            nn.Dropout(self.config.dropout_rate),
            nn.Linear(self.config.hidden_dims[0], self.config.feature_dim),
            nn.ReLU()
        )
    
    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        """
        Forward pass to extract features.
        
        Args:
            inputs: Input audio tensor of shape (B, 1, T) or (B, T)
            
        Returns:
            Feature tensor of shape (B, feature_dim)
        """
        batch_size = inputs.shape[0]
        
        # Ensure correct shape
        if inputs.dim() == 2:
            inputs = inputs.unsqueeze(1)  # Add channel dimension
        
        # Extract mel spectrogram
        mel_spec = self.mel_spectrogram(inputs)
        mel_spec_db = self.amplitude_to_db(mel_spec)
        
        # Extract MFCC features
        mfcc = self.mfcc_transform(inputs)
        
        # CNN features from mel spectrogram
        mel_spec_db = mel_spec_db.unsqueeze(1)  # Add channel for CNN
        cnn_features = self.conv_layers(mel_spec_db)
        cnn_features = cnn_features.view(batch_size, -1)
        
        # Statistical features from MFCC
        mfcc_mean = mfcc.mean(dim=-1)
        mfcc_std = mfcc.std(dim=-1)
        mfcc_min = mfcc.min(dim=-1)[0]
        mfcc_max = mfcc.max(dim=-1)[0]
        
        # Concatenate all features
        statistical_features = torch.cat([
            mfcc_mean, mfcc_std, mfcc_min, mfcc_max
        ], dim=-1)
        
        combined_features = torch.cat([cnn_features, statistical_features], dim=-1)
        
        # Project to final feature dimension
        features = self.projection(combined_features)
        
        # Normalize if specified
        if self.config.normalize_features:
            features = torch.nn.functional.normalize(features, p=2, dim=1)
        
        return features
    
    def extract_features(self, inputs: torch.Tensor) -> torch.Tensor:
        """
        Extract features from inputs.
        
        Args:
            inputs: Input tensor
            
        Returns:
            Feature tensor
        """
        self.eval()
        with torch.no_grad():
            return self.forward(inputs)
    
    def preprocess(self, raw_input: Union[str, Path, np.ndarray, torch.Tensor]) -> torch.Tensor:
        """
        Preprocess raw audio input.
        
        Args:
            raw_input: Raw audio (file path, numpy array, or tensor)
            
        Returns:
            Preprocessed tensor
        """
        if isinstance(raw_input, (str, Path)):
            # Load audio file
            waveform, sample_rate = torchaudio.load(str(raw_input))
            
            # Resample if necessary
            if sample_rate != self.sample_rate:
                resampler = T.Resample(sample_rate, self.sample_rate)
                waveform = resampler(waveform)
            
            # Convert to mono if stereo
            if waveform.shape[0] > 1:
                waveform = waveform.mean(dim=0, keepdim=True)
            
            return waveform.squeeze(0)
            
        elif isinstance(raw_input, np.ndarray):
            return torch.from_numpy(raw_input).float()
            
        elif isinstance(raw_input, torch.Tensor):
            return raw_input.float()
            
        else:
            raise ValueError(f"Unsupported input type: {type(raw_input)}")
    
    def postprocess(self, output: torch.Tensor) -> np.ndarray:
        """
        Postprocess model output.
        
        Args:
            output: Model output tensor
            
        Returns:
            Postprocessed output as numpy array
        """
        return output.cpu().numpy()
    
    def extract_from_file(self, audio_path: Union[str, Path]) -> FeatureVector:
        """
        Extract features from an audio file.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            FeatureVector object
        """
        # Preprocess audio
        audio_tensor = self.preprocess(audio_path)
        
        # Add batch dimension
        audio_tensor = audio_tensor.unsqueeze(0).to(self.device)
        
        # Extract features
        features = self.extract_features(audio_tensor)
        
        # Create metadata
        metadata = FeatureMetadata(
            extractor_name=self.name,
            extractor_version=self.version,
            feature_type='audio',
            source_path=str(audio_path),
            extraction_params={
                'sample_rate': self.sample_rate,
                'n_mels': self.n_mels,
                'n_fft': self.n_fft,
                'hop_length': self.hop_length,
                'n_mfcc': self.n_mfcc,
                'normalized': self.config.normalize_features
            }
        )
        
        return FeatureVector(features.squeeze(0).cpu().numpy(), metadata)
    
    def extract_advanced_features(self, audio: np.ndarray) -> Dict[str, np.ndarray]:
        """
        Extract advanced audio features using librosa.
        
        Args:
            audio: Audio signal as numpy array
            
        Returns:
            Dictionary of advanced features
        """
        features = {}
        
        # Spectral features
        features['spectral_centroid'] = librosa.feature.spectral_centroid(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        
        features['spectral_rolloff'] = librosa.feature.spectral_rolloff(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        
        features['spectral_bandwidth'] = librosa.feature.spectral_bandwidth(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        
        features['zero_crossing_rate'] = librosa.feature.zero_crossing_rate(
            audio, hop_length=self.hop_length
        )
        
        # Chroma features
        features['chroma'] = librosa.feature.chroma_stft(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        
        # Tempo and beat features
        tempo, beats = librosa.beat.beat_track(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        features['tempo'] = tempo
        features['beats'] = beats
        
        # RMS energy
        features['rms'] = librosa.feature.rms(
            y=audio, hop_length=self.hop_length
        )
        
        return features
    
    def extract_emotion_features(self, audio: np.ndarray) -> Dict[str, float]:
        """
        Extract features relevant for emotion detection.
        
        Args:
            audio: Audio signal
            
        Returns:
            Dictionary of emotion-relevant features
        """
        # Extract prosodic features
        pitch = librosa.yin(audio, fmin=50, fmax=400, sr=self.sample_rate)
        
        features = {
            'pitch_mean': np.nanmean(pitch),
            'pitch_std': np.nanstd(pitch),
            'pitch_range': np.nanmax(pitch) - np.nanmin(pitch),
            'energy_mean': np.mean(audio ** 2),
            'energy_std': np.std(audio ** 2),
        }
        
        # Speech rate approximation
        onset_frames = librosa.onset.onset_detect(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        features['speech_rate'] = len(onset_frames) / (len(audio) / self.sample_rate)
        
        # Spectral contrast
        contrast = librosa.feature.spectral_contrast(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        features['spectral_contrast_mean'] = np.mean(contrast)
        features['spectral_contrast_std'] = np.std(contrast)
        
        return features
    
    @property
    def feature_dim(self) -> int:
        """Dimension of extracted features."""
        return self.config.feature_dim
    
    @property
    def input_shape(self) -> Tuple[int, ...]:
        """Expected input shape."""
        return tuple(self.config.input_shape)
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step - not typically used for feature extraction."""
        raise NotImplementedError("AudioFeatureExtractor is used for inference only")
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step - not typically used for feature extraction."""
        raise NotImplementedError("AudioFeatureExtractor is used for inference only")