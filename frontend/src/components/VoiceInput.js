import React, { useState, useEffect } from 'react';
import SpeechRecognition, { useSpeechRecognition } from 'react-speech-recognition';
import './VoiceInput.css';

const VoiceInput = ({ onVoiceText, disabled }) => {
  const [isListening, setIsListening] = useState(false);
  const {
    transcript,
    listening,
    resetTranscript,
    browserSupportsSpeechRecognition
  } = useSpeechRecognition();

  useEffect(() => {
    // Handle automatic stop (when speech recognition stops on its own)
    if (!listening && transcript && isListening) {
      onVoiceText(transcript);
      setIsListening(false);
      // Reset transcript after a small delay to ensure parent processes it first
      setTimeout(() => resetTranscript(), 100);
    }
  }, [listening, transcript, isListening, onVoiceText, resetTranscript]);

  const startListening = () => {
    resetTranscript();
    setIsListening(true);
    SpeechRecognition.startListening({ continuous: true });
  };

  const stopListening = () => {
    SpeechRecognition.stopListening();
    // Send the current transcript to parent when manually stopping
    if (transcript) {
      onVoiceText(transcript);
      // Reset transcript after sending
      setTimeout(() => resetTranscript(), 100);
    }
    setIsListening(false);
  };

  if (!browserSupportsSpeechRecognition) {
    return (
      <div className="voice-input-container">
        <div className="voice-error">
          Browser doesn't support speech recognition.
        </div>
      </div>
    );
  }

  return (
    <div className="voice-input-container">
      <div className="voice-controls">
        {!isListening ? (
          <button
            onClick={startListening}
            disabled={disabled}
            className="voice-button start-button"
          >
            🎤 Start Recording
          </button>
        ) : (
          <button
            onClick={stopListening}
            className="voice-button stop-button"
          >
            ⏹️ Stop Recording
          </button>
        )}
      </div>
      
      {isListening && (
        <div className="recording-indicator">
          <div className="recording-pulse"></div>
          <span>Listening...</span>
        </div>
      )}
      
      {transcript && (
        <div className="transcript-preview">
          <strong>Live transcript:</strong> {transcript}
        </div>
      )}
    </div>
  );
};

export default VoiceInput;
