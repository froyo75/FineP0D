from dotenv import load_dotenv, find_dotenv
import os

# Load environment variables
load_dotenv(find_dotenv())

# P0D Configuration
HOST = os.getenv("HOST")
PORT = os.getenv("PORT")
CONFIG_FILE_PATH = os.getenv("CONFIG_FILE_PATH")

# DATASET Configuration
DATASET_DIR_PATH = os.getenv("DATASET_DIR_PATH")

# MODEL Configuration
MODEL_DIR_PATH = os.getenv("MODEL_DIR_PATH")

# TUNE Configuration
TUNE_DIR_PATH = os.getenv("TUNE_DIR_PATH")
TUNE_DATASET_PREPARED_DIR_NAME = os.getenv("TUNE_DATASET_PREPARED_DIR_NAME")

# GRADIO Configuration
GRADIO_ENABLED = os.getenv("GRADIO_ENABLED")
GRADIO_PORT = os.getenv("GRADIO_PORT")
GRADIO_BIND_ADDRESS = os.getenv("GRADIO_BIND_ADDRESS")
GRADIO_SHARE = os.getenv("GRADIO_SHARE")
GRADIO_ANALYTICS = os.getenv("GRADIO_ANALYTICS")

# WANDB Configuration
WANDB_ENABLED=os.getenv("WANDB_ENABLED")
WANDB_LOG_MODEL=os.getenv("WANDB_LOG_MODEL")
WANDB_WATCH=os.getenv("WANDB_WATCH")

# FRAMEWORK Configuration
FRAMEWORK_MAX_PROCESS=os.getenv("FRAMEWORK_MAX_PROCESS")

# Logging Configuration
LOG_DIR_PATH = os.getenv('LOG_DIR_PATH')
LOG_LEVEL = os.getenv('LOG_LEVEL')
LOG_FILENAME = os.getenv('LOG_FILENAME')