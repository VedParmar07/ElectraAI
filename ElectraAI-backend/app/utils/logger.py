import logging
import os
import sys
from logging.handlers import RotatingFileHandler


class SafeConsoleStream:
    """Write console logs without crashing on unsupported Windows characters."""

    def __init__(self, stream):
        self.stream = stream
        self.encoding = getattr(stream, 'encoding', None) or 'utf-8'

    def write(self, message):
        safe_message = message.encode(self.encoding, errors='replace').decode(
            self.encoding, errors='replace'
        )
        self.stream.write(safe_message)

    def flush(self):
        self.stream.flush()

    def __getattr__(self, name):
        return getattr(self.stream, name)

def get_logger(name):
    """Get or create logger"""
    
    # Create logger
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        # Console handler
        console_handler = logging.StreamHandler(SafeConsoleStream(sys.stdout))
        console_handler.setLevel(logging.DEBUG)
        
        # File handler
        log_dir = 'logs'
        os.makedirs(log_dir, exist_ok=True)
        
        file_handler = RotatingFileHandler(
            os.path.join(log_dir, 'app.log'),
            maxBytes=10485760,  # 10MB
            backupCount=10
        )
        file_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        file_handler.setFormatter(formatter)
        
        # Add handlers
        logger.addHandler(console_handler)
        logger.addHandler(file_handler)
        logger.setLevel(logging.DEBUG)
        logger.propagate = False
    
    return logger
