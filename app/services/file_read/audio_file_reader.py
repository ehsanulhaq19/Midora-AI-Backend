"""
Audio File Reader

Handles reading content from audio files using speech-to-text.
"""

import logging
from typing import Dict, Any
from .base_file_reader import BaseFileReader

logger = logging.getLogger(__name__)


class AudioFileReader(BaseFileReader):
    """
    Reader for audio files.
    
    Extracts text content from audio files using speech-to-text.
    """
    
    def __init__(self):
        """
        Initialize the audio file reader.
        """
        super().__init__()
        self.supported_extensions = {
            '.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a', '.wma'
        }
        self.supported_mime_types = {
            'audio/mpeg', 'audio/wav', 'audio/flac', 'audio/aac',
            'audio/ogg', 'audio/mp4', 'audio/x-ms-wma'
        }
    
    async def read_content(self, file_path: str, file_data: bytes) -> Dict[str, Any]:
        """
        Read content from audio files using speech-to-text.
        
        Args:
            file_path: Path to the file
            file_data: Raw file data as bytes
            
        Returns:
            Dict containing extracted content and metadata
        """
        try:
            file_info = self.get_file_info(file_path, file_data)
            
            # Try to import speech recognition libraries
            try:
                import speech_recognition as sr
                from pydub import AudioSegment
                from io import BytesIO
            except ImportError:
                logger.error("Speech recognition libraries are not installed. Cannot read audio files.")
                return {
                    "success": False,
                    "error": "Speech recognition libraries not available",
                    "content_type": "audio",
                    "file_info": file_info
                }
            
            try:
                # Convert audio to WAV format for speech recognition
                audio = AudioSegment.from_file(BytesIO(file_data))
                
                # Convert to WAV format
                wav_data = BytesIO()
                audio.export(wav_data, format="wav")
                wav_data.seek(0)
                
                # Initialize speech recognizer
                recognizer = sr.Recognizer()
                
                # Load audio file
                with sr.AudioFile(wav_data) as source:
                    audio_data = recognizer.record(source)
                
                # Try different recognition engines
                transcription = None
                recognition_method = None
                
                # Try Google Speech Recognition first
                try:
                    transcription = recognizer.recognize_google(audio_data)
                    recognition_method = "Google Speech Recognition"
                except sr.UnknownValueError:
                    logger.warning(f"Google Speech Recognition could not understand audio in {file_path}")
                except sr.RequestError as e:
                    logger.warning(f"Google Speech Recognition service error for {file_path}: {str(e)}")
                
                # Fallback to Sphinx if Google fails
                if not transcription:
                    try:
                        transcription = recognizer.recognize_sphinx(audio_data)
                        recognition_method = "Sphinx"
                    except sr.UnknownValueError:
                        logger.warning(f"Sphinx could not understand audio in {file_path}")
                    except sr.RequestError as e:
                        logger.warning(f"Sphinx service error for {file_path}: {str(e)}")
                
                if not transcription:
                    return {
                        "success": True,
                        "content": "[No speech detected in audio file]",
                        "content_type": "audio",
                        "file_info": file_info,
                        "recognition_method": "None",
                        "audio_duration": f"{len(audio) / 1000:.2f} seconds"
                    }
                
                return {
                    "success": True,
                    "content": transcription,
                    "content_type": "audio",
                    "file_info": file_info,
                    "recognition_method": recognition_method,
                    "audio_duration": f"{len(audio) / 1000:.2f} seconds"
                }
                
            except Exception as e:
                logger.error(f"Failed to process audio file {file_path}: {str(e)}")
                return {
                    "success": False,
                    "error": f"Failed to process audio: {str(e)}",
                    "content_type": "audio",
                    "file_info": file_info
                }
                
        except Exception as e:
            logger.error(f"Failed to read audio file {file_path}: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to read audio file: {str(e)}",
                "content_type": "audio",
                "file_info": self.get_file_info(file_path, file_data)
            }
