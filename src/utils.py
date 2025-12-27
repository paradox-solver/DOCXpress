import os
import sys
import logging


def setup_logger(name="app"):
    """Create and return a configuredlogger"""
    logger = logging.getLogger(name)

    # Avoid duplicate additionshandler（important！）
    if logger.handlers:
        return logger

    log_level = "INFO"
    logger.setLevel(getattr(logging, log_level.upper()))

    # console output
    console_handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger


# create defaultloggerInstance and export
logger = setup_logger("PPTeXpress")


def cleanup_temp_files(*file_paths):
    """Clean temporary files"""
    for file_path in file_paths:
        if file_path and os.path.exists(file_path):
            try:
                os.unlink(file_path)
                logger.debug(f"🗑️ Delete temporary files: {file_path}")
            except Exception as e:
                logger.debug(f"⚠️ Failed to delete temporary files: {e}")
