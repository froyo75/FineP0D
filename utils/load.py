from utils.config import DATASET_DIR_PATH, MODEL_DIR_PATH, LOG_DIR_PATH, TUNE_DIR_PATH
from utils.helpers import create_dir

def init_load():
    """Create the necessary directories"""
    create_dir(DATASET_DIR_PATH)
    create_dir(MODEL_DIR_PATH)
    create_dir(TUNE_DIR_PATH)
    create_dir(LOG_DIR_PATH)