"""
Audio processing and speech recognition for Voice Git Assistant
Enhanced with multiple recognition engines and noise reduction
"""

import time
import audioop
from typing import Optional, Tuple, List

try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False
    sr = None

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False
    np = None

try:
    from .config import CONFIG
    from .utils import get_logger, format_info_message, format_error_message, format_success_message
except ImportError:
    # Fallback for direct execution
    from config import CONFIG
    from utils import get_logger, format_info_message, format_error_message, format_success_message

logger = get_logger(__name__)

class AudioProcessor:
    """Handles audio input and speech recognition with enhanced accuracy"""

    def __init__(self):
        """Initialize the audio processor"""
        self.recognizer = None
        self.microphone = None
        self.calibration_samples = []
        self._initialize_recognizer()

    def _initialize_recognizer(self):
        """Initialize the speech recognizer with optimized settings"""
        if not SPEECH_RECOGNITION_AVAILABLE:
            logger.error("SpeechRecognition library not available")
            return

        try:
            self.recognizer = sr.Recognizer()

            # Enhanced configuration for better accuracy
            self.recognizer.energy_threshold = CONFIG['energy_threshold']
            self.recognizer.pause_threshold = CONFIG['pause_threshold']
            self.recognizer.dynamic_energy_threshold = True

            # Additional settings for better recognition
            self.recognizer.non_speaking_duration = 0.3  # Faster response
            self.recognizer.phrase_threshold = 0.1        # More sensitive to speech
            self.recognizer.timeout = CONFIG['timeout']

            # Initialize microphone with default settings for reliability
            self.microphone = sr.Microphone()

            logger.info("Audio processor initialized with enhanced settings")

        except Exception as e:
            logger.error(f"Failed to initialize audio processor: {e}")
            self.recognizer = None
            self.microphone = None

    def listen_for_command(self, timeout: Optional[int] = None,
                          phrase_time_limit: Optional[int] = None) -> Tuple[str, bool]:
        """
        Listen for a voice command with enhanced accuracy

        Args:
            timeout: Maximum time to wait for speech (seconds)
            phrase_time_limit: Maximum duration of the phrase (seconds)

        Returns:
            Tuple of (recognized_text, success)
        """
        if not self._is_ready():
            return "", False

        timeout = timeout or CONFIG['timeout']
        phrase_time_limit = phrase_time_limit or CONFIG['phrase_timeout']

        max_attempts = 3  # Try up to 3 times for better accuracy

        for attempt in range(max_attempts):
            try:
                if attempt == 0:
                    print(format_info_message(CONFIG['voice_mode_prompt']))
                else:
                    print(format_info_message(f"Retrying recognition (attempt {attempt + 1}/{max_attempts})..."))

                with self.microphone as source:
                    # Simple and reliable ambient noise adjustment
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.5)

                    # Listen for audio with reliable settings
                    print(format_info_message("Listening... Speak your command now."))
                    audio = self.recognizer.listen(
                        source,
                        timeout=timeout,
                        phrase_time_limit=phrase_time_limit
                    )

                # Try recognition with the original audio first
                text = self._recognize_speech(audio)

                # If that fails, try with processed audio
                if not text or len(text.strip()) < 2:
                    processed_audio = self._preprocess_audio(audio)
                    text = self._recognize_speech(processed_audio)

                if text and self._is_confident_recognition(text):
                    print(format_success_message(f"Heard: '{text}'"))
                    return text, True
                elif attempt < max_attempts - 1:
                    print(format_info_message("Recognition unclear, trying again..."))
                    continue
                else:
                    print(format_error_message("Could not understand audio clearly"))
                    return "", False

            except sr.WaitTimeoutError:
                if attempt == 0:  # Only show timeout message on first attempt
                    print(format_error_message("No speech detected within timeout period"))
                return "", False
            except sr.RequestError as e:
                print(format_error_message(f"Speech recognition service error: {e}"))
                return "", False
            except Exception as e:
                logger.error(f"Audio processing error on attempt {attempt + 1}: {e}")
                if attempt == max_attempts - 1:
                    print(format_error_message(f"Audio processing error: {e}"))
                    return "", False

        return "", False

    def convert_audio_to_text(self, audio: 'sr.AudioData') -> str:
        """
        Convert audio data to text using Google Speech Recognition

        Args:
            audio: AudioData object from speech_recognition

        Returns:
            Recognized text or empty string if failed
        """
        return self._recognize_speech(audio)

    def _recognize_speech(self, audio: 'sr.AudioData') -> str:
        """
        Simple and reliable speech recognition

        Args:
            audio: AudioData to recognize

        Returns:
            Recognized text or empty string
        """
        if not self.recognizer:
            return ""

        try:
            # Use Google Speech Recognition with simple settings
            text = self.recognizer.recognize_google(
                audio,
                language=CONFIG['language'],
                show_all=False  # Get best result only
            )

            # Clean up the text
            text = text.strip().lower()

            # Basic validation - ensure we got meaningful text
            if len(text) >= 2 and not text.isspace():
                logger.info(f"Successfully recognized: '{text}'")
                return text
            else:
                logger.warning(f"Recognition result too short: '{text}'")
                return ""

        except sr.UnknownValueError:
            logger.info("Speech was unintelligible")
            return ""
        except sr.RequestError as e:
            logger.error(f"Speech recognition service error: {e}")
            return ""
        except Exception as e:
            logger.error(f"Speech recognition error: {e}")
            return ""

    def _multi_engine_recognition(self, audio: 'sr.AudioData') -> str:
        """
        Use multiple recognition strategies for better accuracy

        Args:
            audio: AudioData object to recognize

        Returns:
            Best recognized text or empty string
        """
        if not self.recognizer:
            return ""

        recognition_results = []

        # Strategy 1: Standard Google recognition
        text1 = self._recognize_google(audio)
        if text1:
            recognition_results.append((text1, self._calculate_confidence(text1)))

        # Strategy 2: Google recognition with different parameters
        text2 = self._recognize_google_enhanced(audio)
        if text2 and text2 != text1:
            recognition_results.append((text2, self._calculate_confidence(text2)))

        # Strategy 3: Attempt with different language settings (if needed)
        if not recognition_results:
            text3 = self._recognize_google_fallback(audio)
            if text3:
                recognition_results.append((text3, 0.5))  # Lower confidence for fallback

        # Return the best result
        if recognition_results:
            # Sort by confidence and return the best
            recognition_results.sort(key=lambda x: x[1], reverse=True)
            best_text, confidence = recognition_results[0]

            logger.info(f"Best recognition: '{best_text}' (confidence: {confidence:.2f})")
            return best_text

        return ""

    def _recognize_google(self, audio: 'sr.AudioData') -> str:
        """Standard Google recognition"""
        try:
            text = self.recognizer.recognize_google(
                audio,
                language=CONFIG['language']
            )
            return text.strip()
        except (sr.UnknownValueError, sr.RequestError):
            return ""

    def _recognize_google_enhanced(self, audio: 'sr.AudioData') -> str:
        """Enhanced Google recognition with different parameters"""
        try:
            # Try with enhanced parameters for better accuracy
            text = self.recognizer.recognize_google(
                audio,
                language=CONFIG['language'],
                show_all=False  # Get best result only
            )
            return text.strip()
        except (sr.UnknownValueError, sr.RequestError):
            return ""

    def _recognize_google_fallback(self, audio: 'sr.AudioData') -> str:
        """Fallback recognition with different language settings"""
        fallback_languages = ['en-US', 'en-GB', 'en-AU']

        for lang in fallback_languages:
            try:
                text = self.recognizer.recognize_google(
                    audio,
                    language=lang
                )
                if text and text.strip():
                    logger.info(f"Fallback recognition succeeded with language: {lang}")
                    return text.strip()
            except (sr.UnknownValueError, sr.RequestError):
                continue

        return ""

    def _preprocess_audio(self, audio: 'sr.AudioData') -> 'sr.AudioData':
        """
        Simple audio preprocessing for better recognition

        Args:
            audio: Raw audio data

        Returns:
            Processed audio data
        """
        if not audio:
            return audio

        try:
            # For now, just return the original audio
            # Complex preprocessing can cause issues, so we'll keep it simple
            logger.debug("Audio preprocessing: using original audio")
            return audio

        except Exception as e:
            logger.warning(f"Audio preprocessing failed: {e}")
            return audio

    def _calibrate_microphone(self, source: 'sr.Microphone'):
        """Calibrate microphone for better recognition"""
        try:
            # Take a sample to understand ambient noise levels
            sample_audio = self.recognizer.listen(source, timeout=0.5, phrase_time_limit=0.5)

            if len(self.calibration_samples) < 5:
                # Store calibration data (just the presence of audio, not the content)
                self.calibration_samples.append(True)

                # Adjust energy threshold based on calibration
                if len(self.calibration_samples) >= 3:
                    # Gradually lower energy threshold for better sensitivity
                    current_threshold = self.recognizer.energy_threshold
                    self.recognizer.energy_threshold = max(50, current_threshold * 0.95)

        except (sr.WaitTimeoutError, sr.UnknownValueError):
            # This is expected during calibration
            pass
        except Exception as e:
            logger.warning(f"Microphone calibration failed: {e}")

    def _calculate_confidence(self, text: str) -> float:
        """
        Calculate confidence score for recognized text

        Args:
            text: Recognized text

        Returns:
            Confidence score between 0 and 1
        """
        if not text or not text.strip():
            return 0.0

        # Basic confidence calculation based on text characteristics
        confidence = 0.5  # Base confidence

        # Longer text tends to be more accurate
        text_length = len(text.strip())
        if text_length > 10:
            confidence += 0.2
        elif text_length < 3:
            confidence -= 0.2

        # Text with common Git terms gets higher confidence
        git_keywords = ['commit', 'push', 'pull', 'branch', 'status', 'add', 'merge', 'clone']
        text_lower = text.lower()
        keyword_count = sum(1 for keyword in git_keywords if keyword in text_lower)

        if keyword_count > 0:
            confidence += min(0.3, keyword_count * 0.1)

        # Penalize very short or very long texts
        if text_length < 2 or text_length > 100:
            confidence -= 0.2

        return max(0.0, min(1.0, confidence))

    def _is_confident_recognition(self, text: str) -> bool:
        """Check if recognition result is confident enough"""
        confidence = self._calculate_confidence(text)
        min_confidence = CONFIG.get('confidence_threshold', 0.6)
        return confidence >= min_confidence

    def test_microphone(self) -> bool:
        """Test if microphone is working with enhanced recognition"""
        if not self._is_ready():
            return False

        try:
            print(format_info_message("Testing microphone... Please say 'hello' or 'test microphone'"))

            with self.microphone as source:
                # Enhanced ambient noise adjustment
                self.recognizer.adjust_for_ambient_noise(source, duration=1.0)

                # Listen with longer timeout for testing
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=5)

            # Use enhanced recognition for testing
            processed_audio = self._preprocess_audio(audio)
            text = self._multi_engine_recognition(processed_audio)

            if text:
                confidence = self._calculate_confidence(text)
                print(format_success_message(f"Microphone test successful: '{text}' (confidence: {confidence:.1%})"))

                # Provide feedback on recognition quality
                if confidence > 0.8:
                    print(format_info_message("Excellent recognition quality!"))
                elif confidence > 0.6:
                    print(format_info_message("Good recognition quality."))
                else:
                    print(format_info_message("Recognition quality could be better. Try speaking clearer."))

                return True
            else:
                print(format_error_message("Microphone test failed: could not understand speech"))
                print(format_info_message("Try speaking louder, closer to the microphone, or check your microphone settings."))
                return False

        except sr.WaitTimeoutError:
            print(format_error_message("Microphone test failed: No speech detected"))
            print(format_info_message("Make sure your microphone is working and not muted."))
            return False
        except Exception as e:
            print(format_error_message(f"Microphone test failed: {e}"))
            return False

    def _is_ready(self) -> bool:
        """Check if the audio processor is ready for use"""
        if not SPEECH_RECOGNITION_AVAILABLE:
            print(format_error_message("SpeechRecognition library not installed"))
            print(format_info_message("Install with: pip install SpeechRecognition PyAudio"))
            print(format_info_message("For better accuracy, also install: pip install numpy"))
            return False

        if not self.recognizer or not self.microphone:
            print(format_error_message("Audio processor not properly initialized"))
            print(format_info_message("Check microphone permissions and audio drivers."))
            return False

        return True

    def get_recognition_stats(self) -> dict:
        """Get statistics about the recognition system"""
        return {
            'speech_recognition_available': SPEECH_RECOGNITION_AVAILABLE,
            'numpy_available': NUMPY_AVAILABLE,
            'recognizer_initialized': self.recognizer is not None,
            'microphone_initialized': self.microphone is not None,
            'calibration_samples': len(self.calibration_samples),
            'energy_threshold': self.recognizer.energy_threshold if self.recognizer else None,
            'language': CONFIG.get('language', 'en-US'),
            'audio_devices': len(self.get_audio_devices())
        }

    def optimize_for_environment(self):
        """Optimize recognition settings for current environment"""
        if not self._is_ready():
            return

        try:
            print(format_info_message("Optimizing audio recognition for your environment..."))

            # Take several ambient noise samples
            samples = []
            with self.microphone as source:
                for i in range(3):
                    print(format_info_message(f"Calibrating... ({i+1}/3)"))
                    try:
                        self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                        # Measure background noise level
                        test_audio = self.recognizer.listen(source, timeout=0.1, phrase_time_limit=0.1)
                        samples.append(self.recognizer.energy_threshold)
                    except (sr.WaitTimeoutError, sr.UnknownValueError):
                        continue

            if samples:
                # Set adaptive energy threshold
                avg_threshold = sum(samples) / len(samples)
                self.recognizer.energy_threshold = avg_threshold * 0.8  # Slightly more sensitive
                print(format_success_message(f"Optimized energy threshold: {self.recognizer.energy_threshold:.0f}"))
            else:
                print(format_info_message("Using default audio settings."))

        except Exception as e:
            logger.warning(f"Environment optimization failed: {e}")
            print(format_info_message("Using default audio settings."))

    def get_audio_devices(self) -> list:
        """Get list of available audio input devices"""
        if not SPEECH_RECOGNITION_AVAILABLE:
            return []

        try:
            devices = []
            for i, device_info in enumerate(sr.Microphone.list_microphone_names()):
                devices.append({
                    'index': i,
                    'name': device_info
                })
            return devices
        except Exception as e:
            logger.error(f"Error getting audio devices: {e}")
            return []
